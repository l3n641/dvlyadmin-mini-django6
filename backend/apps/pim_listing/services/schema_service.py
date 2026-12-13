# -*- coding: utf-8 -*-

"""
@Remark: PIM 组合装 BOM 指标计算、类目 Schema 缓存（7 天）与基于 ChannelAttributeMapping 的自动预填计算服务
"""
from datetime import timedelta
from decimal import Decimal
import importlib
from typing import Any, Dict, List, Optional, Tuple

from django.apps import apps as django_apps
from django.db.models import Sum
from django.utils import timezone

from apps.base_service import BaseService
from apps.goods.models import Goods
from apps.pim_listing.models import (
    ChannelAttributeMapping,
    ChannelCategorySchema,
    ChannelShopConfig,
    MasterProductProfile,
    TargetTypeChoices,
)
from apps.pim_listing.services.adapters import PlatformAdapterFactory
from apps.stock.models import StockList


class BundleBomService(BaseService):
    """
    单品 / 组合装 BOM 库存与克重指标计算服务
    """

    @staticmethod
    def resolve_product_bundle_bom_model():
        """
        动态解析 oms_analytics.models.ProductBundleBOM 模型。
        兼容顶层应用 `oms_analytics` 与 `apps.oms_analytics` 两种路径。
        """
        for module_path in ("oms_analytics.models", "apps.oms_analytics.models"):
            try:
                module = importlib.import_module(module_path)
                model_cls = getattr(module, "ProductBundleBOM", None)
                if model_cls is not None:
                    return model_cls
            except ImportError:
                continue

        try:
            return django_apps.get_model("oms_analytics", "ProductBundleBOM")
        except LookupError:
            return None

    @staticmethod
    def get_single_sku_available_stock(goods_code: str) -> int:
        """
        查询单个仓库物理单品（goods_code）在 StockList 中的可售库存。
        优先取 can_order_stock 汇总；若为 0 则回退取 on_hand_stock 汇总。
        """
        code = (goods_code or "").strip()
        if not code:
            return 0
        agg = StockList.objects.filter(goods_code=code, is_delete=False).aggregate(
            can_order=Sum("can_order_stock"),
            on_hand=Sum("on_hand_stock"),
        )
        can_order = int(agg.get("can_order") or 0)
        on_hand = int(agg.get("on_hand") or 0)
        stock = can_order if can_order > 0 else on_hand
        return max(0, stock)

    @staticmethod
    def get_single_sku_weight_g(goods_code: str) -> int:
        """
        查询单品克重（g）：优先取 MasterProductProfile.weight_g，其次取 Goods.goods_weight。
        """
        code = (goods_code or "").strip()
        if not code:
            return 0
        profile = MasterProductProfile.objects.filter(target_sku=code).only("weight_g").first()
        if profile and profile.weight_g:
            return int(profile.weight_g)
        goods = Goods.objects.filter(goods_code=code, is_delete=False).only("goods_weight").first()
        if goods and goods.goods_weight:
            return int(round(float(goods.goods_weight)))
        return 0

    @staticmethod
    def _extract_bom_item_sku_and_qty(item: Any) -> Tuple[str, int]:
        """
        兼容不同字段命名的 ProductBundleBOM 明细记录或字典：
        子件 SKU 支持 child_sku / component_sku / goods_code / sku；
        数量支持 quantity / qty / component_qty / goods_qty。
        """
        if isinstance(item, dict):
            getter = item.get
        else:
            getter = lambda k, default=None: getattr(item, k, default)

        child_sku = ""
        for sku_key in ("child_sku", "component_sku", "goods_code", "sku"):
            val = getter(sku_key)
            if val:
                child_sku = str(val).strip()
                break

        qty = 1
        for qty_key in ("quantity", "qty", "component_qty", "goods_qty"):
            val = getter(qty_key)
            if val is not None:
                try:
                    qty = int(val)
                except (TypeError, ValueError):
                    qty = 1
                break

        return child_sku, qty

    @classmethod
    def calculate_bundle_bom_metrics(
        cls,
        bundle_sku: str,
        *,
        bom_items: Optional[List[Dict[str, Any]]] = None,
        bom_model: Any = None,
    ) -> Dict[str, Any]:
        """
        根据 oms_analytics.models.ProductBundleBOM（或显式传入的 bom_items）计算组合装：
        - total_weight_g: 子件克重汇总（sum(child_weight_g * qty)）
        - max_sellable_qty: 木桶效应最大可售套数（min(child_stock // qty)）
        - components: 子件明细列表
        """
        sku = (bundle_sku or "").strip()
        records: List[Any] = []

        if bom_items is not None:
            records = list(bom_items)
        elif sku:
            model_cls = bom_model or cls.resolve_product_bundle_bom_model()
            if model_cls is not None:
                records = list(model_cls.objects.filter(bundle_sku=sku))

        if not records:
            return {
                "total_weight_g": 0,
                "max_sellable_qty": 0,
                "components": [],
            }

        total_weight_g = 0
        sellable_candidates: List[int] = []
        components: List[Dict[str, Any]] = []

        for rec in records:
            child_sku, qty = cls._extract_bom_item_sku_and_qty(rec)
            if not child_sku or qty <= 0:
                continue
            child_weight = cls.get_single_sku_weight_g(child_sku)
            child_stock = cls.get_single_sku_available_stock(child_sku)
            possible_sets = child_stock // qty

            total_weight_g += child_weight * qty
            sellable_candidates.append(possible_sets)
            components.append(
                {
                    "child_sku": child_sku,
                    "quantity": qty,
                    "unit_weight_g": child_weight,
                    "available_stock": child_stock,
                    "max_sets": possible_sets,
                }
            )

        return {
            "total_weight_g": int(total_weight_g),
            "max_sellable_qty": min(sellable_candidates) if sellable_candidates else 0,
            "components": components,
        }

    @classmethod
    def calculate_target_available_stock(cls, target_type: str, target_sku: str) -> int:
        """
        统一计算单品（SINGLE）或组合装（BUNDLE）的参考可售库存。
        """
        if target_type == TargetTypeChoices.BUNDLE:
            return cls.calculate_bundle_bom_metrics(target_sku)["max_sellable_qty"]
        return cls.get_single_sku_available_stock(target_sku)


class SchemaService(BaseService):
    """
    平台类目 Schema 缓存（7 天）与基于 ChannelAttributeMapping 的自动预填计算服务
    """

    SCHEMA_CACHE_TTL_DAYS = 7

    @staticmethod
    def resolve_shop_for_platform(platform: str, shop_id: Optional[str] = None) -> Optional[ChannelShopConfig]:
        """
        按平台和可选 shop_id 查找可用店铺授权配置。
        """
        qs = ChannelShopConfig.objects.filter(platform=platform, is_active=True)
        if shop_id:
            shop = qs.filter(shop_id=shop_id).first() or qs.filter(id=shop_id).first()
            if shop:
                return shop
        return qs.order_by("-create_datetime").first()

    @classmethod
    def _is_schema_cache_fresh(
        cls,
        schema_obj: ChannelCategorySchema,
        ttl_days: Optional[int] = None,
    ) -> bool:
        effective_ttl = cls.SCHEMA_CACHE_TTL_DAYS if ttl_days is None else ttl_days
        if not schema_obj or not schema_obj.normalized_schema or not schema_obj.synced_at:
            return False
        now = timezone.now()
        synced_at = schema_obj.synced_at
        # 兼容 USE_TZ=False 与 USE_TZ=True 场景下的时间差计算
        if timezone.is_aware(now) != timezone.is_aware(synced_at):
            now = now.replace(tzinfo=None)
            synced_at = synced_at.replace(tzinfo=None)
        return (now - synced_at) <= timedelta(days=effective_ttl)

    @classmethod
    def get_or_sync_category_schema(
        cls,
        *,
        platform: str,
        category_id: str,
        shop: Optional[ChannelShopConfig] = None,
        force_refresh: bool = False,
        ttl_days: Optional[int] = None,
    ) -> Tuple[ChannelCategorySchema, bool]:
        """
        获取平台类目清洗后的 Schema（7 天缓存机制）。
        返回: (ChannelCategorySchema 实例, from_cache 布尔值)
        """
        platform_key = (platform or "").strip().upper()
        cid = (category_id or "").strip()

        cached = ChannelCategorySchema.objects.filter(
            platform=platform_key,
            category_id=cid,
        ).first()

        if not force_refresh and cached and cls._is_schema_cache_fresh(cached, ttl_days=ttl_days):
            return cached, True

        adapter = PlatformAdapterFactory.get_adapter(platform_key, shop=shop)
        raw_schema, normalized_schema = adapter.fetch_schema_with_raw(cid)

        schema_obj, _ = ChannelCategorySchema.objects.update_or_create(
            platform=platform_key,
            category_id=cid,
            defaults={
                "raw_schema": raw_schema if isinstance(raw_schema, (dict, list)) else {"raw": raw_schema},
                "normalized_schema": normalized_schema,
            },
        )
        return schema_obj, False

    @staticmethod
    def _extract_profile_field_value(profile: MasterProductProfile, field_key: str) -> Any:
        """
        按路径从 MasterProductProfile 提取属性值，支持：
        - 顶层字段：如 "brand_name"、"gtin_ean"、"weight_g"
        - 点分嵌套路径：如 "common_attributes.voltage"、"common_attributes.color"
        """
        key_path = (field_key or "").strip()
        if not key_path:
            return None

        parts = [p for p in key_path.split(".") if p]
        if not parts:
            return None

        current: Any = profile
        for part in parts:
            if current is None:
                return None
            if isinstance(current, dict):
                current = current.get(part)
            else:
                current = getattr(current, part, None)

        if isinstance(current, Decimal):
            return float(current)
        return current

    @staticmethod
    def _translate_mapped_value(raw_value: Any, value_mapping: Dict[str, Any]) -> Any:
        """
        根据 ChannelAttributeMapping.value_mapping 将母档案枚举值翻译为平台枚举 ID/值。
        支持单值精确匹配、大小写不敏感匹配以及列表逐项翻译。
        """
        if not isinstance(value_mapping, dict) or not value_mapping:
            return raw_value

        lower_map = {str(k).strip().lower(): v for k, v in value_mapping.items()}

        def _translate_single(val: Any) -> Any:
            if val is None:
                return None
            s_val = str(val).strip()
            if s_val in value_mapping:
                return value_mapping[s_val]
            if s_val.lower() in lower_map:
                return lower_map[s_val.lower()]
            return val

        if isinstance(raw_value, list):
            return [_translate_single(v) for v in raw_value]
        return _translate_single(raw_value)

    @classmethod
    def compute_prefilled_values(
        cls,
        *,
        platform: str,
        category_id: str,
        profile: MasterProductProfile,
    ) -> Dict[str, Any]:
        """
        结合 ChannelAttributeMapping 规则与 MasterProductProfile 计算前端动态表单预填值字典：
        1. 若配置了 local_field_key，则从母档案按字段路径取值并经由 value_mapping 翻译；
        2. 若母档案取值为空或未配置 local_field_key，则回退使用 default_value。
        """
        platform_key = (platform or "").strip().upper()
        cid = (category_id or "").strip()

        mappings = ChannelAttributeMapping.objects.filter(
            platform=platform_key,
            category_id=cid,
        )

        prefilled: Dict[str, Any] = {}
        for mapping in mappings:
            attr_id = (mapping.platform_attr_id or "").strip()
            if not attr_id:
                continue

            resolved_value: Any = None
            if (mapping.local_field_key or "").strip():
                raw_val = cls._extract_profile_field_value(profile, mapping.local_field_key)
                if raw_val not in (None, "", []):
                    resolved_value = cls._translate_mapped_value(raw_val, mapping.value_mapping or {})

            if resolved_value in (None, "", []) and mapping.default_value is not None:
                resolved_value = mapping.default_value

            if resolved_value not in (None, ""):
                prefilled[attr_id] = resolved_value

        return prefilled
