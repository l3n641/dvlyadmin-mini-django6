# -*- coding: utf-8 -*-

"""
@Remark: 多平台 PIM 与一键刊登模块 DRF 序列化器
"""
from decimal import Decimal
from typing import Any, Dict, List

from django.db import transaction
from rest_framework import serializers

from apps.goods.models import Goods
from apps.pim_listing.models import (
    ChannelAttributeMapping,
    ChannelListing,
    ChannelListingVariant,
    ChannelShopConfig,
    MasterProductProfile,
    PLATFORM_TO_SHOP_TYPE,
    PlatformChoices,
    SHOP_SITES_BY_TYPE,
    SHOP_TYPE_TO_PLATFORM,
    ShopAuthStatusChoices,
    ShopTypeChoices,
    TargetTypeChoices,
)
from apps.pim_listing.services.schema_service import BundleBomService
from utils.serializers import CustomModelSerializer


class MasterProductProfileSerializer(CustomModelSerializer):
    """
    标准产品母档案序列化器：
    - 支持持久化关联仓库商品明细 bom_items（物理单品最多 1 项，组合装可多项，均支持数量）
    - 创建/更新组合装（BUNDLE）母档案时，自动根据 bom_items 或 ProductBundleBOM 汇总子件克重并计算最大可售套数
    """
    bom_items = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        default=list,
        help_text="关联仓库商品明细（单品最多 1 项，组合装可多项），每项含 goods_code/child_sku、quantity 等",
    )
    max_sellable_qty = serializers.SerializerMethodField(help_text="最大可售数量（组合装按 BOM 木桶效应计算）")
    bom_calculated_weight_g = serializers.SerializerMethodField(help_text="BOM 自动汇总克重（g）")
    bom_calculated_cost = serializers.SerializerMethodField(help_text="关联商品自动汇总采购成本")
    bom_components = serializers.SerializerMethodField(help_text="组合装 BOM 子件库存与克重明细")

    class Meta:
        model = MasterProductProfile
        fields = [
            "id",
            "target_type",
            "target_sku",
            "standard_title",
            "brand_name",
            "gtin_ean",
            "retail_price",
            "purchase_cost",
            "weight_g",
            "length_cm",
            "width_cm",
            "height_cm",
            "images",
            "description_plain",
            "common_attributes",
            "bom_items",
            "updated_at",
            "create_datetime",
            "update_datetime",
            "max_sellable_qty",
            "bom_calculated_weight_g",
            "bom_calculated_cost",
            "bom_components",
        ]
        read_only_fields = ("id", "updated_at", "create_datetime", "update_datetime")

    @staticmethod
    def _normalize_bom_items(raw_items: Any) -> List[Dict[str, Any]]:
        if not raw_items:
            return []
        if not isinstance(raw_items, list):
            raise serializers.ValidationError({"bom_items": "关联商品明细必须为列表格式"})

        codes: List[str] = []
        parsed: List[Dict[str, Any]] = []
        for idx, item in enumerate(raw_items):
            if not isinstance(item, dict):
                raise serializers.ValidationError({"bom_items": f"第 {idx + 1} 项关联商品数据格式不正确"})
            sku = str(
                item.get("goods_code")
                or item.get("child_sku")
                or item.get("component_sku")
                or item.get("sku")
                or ""
            ).strip()
            if not sku:
                raise serializers.ValidationError({"bom_items": f"第 {idx + 1} 项关联商品缺少商品 SKU"})
            raw_qty = item.get("quantity", item.get("qty", 1))
            try:
                qty = int(raw_qty)
            except (TypeError, ValueError):
                raise serializers.ValidationError({"bom_items": f"商品 {sku} 的数量必须为正整数"})
            if qty < 1:
                raise serializers.ValidationError({"bom_items": f"商品 {sku} 的数量不能小于 1"})
            codes.append(sku)
            parsed.append({**item, "goods_code": sku, "child_sku": sku, "quantity": qty})

        goods_map = {
            g.goods_code: g
            for g in Goods.objects.filter(goods_code__in=codes, is_delete=False)
        }
        normalized: List[Dict[str, Any]] = []
        seen_codes = set()
        for item in parsed:
            sku = item["goods_code"]
            if sku in seen_codes:
                raise serializers.ValidationError({"bom_items": f"关联商品列表中存在重复 SKU：{sku}"})
            seen_codes.add(sku)
            g = goods_map.get(sku)
            normalized.append(
                {
                    "goods_id": str(item.get("goods_id") or (g.id if g else "")),
                    "goods_code": sku,
                    "child_sku": sku,
                    "spu": str(item.get("spu") or (g.spu if g else "") or ""),
                    "goods_desc": str(item.get("goods_desc") or (g.goods_desc if g else "") or ""),
                    "goods_image": str(item.get("goods_image") or (g.goods_image if g else "") or ""),
                    "goods_cost": float(
                        item.get("goods_cost")
                        if item.get("goods_cost") is not None
                        else (g.goods_cost if g else 0)
                    ),
                    "goods_weight": int(
                        round(
                            float(
                                item.get("goods_weight")
                                if item.get("goods_weight") is not None
                                else (g.goods_weight if g else 0)
                            )
                        )
                    ),
                    "quantity": int(item["quantity"]),
                }
            )
        return normalized

    def validate(self, attrs):
        target_type = attrs.get(
            "target_type",
            self.instance.target_type if self.instance is not None else TargetTypeChoices.SINGLE,
        )
        if "bom_items" in attrs:
            normalized = self._normalize_bom_items(attrs["bom_items"])
            if target_type == TargetTypeChoices.SINGLE and len(normalized) > 1:
                raise serializers.ValidationError(
                    {"bom_items": "物理单品（SINGLE）最多只能选择 1 个商品 SKU"}
                )
            attrs["bom_items"] = normalized
        elif self.instance is not None and target_type == TargetTypeChoices.SINGLE:
            existing_items = self.instance.bom_items or []
            if len(existing_items) > 1:
                raise serializers.ValidationError(
                    {"bom_items": "切换为物理单品（SINGLE）时，最多只能保留 1 个商品 SKU"}
                )
        return attrs

    def _get_bom_metrics(self, obj: MasterProductProfile) -> Dict[str, Any]:
        cached = getattr(obj, "_cached_bom_metrics", None)
        if cached is not None:
            return cached
        saved_items = obj.bom_items if isinstance(obj.bom_items, list) and len(obj.bom_items) > 0 else None
        if obj.target_type == TargetTypeChoices.BUNDLE:
            metrics = BundleBomService.calculate_bundle_bom_metrics(obj.target_sku, bom_items=saved_items)
        elif saved_items:
            metrics = BundleBomService.calculate_bundle_bom_metrics(obj.target_sku, bom_items=saved_items)
        else:
            metrics = {
                "total_weight_g": int(obj.weight_g or 0),
                "max_sellable_qty": BundleBomService.get_single_sku_available_stock(obj.target_sku),
                "components": [],
            }
        setattr(obj, "_cached_bom_metrics", metrics)
        return metrics

    @staticmethod
    def _calculate_bom_items_cost(bom_items: Any) -> Decimal:
        total = Decimal("0.00")
        if not isinstance(bom_items, list):
            return total
        for item in bom_items:
            if not isinstance(item, dict):
                continue
            try:
                cost = Decimal(str(item.get("goods_cost") or 0))
                qty = max(1, int(item.get("quantity") or 1))
                total += cost * qty
            except Exception:
                continue
        return total.quantize(Decimal("0.01"))

    def get_max_sellable_qty(self, obj: MasterProductProfile) -> int:
        return int(self._get_bom_metrics(obj)["max_sellable_qty"])

    def get_bom_calculated_weight_g(self, obj: MasterProductProfile) -> int:
        return int(self._get_bom_metrics(obj)["total_weight_g"])

    def get_bom_calculated_cost(self, obj: MasterProductProfile) -> float:
        return float(self._calculate_bom_items_cost(obj.bom_items))

    def get_bom_components(self, obj: MasterProductProfile) -> List[Dict[str, Any]]:
        return list(self._get_bom_metrics(obj)["components"])

    def create(self, validated_data):
        bom_items = validated_data.get("bom_items") or []
        target_type = validated_data.get("target_type", TargetTypeChoices.SINGLE)
        target_sku = validated_data.get("target_sku", "")

        if "purchase_cost" not in self.initial_data and bom_items:
            validated_data["purchase_cost"] = self._calculate_bom_items_cost(bom_items)

        bom_metrics = None
        if target_type == TargetTypeChoices.BUNDLE:
            bom_metrics = BundleBomService.calculate_bundle_bom_metrics(
                target_sku,
                bom_items=bom_items if bom_items else None,
            )
            if not validated_data.get("weight_g") and bom_metrics["total_weight_g"] > 0:
                validated_data["weight_g"] = bom_metrics["total_weight_g"]
        elif bom_items:
            bom_metrics = BundleBomService.calculate_bundle_bom_metrics(target_sku, bom_items=bom_items)
            if not validated_data.get("weight_g") and bom_metrics["total_weight_g"] > 0:
                validated_data["weight_g"] = bom_metrics["total_weight_g"]
        elif not validated_data.get("weight_g"):
            single_weight = BundleBomService.get_single_sku_weight_g(target_sku)
            if single_weight > 0:
                validated_data["weight_g"] = single_weight

        instance = super().create(validated_data)
        if bom_metrics is not None:
            setattr(instance, "_cached_bom_metrics", bom_metrics)
        return instance

    def update(self, instance, validated_data):
        bom_items = validated_data.get("bom_items", instance.bom_items) or []
        target_type = validated_data.get("target_type", instance.target_type)
        target_sku = validated_data.get("target_sku", instance.target_sku)

        if "purchase_cost" not in self.initial_data and "bom_items" in validated_data:
            validated_data["purchase_cost"] = self._calculate_bom_items_cost(bom_items)

        bom_metrics = None
        if target_type == TargetTypeChoices.BUNDLE:
            bom_metrics = BundleBomService.calculate_bundle_bom_metrics(
                target_sku,
                bom_items=bom_items if bom_items else None,
            )
            weight_in_payload = validated_data.get("weight_g", instance.weight_g)
            if not weight_in_payload and bom_metrics["total_weight_g"] > 0:
                validated_data["weight_g"] = bom_metrics["total_weight_g"]
        elif bom_items:
            bom_metrics = BundleBomService.calculate_bundle_bom_metrics(target_sku, bom_items=bom_items)
            weight_in_payload = validated_data.get("weight_g", instance.weight_g)
            if not weight_in_payload and bom_metrics["total_weight_g"] > 0:
                validated_data["weight_g"] = bom_metrics["total_weight_g"]

        updated = super().update(instance, validated_data)
        if bom_metrics is not None:
            setattr(updated, "_cached_bom_metrics", bom_metrics)
        elif hasattr(updated, "_cached_bom_metrics"):
            delattr(updated, "_cached_bom_metrics")
        return updated


class ChannelShopConfigSerializer(CustomModelSerializer):
    """
    多平台店铺授权配置序列化器
    支持传入 shop_type（1-mercado / 2-shopee / 3-amazon）或 platform，自动保持二者一致；
    shop_id 留空时在创建阶段自动生成唯一标识。
    """
    shop_type = serializers.ChoiceField(
        choices=ShopTypeChoices.choices,
        required=False,
        help_text="店铺类型：1-mercado 2-shopee 3-amazon",
    )
    platform = serializers.ChoiceField(
        choices=PlatformChoices.choices,
        required=False,
        help_text="所属平台：MERCADO / SHOPEE / AMAZON",
    )
    shop_id = serializers.CharField(
        max_length=64,
        required=False,
        allow_blank=True,
        help_text="店铺唯一标识（留空则自动生成）",
    )
    shop_type_display = serializers.CharField(source="get_shop_type_display", read_only=True)
    site_name = serializers.CharField(read_only=True)
    auth_status_display = serializers.CharField(source="get_auth_status_display", read_only=True)
    meli_user_id = serializers.SerializerMethodField()
    meli_nickname = serializers.SerializerMethodField()
    has_oauth_token = serializers.SerializerMethodField()
    has_refresh_token = serializers.SerializerMethodField()

    class Meta:
        model = ChannelShopConfig
        fields = [
            "id",
            "shop_type",
            "shop_type_display",
            "platform",
            "site",
            "site_name",
            "shop_id",
            "shop_name",
            "sync_platform_warehouse_order",
            "auth_status",
            "auth_status_display",
            "auth_expires_at",
            "meli_user_id",
            "meli_nickname",
            "has_oauth_token",
            "has_refresh_token",
            "credentials",
            "is_active",
            "create_datetime",
            "update_datetime",
        ]
        read_only_fields = (
            "id",
            "shop_type_display",
            "site_name",
            "auth_status_display",
            "meli_user_id",
            "meli_nickname",
            "has_oauth_token",
            "has_refresh_token",
            "create_datetime",
            "update_datetime",
        )

    def get_meli_user_id(self, obj: ChannelShopConfig) -> str:
        return str((obj.credentials or {}).get("user_id") or "")

    def get_meli_nickname(self, obj: ChannelShopConfig) -> str:
        return str((obj.credentials or {}).get("nickname") or "")

    def get_has_oauth_token(self, obj: ChannelShopConfig) -> bool:
        return bool((obj.credentials or {}).get("access_token"))

    def get_has_refresh_token(self, obj: ChannelShopConfig) -> bool:
        return bool((obj.credentials or {}).get("refresh_token"))

    def validate_shop_id(self, value: str) -> str:
        cleaned = (value or "").strip()
        if not cleaned:
            return ""
        qs = ChannelShopConfig.objects.filter(shop_id=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("该店铺唯一标识 (shop_id) 已存在，请更换")
        return cleaned

    def validate(self, attrs):
        shop_type = attrs.get("shop_type")
        platform = attrs.get("platform")

        if shop_type is not None and platform:
            expected_platform = SHOP_TYPE_TO_PLATFORM.get(int(shop_type))
            if expected_platform != platform:
                raise serializers.ValidationError(
                    {"platform": f"店铺类型({shop_type})与所属平台({platform})不一致"}
                )
        elif shop_type is not None:
            attrs["platform"] = SHOP_TYPE_TO_PLATFORM[int(shop_type)]
        elif platform:
            attrs["shop_type"] = PLATFORM_TO_SHOP_TYPE[platform]
        elif self.instance is None:
            attrs["shop_type"] = ShopTypeChoices.MERCADO
            attrs["platform"] = PlatformChoices.MERCADO

        resolved_type = int(attrs.get("shop_type") or (self.instance.shop_type if self.instance else ShopTypeChoices.MERCADO))
        if "site" in attrs:
            attrs["site"] = (attrs["site"] or "").strip().upper()
        if not attrs.get("site") and self.instance is None:
            default_sites = SHOP_SITES_BY_TYPE.get(resolved_type) or []
            attrs["site"] = default_sites[0]["code"] if default_sites else ""

        if "shop_id" in attrs and not attrs["shop_id"] and self.instance is not None:
            # 更新时未传 shop_id 则保留原值
            attrs.pop("shop_id")

        return attrs


class ChannelAttributeMappingSerializer(CustomModelSerializer):
    """
    标准属性 -> 平台属性映射序列化器
    """
    class Meta:
        model = ChannelAttributeMapping
        fields = [
            "id",
            "platform",
            "category_id",
            "local_field_key",
            "platform_attr_id",
            "value_mapping",
            "default_value",
            "create_datetime",
            "update_datetime",
        ]
        read_only_fields = ("id", "create_datetime", "update_datetime")


class ChannelListingVariantSerializer(CustomModelSerializer):
    """
    刊登变体明细嵌套序列化器
    """
    id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    master_profile_title = serializers.SerializerMethodField()
    reference_stock = serializers.SerializerMethodField()

    class Meta:
        model = ChannelListingVariant
        fields = [
            "id",
            "master_profile",
            "master_profile_title",
            "target_type",
            "target_sku",
            "seller_sku",
            "variant_attributes",
            "price",
            "available_quantity",
            "reference_stock",
            "picture_url",
            "platform_variation_id",
            "create_datetime",
            "update_datetime",
        ]
        read_only_fields = ("create_datetime", "update_datetime")

    def get_master_profile_title(self, obj: ChannelListingVariant) -> str:
        return obj.master_profile.standard_title if obj.master_profile_id and obj.master_profile else ""

    def get_reference_stock(self, obj: ChannelListingVariant) -> int:
        return BundleBomService.calculate_target_available_stock(obj.target_type, obj.target_sku)


class ChannelListingSerializer(CustomModelSerializer):
    """
    平台刊登主表序列化器（支持嵌套 variants 增删改查）
    """
    variants = ChannelListingVariantSerializer(many=True, required=False)
    platform = serializers.ChoiceField(choices=PlatformChoices.choices, required=False)
    shop_name = serializers.CharField(source="shop.shop_name", read_only=True)
    shop_code = serializers.CharField(source="shop.shop_id", read_only=True)
    variant_count = serializers.SerializerMethodField()

    class Meta:
        model = ChannelListing
        fields = [
            "id",
            "shop",
            "shop_name",
            "shop_code",
            "platform",
            "category_id",
            "title",
            "description",
            "pictures",
            "has_variations",
            "spu_attributes",
            "extra_config",
            "platform_item_id",
            "status",
            "error_message",
            "updated_at",
            "create_datetime",
            "update_datetime",
            "variant_count",
            "variants",
        ]
        read_only_fields = ("id", "updated_at", "create_datetime", "update_datetime")

    def get_variant_count(self, obj: ChannelListing) -> int:
        return len(obj.variants.all())

    def validate(self, attrs):
        shop = attrs.get("shop") or (self.instance.shop if self.instance else None)
        platform = attrs.get("platform")
        if shop is not None:
            if not platform:
                attrs["platform"] = shop.platform
            elif platform != shop.platform:
                raise serializers.ValidationError(
                    {"platform": f"刊登平台（{platform}）与所选店铺所属平台（{shop.platform}）不一致"}
                )
        elif not platform and not self.instance:
            raise serializers.ValidationError({"platform": "请选择所属平台或关联店铺"})
        return attrs

    def _audit_kwargs(self) -> Dict[str, Any]:
        audit: Dict[str, Any] = {}
        user = getattr(self.request, "user", None) if self.request else None
        if user and str(user) != "AnonymousUser":
            audit["creator"] = user
            audit["modifier"] = getattr(user, "id", None)
            audit["dept_belong"] = getattr(user, "dept_id", None)
        return audit

    @transaction.atomic
    def create(self, validated_data):
        variants_data = validated_data.pop("variants", [])
        listing = super().create(validated_data)

        audit = self._audit_kwargs()
        for v_data in variants_data:
            v_payload = dict(v_data)
            v_payload.pop("id", None)
            ChannelListingVariant.objects.create(
                listing=listing,
                **audit,
                **v_payload,
            )

        return listing

    @transaction.atomic
    def update(self, instance, validated_data):
        variants_data = validated_data.pop("variants", None)
        listing = super().update(instance, validated_data)

        if variants_data is not None:
            existing_map = {str(v.id): v for v in listing.variants.all()}
            keep_ids = set()
            audit = self._audit_kwargs()

            for v_data in variants_data:
                v_payload = dict(v_data)
                raw_id = v_payload.pop("id", None)
                var_id = str(raw_id).strip() if raw_id else ""

                if var_id and var_id in existing_map:
                    variant_obj = existing_map[var_id]
                    for field_name, field_val in v_payload.items():
                        setattr(variant_obj, field_name, field_val)
                    if "modifier" in audit:
                        variant_obj.modifier = audit["modifier"]
                    variant_obj.save()
                    keep_ids.add(var_id)
                else:
                    created_var = ChannelListingVariant.objects.create(
                        listing=listing,
                        **audit,
                        **v_payload,
                    )
                    keep_ids.add(str(created_var.id))

            # 删除本次提交中已移除的变体
            delete_ids = [vid for vid in existing_map.keys() if vid not in keep_ids]
            if delete_ids:
                listing.variants.filter(id__in=delete_ids).delete()

            if getattr(listing, "_prefetched_objects_cache", None):
                listing._prefetched_objects_cache = {}

        return listing
