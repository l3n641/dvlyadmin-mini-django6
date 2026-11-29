# -*- coding: utf-8 -*-

"""
@Remark: Mercado Libre 巴西站（MLB）平台适配器实现
"""
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

import requests

from apps.pim_listing.models import ChannelListing, PlatformChoices
from apps.pim_listing.services.adapters.base import (
    BasePlatformAdapter,
    ListingValidationError,
    NormalizedSchemaBuilder,
    PlatformAPIError,
)


class MeliAdapter(BasePlatformAdapter):
    """
    Mercado Libre Brazil (MLB) 适配器：
    - 巴西站类目预测: GET /sites/MLB/domain_discovery/search
    - 类目属性拉取与清洗: GET /categories/{category_id}/attributes（过滤 read_only / hidden）
    - 建品前置校验: 拦截多变体不同价格
    - 建品与纯文本描述提交: POST /items + POST /items/{id}/description
    """

    platform = PlatformChoices.MERCADO
    BASE_URL = "https://api.mercadolibre.com"
    SITE_ID = "MLB"
    CURRENCY_ID = "BRL"
    TITLE_MAX_LENGTH = 60
    DEFAULT_LISTING_TYPE_ID = "gold_special"
    DEFAULT_BUYING_MODE = "buy_it_now"
    DEFAULT_CONDITION = "new"
    EMPTY_GTIN_REASON_ATTR_ID = "EMPTY_GTIN_REASON"
    EMPTY_GTIN_NO_CODE_VALUE_ID = "17055160"

    def _get_base_url(self) -> str:
        return str(self.credentials.get("base_url") or self.BASE_URL).rstrip("/")

    def _build_headers(self, *, require_auth: bool = False) -> Dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        access_token = self.credentials.get("access_token")
        if self.shop is not None:
            from apps.pim_listing.services.meli_oauth import (
                MeliOAuthError,
                MeliOAuthService,
            )

            try:
                fresh_token = MeliOAuthService.ensure_access_token_fresh(self.shop, session=self.session)
                if fresh_token:
                    access_token = fresh_token
                    self.credentials = dict(self.shop.credentials or {})
            except MeliOAuthError as exc:
                if require_auth:
                    raise PlatformAPIError(f"Mercado Libre 令牌自动刷新失败: {exc}") from exc

        if require_auth and not access_token:
            raise PlatformAPIError("Mercado Libre 店铺缺少 access_token 授权凭证")
        if access_token:
            headers["Authorization"] = f"Bearer {access_token}"
        return headers

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        require_auth: bool = False,
    ) -> Any:
        url = f"{self._get_base_url()}/{path.lstrip('/')}"
        headers = self._build_headers(require_auth=require_auth)
        try:
            response = self.session.request(
                method=method.upper(),
                url=url,
                headers=headers,
                params=params,
                json=json_body,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise PlatformAPIError(f"Mercado Libre 接口请求异常 ({path}): {exc}") from exc

        try:
            data = response.json()
        except ValueError:
            data = response.text

        if not response.ok:
            err_msg = self._extract_error_message(data, response.status_code)
            raise PlatformAPIError(
                f"Mercado Libre API 调用失败 ({method.upper()} {path}): {err_msg}",
                status_code=response.status_code,
                response_body=data,
            )
        return data

    @staticmethod
    def _extract_error_message(data: Any, status_code: int) -> str:
        if isinstance(data, dict):
            parts = []
            if data.get("message"):
                parts.append(str(data["message"]))
            causes = data.get("cause") or []
            if isinstance(causes, list):
                cause_msgs = [
                    str(c.get("message") or c.get("code") or c)
                    for c in causes
                    if isinstance(c, dict)
                ]
                if cause_msgs:
                    parts.append("; ".join(cause_msgs))
            if parts:
                return " | ".join(parts)
            if data.get("error"):
                return str(data["error"])
        return f"HTTP {status_code}: {data}"

    @staticmethod
    def _parse_tags(raw_tags: Any) -> Dict[str, bool]:
        if isinstance(raw_tags, dict):
            return {str(k): bool(v) for k, v in raw_tags.items()}
        if isinstance(raw_tags, (list, tuple, set)):
            return {str(k): True for k in raw_tags}
        return {}

    @classmethod
    def _map_field_type(cls, attr: Dict[str, Any], tags: Dict[str, bool]) -> str:
        value_type = str(attr.get("value_type") or "").lower()
        values = attr.get("values") or []
        is_multivalued = bool(tags.get("multivalued"))

        if value_type == "boolean":
            return "boolean"
        if value_type == "number_unit":
            return "number_unit"
        if value_type == "list":
            return "multi_select" if is_multivalued else "select"
        if values and is_multivalued:
            return "multi_select"
        if values and value_type not in ("string", "number"):
            return "select"
        return "text"

    def predict_category(self, title: str) -> List[Dict[str, Any]]:
        query = (title or "").strip()
        if not query:
            return []

        raw_results = self._request(
            "GET",
            f"/sites/{self.SITE_ID}/domain_discovery/search",
            params={"q": query, "limit": 8},
            require_auth=False,
        )
        if not isinstance(raw_results, list):
            return []

        predictions: List[Dict[str, Any]] = []
        for item in raw_results:
            if not isinstance(item, dict) or not item.get("category_id"):
                continue
            predictions.append(
                {
                    "category_id": str(item.get("category_id", "")),
                    "category_name": str(item.get("category_name", "")),
                    "domain_id": str(item.get("domain_id", "")),
                    "domain_name": str(item.get("domain_name", "")),
                    "attributes": item.get("attributes") or [],
                }
            )
        return predictions

    def fetch_raw_schema(self, category_id: str) -> List[Dict[str, Any]]:
        cid = (category_id or "").strip()
        if not cid:
            raise ListingValidationError("category_id 不能为空")
        data = self._request("GET", f"/categories/{cid}/attributes", require_auth=False)
        return data if isinstance(data, list) else []

    def normalize_schema(self, category_id: str, raw_attributes: List[Dict[str, Any]]) -> Dict[str, Any]:
        required_fields: List[Dict[str, Any]] = []
        variation_fields: List[Dict[str, Any]] = []
        optional_fields: List[Dict[str, Any]] = []

        for attr in raw_attributes or []:
            if not isinstance(attr, dict) or not attr.get("id"):
                continue

            tags = self._parse_tags(attr.get("tags"))
            # 过滤 MeLi 只读与隐藏字段
            if tags.get("read_only") or tags.get("hidden"):
                continue

            is_required = bool(tags.get("required") or tags.get("catalog_required"))
            is_variation = bool(tags.get("allow_variations") or tags.get("variation_attribute"))
            field_type = self._map_field_type(attr, tags)

            options = [
                {
                    "id": str(opt.get("id", "")),
                    "name": str(opt.get("name", opt.get("id", ""))),
                }
                for opt in (attr.get("values") or [])
                if isinstance(opt, dict)
            ]
            units = [
                {
                    "id": str(u.get("id", "")),
                    "name": str(u.get("name", u.get("id", ""))),
                }
                for u in (attr.get("allowed_units") or [])
                if isinstance(u, dict)
            ]

            field_item = NormalizedSchemaBuilder.build_field(
                field_id=str(attr["id"]),
                name=str(attr.get("name") or attr["id"]),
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

    def fetch_schema_with_raw(self, category_id: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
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

        if not (listing.category_id or "").strip():
            raise ListingValidationError("美客多刊登必须指定类目 ID（category_id）")

        title = (listing.title or "").strip()
        if not title:
            raise ListingValidationError("美客多刊登标题不能为空")
        if len(title) > self.TITLE_MAX_LENGTH:
            raise ListingValidationError(
                f"美客多标题长度不能超过 {self.TITLE_MAX_LENGTH} 个字符（当前 {len(title)} 字符）"
            )

        variants = self._get_listing_variants(listing)
        if not variants:
            raise ListingValidationError("刊登链接至少需要包含 1 条变体明细记录")

        for variant in variants:
            if variant.price is None or Decimal(variant.price) <= 0:
                raise ListingValidationError(
                    f"变体 {variant.seller_sku or variant.target_sku} 售价必须大于 0"
                )

        # 核心规则：美客多传统变体不支持不同价格
        if listing.has_variations:
            distinct_prices = {Decimal(v.price) for v in variants}
            if len(distinct_prices) > 1:
                raise ListingValidationError(
                    "美客多传统变体不支持不同价格，请拆分为独立链接发布"
                )

    @staticmethod
    def _normalize_pictures(pictures: List[Any], extra_urls: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        result: List[Dict[str, Any]] = []
        seen = set()

        def _append(pic: Any) -> None:
            if isinstance(pic, str):
                url = pic.strip()
                if url and url not in seen:
                    seen.add(url)
                    result.append({"source": url})
            elif isinstance(pic, dict):
                key = pic.get("id") or pic.get("source") or pic.get("url")
                if key and key not in seen:
                    seen.add(key)
                    if pic.get("id"):
                        result.append({"id": str(pic["id"])})
                    else:
                        result.append({"source": str(pic.get("source") or pic.get("url"))})

        for item in pictures or []:
            _append(item)
        for url in extra_urls or []:
            _append(url)
        return result

    @staticmethod
    def _normalize_attributes(attrs: List[Any]) -> List[Dict[str, Any]]:
        normalized: List[Dict[str, Any]] = []
        for attr in attrs or []:
            if not isinstance(attr, dict):
                continue
            item: Dict[str, Any] = {}
            if attr.get("id") is not None:
                item["id"] = str(attr["id"])
            if attr.get("name") is not None:
                item["name"] = str(attr["name"])
            if attr.get("value_id") not in (None, ""):
                item["value_id"] = str(attr["value_id"])
            if attr.get("value_name") not in (None, ""):
                item["value_name"] = str(attr["value_name"])
            if attr.get("value_struct"):
                item["value_struct"] = attr["value_struct"]
            if attr.get("values"):
                item["values"] = attr["values"]
            if item.get("id") or item.get("name"):
                normalized.append(item)
        return normalized

    @staticmethod
    def _ensure_seller_sku_attr(attrs: List[Dict[str, Any]], seller_sku: str) -> List[Dict[str, Any]]:
        if not seller_sku:
            return attrs
        has_sku = any(str(a.get("id", "")).upper() == "SELLER_SKU" for a in attrs)
        if not has_sku:
            return [*attrs, {"id": "SELLER_SKU", "value_name": seller_sku}]
        return attrs

    def build_item_payload(self, listing: ChannelListing) -> Dict[str, Any]:
        variants = self._get_listing_variants(listing)
        extra = listing.extra_config or {}
        spu_attributes = self._normalize_attributes(listing.spu_attributes or [])

        variant_picture_urls = [
            v.picture_url.strip()
            for v in variants
            if (v.picture_url or "").strip()
        ]
        pictures = self._normalize_pictures(listing.pictures or [], extra_urls=variant_picture_urls)

        payload: Dict[str, Any] = {
            "title": (listing.title or "").strip(),
            "category_id": (listing.category_id or "").strip(),
            "currency_id": str(extra.get("currency_id") or self.CURRENCY_ID),
            "buying_mode": str(extra.get("buying_mode") or self.DEFAULT_BUYING_MODE),
            "condition": str(extra.get("condition") or self.DEFAULT_CONDITION),
            "listing_type_id": str(extra.get("listing_type_id") or self.DEFAULT_LISTING_TYPE_ID),
            "pictures": pictures,
            "attributes": spu_attributes,
        }

        # 透传常见可选平台配置
        for optional_key in (
            "sale_terms",
            "shipping",
            "channels",
            "official_store_id",
            "catalog_product_id",
            "family_name",
        ):
            if optional_key in extra and extra[optional_key] is not None:
                payload[optional_key] = extra[optional_key]

        if listing.has_variations:
            base_price = float(variants[0].price)
            payload["price"] = base_price
            payload["available_quantity"] = sum(int(v.available_quantity) for v in variants)

            variations_payload: List[Dict[str, Any]] = []
            for variant in variants:
                seller_sku = (variant.seller_sku or variant.target_sku or "").strip()
                combinations = self._normalize_attributes(variant.variant_attributes or [])
                var_entry: Dict[str, Any] = {
                    "price": float(variant.price),
                    "available_quantity": int(variant.available_quantity),
                    "attribute_combinations": combinations,
                    "attributes": self._ensure_seller_sku_attr([], seller_sku),
                }
                if seller_sku:
                    var_entry["seller_custom_field"] = seller_sku
                if (variant.picture_url or "").strip():
                    var_entry["picture_ids"] = [variant.picture_url.strip()]
                variations_payload.append(var_entry)
            payload["variations"] = variations_payload
        else:
            single_variant = variants[0]
            seller_sku = (single_variant.seller_sku or single_variant.target_sku or "").strip()
            payload["price"] = float(single_variant.price)
            payload["available_quantity"] = int(single_variant.available_quantity)
            if seller_sku:
                payload["seller_custom_field"] = seller_sku
                payload["attributes"] = self._ensure_seller_sku_attr(payload["attributes"], seller_sku)

        return payload

    def submit_description(self, item_id: str, description: str) -> Dict[str, Any]:
        plain_text = (description or "").strip()
        if not plain_text:
            return {}
        return self._request(
            "POST",
            f"/items/{item_id}/description",
            json_body={"plain_text": plain_text},
            require_auth=True,
        )

    @staticmethod
    def _extract_variation_sku(raw_variation: Dict[str, Any]) -> str:
        if raw_variation.get("seller_custom_field"):
            return str(raw_variation["seller_custom_field"]).strip()
        for attr in raw_variation.get("attributes") or []:
            if isinstance(attr, dict) and str(attr.get("id", "")).upper() == "SELLER_SKU":
                val = attr.get("value_name") or attr.get("value_id") or ""
                if val:
                    return str(val).strip()
        return ""

    def publish_item(self, listing: ChannelListing) -> Dict[str, Any]:
        variants = self._get_listing_variants(listing)
        payload = self.build_item_payload(listing)
        create_resp = self._request("POST", "/items", json_body=payload, require_auth=True)

        if not isinstance(create_resp, dict) or not create_resp.get("id"):
            raise PlatformAPIError(
                f"Mercado Libre 建品响应缺少商品 ID: {create_resp}",
                response_body=create_resp,
            )

        item_id = str(create_resp["id"])

        # MeLi 建品后追加调用 POST /items/{id}/description 提交纯文本描述
        description_resp = None
        if (listing.description or "").strip():
            description_resp = self.submit_description(item_id, listing.description)

        variant_ids: Dict[str, str] = {}
        variant_ids_by_sku: Dict[str, str] = {}
        resp_variations = create_resp.get("variations") or []

        if listing.has_variations and isinstance(resp_variations, list):
            sku_to_var_id: Dict[str, str] = {}
            for rv in resp_variations:
                if not isinstance(rv, dict) or rv.get("id") is None:
                    continue
                rv_sku = self._extract_variation_sku(rv)
                if rv_sku:
                    sku_to_var_id[rv_sku] = str(rv["id"])

            for idx, variant in enumerate(variants):
                sku = (variant.seller_sku or variant.target_sku or "").strip()
                matched_id = sku_to_var_id.get(sku)
                if not matched_id and idx < len(resp_variations):
                    rv = resp_variations[idx]
                    if isinstance(rv, dict) and rv.get("id") is not None:
                        matched_id = str(rv["id"])
                if matched_id:
                    variant_ids[str(variant.id)] = matched_id
                    if sku:
                        variant_ids_by_sku[sku] = matched_id

        return {
            "platform_item_id": item_id,
            "variant_ids": variant_ids,
            "variant_ids_by_sku": variant_ids_by_sku,
            "raw_response": {
                "item": create_resp,
                "description": description_resp,
            },
        }
