# -*- coding: utf-8 -*-

"""
@Remark: Shopee 巴西站（Open Platform v2）平台适配器实现
"""
from decimal import Decimal
import hashlib
import hmac
import time
from typing import Any, Dict, List, Optional, Tuple

import requests

from apps.pim_listing.models import ChannelListing, PlatformChoices
from apps.pim_listing.services.adapters.base import (
    BasePlatformAdapter,
    ListingValidationError,
    NormalizedSchemaBuilder,
    PlatformAPIError,
)


class ShopeeAdapter(BasePlatformAdapter):
    """
    Shopee BR (Open Platform v2) 适配器：
    - 类目预测: GET /api/v2/product/category_recommend
    - 属性树拉取与清洗: GET /api/v2/product/get_attribute_tree
    - 建品与多变体结构: POST /api/v2/product/add_item + POST /api/v2/product/init_tier_variation
    """

    platform = PlatformChoices.SHOPEE
    BASE_URL = "https://partner.shopeemobile.com"
    DEFAULT_LANGUAGE = "pt-BR"
    TITLE_MAX_LENGTH = 120
    MAX_TIER_LEVELS = 2

    def _get_base_url(self) -> str:
        return str(self.credentials.get("base_url") or self.BASE_URL).rstrip("/")

    def _get_shop_id(self) -> int:
        raw_shop_id = self.credentials.get("shop_id") or (self.shop.shop_id if self.shop else None)
        if not raw_shop_id:
            raise PlatformAPIError("Shopee 店铺授权缺少 shop_id")
        try:
            return int(raw_shop_id)
        except (TypeError, ValueError) as exc:
            raise PlatformAPIError(f"Shopee shop_id 必须为整数: {raw_shop_id}") from exc

    def _get_partner_credentials(self) -> Tuple[int, str, str, int]:
        creds = self._require_credentials("partner_id", "partner_key", "access_token")
        try:
            partner_id = int(creds["partner_id"])
        except (TypeError, ValueError) as exc:
            raise PlatformAPIError(f"Shopee partner_id 必须为整数: {creds['partner_id']}") from exc
        partner_key = str(creds["partner_key"])
        access_token = str(creds["access_token"])
        shop_id = self._get_shop_id()
        return partner_id, partner_key, access_token, shop_id

    @staticmethod
    def generate_sign(
        partner_id: int,
        partner_key: str,
        api_path: str,
        timestamp: int,
        access_token: str = "",
        shop_id: Optional[int] = None,
    ) -> str:
        """
        Shopee Open Platform v2 HMAC-SHA256 签名算法：
        base_string = f"{partner_id}{api_path}{timestamp}{access_token}{shop_id}"
        """
        shop_part = "" if shop_id is None else str(shop_id)
        base_string = f"{partner_id}{api_path}{timestamp}{access_token}{shop_part}"
        return hmac.new(
            partner_key.encode("utf-8"),
            base_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _request(
        self,
        method: str,
        api_path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        partner_id, partner_key, access_token, shop_id = self._get_partner_credentials()
        timestamp = int(time.time())
        sign = self.generate_sign(
            partner_id=partner_id,
            partner_key=partner_key,
            api_path=api_path,
            timestamp=timestamp,
            access_token=access_token,
            shop_id=shop_id,
        )

        query_params: Dict[str, Any] = {
            "partner_id": partner_id,
            "timestamp": timestamp,
            "access_token": access_token,
            "shop_id": shop_id,
            "sign": sign,
        }
        if params:
            query_params.update(params)

        url = f"{self._get_base_url()}{api_path}"
        try:
            response = self.session.request(
                method=method.upper(),
                url=url,
                params=query_params,
                json=json_body,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise PlatformAPIError(f"Shopee 接口请求异常 ({api_path}): {exc}") from exc

        try:
            data = response.json()
        except ValueError:
            data = response.text

        if not response.ok:
            raise PlatformAPIError(
                f"Shopee API HTTP 失败 ({method.upper()} {api_path}): HTTP {response.status_code} {data}",
                status_code=response.status_code,
                response_body=data,
            )

        if isinstance(data, dict) and data.get("error"):
            err = data.get("error")
            msg = data.get("message") or data.get("warning") or ""
            raise PlatformAPIError(
                f"Shopee API 业务错误 ({api_path}): {err} - {msg}".strip(" -"),
                status_code=response.status_code,
                response_body=data,
            )

        return data if isinstance(data, dict) else {"response": data}

    @classmethod
    def _pick_localized_name(
        cls,
        item: Dict[str, Any],
        *,
        preferred_lang: str = DEFAULT_LANGUAGE,
        fallback_keys: Tuple[str, ...] = ("display_attribute_name", "original_attribute_name", "name"),
    ) -> str:
        multi_lang = item.get("multi_lang") or []
        if isinstance(multi_lang, list):
            lang_map = {
                str(entry.get("language", "")).lower(): str(entry.get("value", "")).strip()
                for entry in multi_lang
                if isinstance(entry, dict) and entry.get("value")
            }
            for candidate in (preferred_lang.lower(), "pt-br", "pt", "en"):
                if lang_map.get(candidate):
                    return lang_map[candidate]
        for key in fallback_keys:
            if item.get(key):
                return str(item[key]).strip()
        return str(item.get("attribute_id") or item.get("value_id") or "")

    @staticmethod
    def _map_field_type(attr: Dict[str, Any]) -> str:
        input_type = str(attr.get("input_type") or "").upper()
        validation_type = str(attr.get("input_validation_type") or "").upper()
        units = attr.get("attribute_unit") or []
        values = attr.get("attribute_value_list") or []

        if input_type == "BOOLEAN" or validation_type == "BOOLEAN":
            return "boolean"
        if input_type in ("MULTIPLE_SELECT", "MULTIPLE_SELECT_COMBO_BOX"):
            return "multi_select"
        if units or input_type == "QUANTITATIVE_WITH_UNIT":
            return "number_unit"
        if input_type in ("DROP_DOWN", "COMBO_BOX"):
            return "select"
        if input_type in ("TEXT_FILED", "TEXT_FIELD", "FREE_TEXT_FILED", "FREE_TEXT_FIELD"):
            return "text"
        if values:
            return "select"
        return "text"

    def predict_category(self, title: str) -> List[Dict[str, Any]]:
        query = (title or "").strip()
        if not query:
            return []

        data = self._request(
            "GET",
            "/api/v2/product/category_recommend",
            params={"item_name": query},
        )
        resp = data.get("response") or {}
        category_ids = resp.get("category_id") or resp.get("category_list") or []

        predictions: List[Dict[str, Any]] = []
        for entry in category_ids:
            if isinstance(entry, dict):
                cid = entry.get("category_id") or entry.get("id")
                cname = entry.get("display_category_name") or entry.get("category_name") or ""
                if cid is not None:
                    predictions.append({"category_id": str(cid), "category_name": str(cname)})
            elif entry is not None:
                predictions.append({"category_id": str(entry), "category_name": ""})
        return predictions

    def fetch_raw_schema(self, category_id: str) -> Dict[str, Any]:
        cid = (category_id or "").strip()
        if not cid:
            raise ListingValidationError("Shopee category_id 不能为空")
        try:
            cid_int = int(cid)
        except ValueError as exc:
            raise ListingValidationError(f"Shopee category_id 必须为数字 ID: {cid}") from exc

        language = str(self.credentials.get("language") or self.DEFAULT_LANGUAGE)
        return self._request(
            "GET",
            "/api/v2/product/get_attribute_tree",
            params={
                "category_id_list": str(cid_int),
                "language": language,
            },
        )

    def _extract_attribute_nodes(self, raw_data: Any) -> List[Dict[str, Any]]:
        """
        兼容 Shopee v2 get_attribute_tree 及 get_attributes 两种响应结构，
        并递归扁平化属性树中的子节点（child_attribute_list）。
        """
        root_nodes: List[Dict[str, Any]] = []
        if isinstance(raw_data, list):
            root_nodes = raw_data
        elif isinstance(raw_data, dict):
            resp = raw_data.get("response") if isinstance(raw_data.get("response"), dict) else raw_data
            tree_list = resp.get("list") or []
            if isinstance(tree_list, list) and tree_list:
                for entry in tree_list:
                    if isinstance(entry, dict):
                        root_nodes.extend(entry.get("attribute_tree") or [])
            elif isinstance(resp.get("attribute_tree"), list):
                root_nodes = resp["attribute_tree"]
            elif isinstance(resp.get("attribute_list"), list):
                root_nodes = resp["attribute_list"]

        flattened: List[Dict[str, Any]] = []
        seen_ids = set()

        def _walk(nodes: List[Dict[str, Any]]) -> None:
            for node in nodes:
                if not isinstance(node, dict):
                    continue
                attr_id = node.get("attribute_id")
                if attr_id is not None and str(attr_id) not in seen_ids:
                    seen_ids.add(str(attr_id))
                    flattened.append(node)
                for val in node.get("attribute_value_list") or []:
                    if isinstance(val, dict) and isinstance(val.get("child_attribute_list"), list):
                        _walk(val["child_attribute_list"])

        _walk(root_nodes)
        return flattened

    def normalize_schema(self, category_id: str, raw_data: Any) -> Dict[str, Any]:
        language = str(self.credentials.get("language") or self.DEFAULT_LANGUAGE)
        nodes = self._extract_attribute_nodes(raw_data)

        required_fields: List[Dict[str, Any]] = []
        variation_fields: List[Dict[str, Any]] = []
        optional_fields: List[Dict[str, Any]] = []

        for attr in nodes:
            attr_id = attr.get("attribute_id")
            if attr_id is None:
                continue

            is_required = bool(attr.get("is_mandatory") or attr.get("mandatory"))
            is_variation = bool(
                attr.get("is_variation")
                or str(attr.get("attribute_type") or "").upper() == "VARIATION"
            )
            field_type = self._map_field_type(attr)
            field_name = self._pick_localized_name(
                attr,
                preferred_lang=language,
                fallback_keys=("display_attribute_name", "original_attribute_name", "name"),
            )

            options = [
                {
                    "id": str(val.get("value_id", "")),
                    "name": self._pick_localized_name(
                        val,
                        preferred_lang=language,
                        fallback_keys=("display_value_name", "original_value_name", "name"),
                    ),
                }
                for val in (attr.get("attribute_value_list") or [])
                if isinstance(val, dict) and val.get("value_id") is not None
            ]

            units = [
                {"id": str(u), "name": str(u)}
                for u in (attr.get("attribute_unit") or [])
                if u not in (None, "")
            ]

            field_item = NormalizedSchemaBuilder.build_field(
                field_id=str(attr_id),
                name=field_name,
                field_type=field_type,
                options=options,
                units=units,
                is_required=is_required,
            )

            if is_variation:
                variation_fields.append(field_item)
            elif is_required:
                required_fields.append(field_item)
            else:
                optional_fields.append(field_item)

        return NormalizedSchemaBuilder.build_schema(
            platform=self.platform,
            category_id=str(category_id),
            required_fields=required_fields,
            variation_fields=variation_fields,
            optional_fields=optional_fields,
        )

    def fetch_schema_with_raw(self, category_id: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        raw = self.fetch_raw_schema(category_id)
        normalized = self.normalize_schema(category_id, raw)
        return raw, normalized

    def fetch_and_normalize_schema(self, category_id: str) -> Dict[str, Any]:
        _, normalized = self.fetch_schema_with_raw(category_id)
        return normalized

    def validate_before_publish(self, listing: ChannelListing) -> None:
        if listing.platform != self.platform:
            raise ListingValidationError(
                f"平台不匹配：期望 {self.platform}，实际为 {listing.platform}"
            )

        cid = (listing.category_id or "").strip()
        if not cid or not cid.isdigit():
            raise ListingValidationError("Shopee 刊登必须指定有效的数字类目 ID（category_id）")

        title = (listing.title or "").strip()
        if not title:
            raise ListingValidationError("Shopee 刊登标题不能为空")
        if len(title) > self.TITLE_MAX_LENGTH:
            raise ListingValidationError(
                f"Shopee 标题长度不能超过 {self.TITLE_MAX_LENGTH} 个字符（当前 {len(title)} 字符）"
            )

        variants = self._get_listing_variants(listing)
        if not variants:
            raise ListingValidationError("刊登链接至少需要包含 1 条变体明细记录")

        for variant in variants:
            if variant.price is None or Decimal(variant.price) <= 0:
                raise ListingValidationError(
                    f"变体 {variant.seller_sku or variant.target_sku} 售价必须大于 0"
                )

        if listing.has_variations:
            tier_names: List[str] = []
            for variant in variants:
                attrs = variant.variant_attributes or []
                if not attrs:
                    raise ListingValidationError(
                        f"Shopee 多变体模式要求变体 {variant.seller_sku or variant.target_sku} 填写变体属性（variant_attributes）"
                    )
                for attr in attrs:
                    if isinstance(attr, dict):
                        tier_name = str(attr.get("name") or attr.get("id") or "").strip()
                        if tier_name and tier_name not in tier_names:
                            tier_names.append(tier_name)
            if len(tier_names) > self.MAX_TIER_LEVELS:
                raise ListingValidationError(
                    f"Shopee 多变体最多支持 {self.MAX_TIER_LEVELS} 层规格维度（当前检测到 {len(tier_names)} 层）"
                )

    @staticmethod
    def _build_shopee_attributes(spu_attributes: List[Any]) -> List[Dict[str, Any]]:
        result: List[Dict[str, Any]] = []
        for attr in spu_attributes or []:
            if not isinstance(attr, dict) or attr.get("id") in (None, ""):
                continue
            try:
                attr_id = int(attr["id"])
            except (TypeError, ValueError):
                continue

            if isinstance(attr.get("attribute_value_list"), list):
                value_list = attr["attribute_value_list"]
            else:
                val_entry: Dict[str, Any] = {}
                if attr.get("value_id") not in (None, ""):
                    try:
                        val_entry["value_id"] = int(attr["value_id"])
                    except (TypeError, ValueError):
                        val_entry["value_id"] = 0
                else:
                    val_entry["value_id"] = 0

                if attr.get("value_name") not in (None, ""):
                    val_entry["original_value_name"] = str(attr["value_name"])
                if attr.get("value_unit") not in (None, ""):
                    val_entry["value_unit"] = str(attr["value_unit"])
                value_list = [val_entry]

            result.append(
                {
                    "attribute_id": attr_id,
                    "attribute_value_list": value_list,
                }
            )
        return result

    def build_item_payload(self, listing: ChannelListing) -> Dict[str, Any]:
        variants = self._get_listing_variants(listing)
        extra = listing.extra_config or {}
        first_variant = variants[0]
        master = first_variant.master_profile

        # 重量（kg）：优先取 extra_config.weight，其次从母档案 weight_g 换算
        weight_kg = extra.get("weight")
        if weight_kg is None:
            if master and master.weight_g:
                weight_kg = round(float(master.weight_g) / 1000.0, 3)
            else:
                weight_kg = 0.5

        total_stock = sum(int(v.available_quantity) for v in variants)
        base_price = float(min(Decimal(v.price) for v in variants))

        image_ids: List[str] = []
        image_urls: List[str] = []
        for pic in listing.pictures or []:
            if isinstance(pic, dict):
                if pic.get("image_id"):
                    image_ids.append(str(pic["image_id"]))
                elif pic.get("url") or pic.get("source"):
                    image_urls.append(str(pic.get("url") or pic.get("source")))
            elif isinstance(pic, str) and pic.strip():
                if pic.strip().startswith(("http://", "https://")):
                    image_urls.append(pic.strip())
                else:
                    image_ids.append(pic.strip())

        image_payload: Dict[str, Any] = {}
        if image_ids:
            image_payload["image_id_list"] = image_ids
        if image_urls:
            image_payload["image_url_list"] = image_urls

        logistic_info = extra.get("logistic_info")
        if not logistic_info and extra.get("logistic_id"):
            logistic_ids = (
                extra["logistic_id"]
                if isinstance(extra["logistic_id"], list)
                else [extra["logistic_id"]]
            )
            logistic_info = [
                {"logistic_id": int(lid), "enabled": True}
                for lid in logistic_ids
                if lid not in (None, "")
            ]

        days_to_ship = extra.get("days_to_ship")
        if days_to_ship is not None and int(days_to_ship) > 2:
            pre_order = {"is_pre_order": True, "days_to_ship": int(days_to_ship)}
        else:
            pre_order = {"is_pre_order": False}

        payload: Dict[str, Any] = {
            "category_id": int(listing.category_id),
            "item_name": (listing.title or "").strip(),
            "description": (listing.description or listing.title or "").strip(),
            "original_price": base_price,
            "seller_stock": [{"stock": total_stock}],
            "weight": float(weight_kg),
            "item_status": str(extra.get("item_status") or "NORMAL"),
            "condition": str(extra.get("condition") or "NEW"),
            "pre_order": pre_order,
            "image": image_payload,
            "attribute_list": self._build_shopee_attributes(listing.spu_attributes or []),
            "brand": extra.get("brand") or {"brand_id": 0, "original_brand_name": "NoBrand"},
        }

        if logistic_info:
            payload["logistic_info"] = logistic_info

        if not listing.has_variations:
            item_sku = (first_variant.seller_sku or first_variant.target_sku or "").strip()
            if item_sku:
                payload["item_sku"] = item_sku
        elif extra.get("item_sku"):
            payload["item_sku"] = str(extra["item_sku"])

        # 包装尺寸（cm）
        dimension = extra.get("dimension")
        if not dimension and master and (master.length_cm or master.width_cm or master.height_cm):
            dimension = {
                "package_length": int(round(float(master.length_cm or 0))),
                "package_width": int(round(float(master.width_cm or 0))),
                "package_height": int(round(float(master.height_cm or 0))),
            }
        if dimension:
            payload["dimension"] = dimension

        return payload

    def build_tier_variation_payload(self, item_id: int, listing: ChannelListing) -> Dict[str, Any]:
        """
        构造 Shopee v2 init_tier_variation 多变体建品结构（支持单品/组合装混编且各变体独立定价）
        """
        variants = self._get_listing_variants(listing)
        tier_order: List[str] = []
        tier_options: Dict[str, List[Dict[str, Any]]] = {}
        tier_option_index: Dict[str, Dict[str, int]] = {}

        for variant in variants:
            for attr_pos, attr in enumerate(variant.variant_attributes or []):
                if not isinstance(attr, dict):
                    continue
                tier_name = str(attr.get("name") or attr.get("id") or f"Tier{attr_pos + 1}").strip()
                option_name = str(attr.get("value_name") or attr.get("value_id") or "").strip()
                if not tier_name or not option_name:
                    continue

                if tier_name not in tier_order:
                    tier_order.append(tier_name)
                    tier_options[tier_name] = []
                    tier_option_index[tier_name] = {}

                if option_name not in tier_option_index[tier_name]:
                    opt_entry: Dict[str, Any] = {"option": option_name}
                    # Shopee 仅允许第 1 层规格携带变体图
                    if tier_order.index(tier_name) == 0 and (variant.picture_url or "").strip():
                        pic = variant.picture_url.strip()
                        if pic.startswith(("http://", "https://")):
                            opt_entry["image"] = {"image_url": pic}
                        else:
                            opt_entry["image"] = {"image_id": pic}
                    tier_option_index[tier_name][option_name] = len(tier_options[tier_name])
                    tier_options[tier_name].append(opt_entry)

        tier_variation = [
            {
                "name": tier_name,
                "option_list": tier_options[tier_name],
            }
            for tier_name in tier_order
        ]

        models_payload: List[Dict[str, Any]] = []
        for variant in variants:
            attr_map: Dict[str, str] = {}
            for attr_pos, attr in enumerate(variant.variant_attributes or []):
                if isinstance(attr, dict):
                    tier_name = str(attr.get("name") or attr.get("id") or f"Tier{attr_pos + 1}").strip()
                    option_name = str(attr.get("value_name") or attr.get("value_id") or "").strip()
                    if tier_name and option_name:
                        attr_map[tier_name] = option_name

            tier_index = [
                tier_option_index[tier_name].get(attr_map.get(tier_name, ""), 0)
                for tier_name in tier_order
            ]
            model_sku = (variant.seller_sku or variant.target_sku or "").strip()
            models_payload.append(
                {
                    "tier_index": tier_index,
                    "original_price": float(variant.price),
                    "seller_stock": [{"stock": int(variant.available_quantity)}],
                    "model_sku": model_sku,
                }
            )

        return {
            "item_id": int(item_id),
            "tier_variation": tier_variation,
            "model": models_payload,
        }

    def publish_item(self, listing: ChannelListing) -> Dict[str, Any]:
        variants = self._get_listing_variants(listing)
        item_payload = self.build_item_payload(listing)
        add_resp = self._request("POST", "/api/v2/product/add_item", json_body=item_payload)

        resp_body = add_resp.get("response") or {}
        item_id = resp_body.get("item_id")
        if not item_id:
            raise PlatformAPIError(
                f"Shopee 建品响应缺少 item_id: {add_resp}",
                response_body=add_resp,
            )

        variant_ids: Dict[str, str] = {}
        variant_ids_by_sku: Dict[str, str] = {}
        tier_resp = None

        if listing.has_variations:
            tier_payload = self.build_tier_variation_payload(int(item_id), listing)
            tier_resp = self._request(
                "POST",
                "/api/v2/product/init_tier_variation",
                json_body=tier_payload,
            )
            tier_body = tier_resp.get("response") or {}
            resp_models = tier_body.get("model") or []

            sku_to_model_id: Dict[str, str] = {}
            for rm in resp_models:
                if not isinstance(rm, dict) or rm.get("model_id") is None:
                    continue
                rm_sku = str(rm.get("model_sku") or "").strip()
                if rm_sku:
                    sku_to_model_id[rm_sku] = str(rm["model_id"])

            for idx, variant in enumerate(variants):
                sku = (variant.seller_sku or variant.target_sku or "").strip()
                matched_id = sku_to_model_id.get(sku)
                if not matched_id and idx < len(resp_models):
                    rm = resp_models[idx]
                    if isinstance(rm, dict) and rm.get("model_id") is not None:
                        matched_id = str(rm["model_id"])
                if matched_id:
                    variant_ids[str(variant.id)] = matched_id
                    if sku:
                        variant_ids_by_sku[sku] = matched_id

        return {
            "platform_item_id": str(item_id),
            "variant_ids": variant_ids,
            "variant_ids_by_sku": variant_ids_by_sku,
            "raw_response": {
                "add_item": add_resp,
                "init_tier_variation": tier_resp,
            },
        }
