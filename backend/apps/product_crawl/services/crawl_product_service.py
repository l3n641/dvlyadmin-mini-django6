# -*- coding: utf-8 -*-

"""
@Remark: 采集商品箱核心业务服务类（采集入库、一键认领至 Goods、SKU 编码批量生成）
"""
from __future__ import annotations

import json

from django.db import transaction

from apps.base_service import BaseService, ServiceError
from apps.common_utils import round_money
from apps.goods.models import (
    Goods,
    GoodsBrand,
    GoodsClass,
    GoodsOrigin,
    GoodsShape,
    GoodsUnit,
    Supplier,
)
from apps.goods.views.serializers import (
    generate_bar_code,
    normalize_goods_images,
    normalize_goods_suppliers,
)
from apps.product_crawl.models import CrawlProduct


class CrawlProductService(BaseService):
    """采集商品业务服务"""

    @transaction.atomic
    def soft_delete_products(self, queryset) -> None:
        """逻辑删除采集商品及其下属 SKU"""
        for obj in queryset:
            obj.skus.update(is_delete=True)
        queryset.update(is_delete=True, **self.update_audit_fields())

    def generate_skus(
        self,
        *,
        raw_prefix: str,
        count,
        raw_exclude=None,
    ) -> dict:
        """校验参数并一键生成不重复 SKU 编码：{前缀}-{5位随机数}"""
        from apps.product_crawl.views.serializers import (
            generate_unique_sku_codes,
            normalize_sku_prefix,
        )

        cleaned_prefix = str(raw_prefix or "").strip().rstrip("-").strip()
        if not cleaned_prefix:
            raise ServiceError("请输入 SKU 编码前缀", code=400)
        if len(cleaned_prefix) > 200:
            raise ServiceError("SKU 编码前缀长度不能超过 200 个字符", code=400)

        try:
            count_int = int(count)
        except (TypeError, ValueError):
            raise ServiceError("生成数量必须为正整数", code=400)

        if count_int < 1 or count_int > 5000:
            raise ServiceError("单次生成数量须在 1~5000 之间", code=400)

        exclude_codes: set[str] = set()
        if isinstance(raw_exclude, list):
            for c in raw_exclude:
                c_str = str(c or "").strip()
                if c_str:
                    exclude_codes.add(c_str)

        prefix = normalize_sku_prefix(cleaned_prefix)
        sku_codes = generate_unique_sku_codes(prefix, count_int, used_codes=exclude_codes)
        return {
            "prefix": prefix,
            "sku_codes": sku_codes,
        }

    @transaction.atomic
    def ingest_extension_payload(self, payload: dict) -> CrawlProduct:
        """
        将浏览器插件采集上报的 ProductPayload 解析并入库为 CrawlProduct + CrawlProductSku。
        原样保留源站的动态多维变体属性（attributes: [{key, value, picture?}]）。
        """
        from apps.product_crawl.views.serializers import (
            CrawlProductSerializer,
            build_sku_code,
            extract_source_product_id,
            generate_spu_code,
            get_existing_sku_codes,
            normalize_sku_images,
            normalize_spec_attrs,
            normalize_spec_definitions,
        )

        creator = self.user
        raw_supplier = payload.get("supplier") if isinstance(payload.get("supplier"), dict) else {}
        raw_product = payload.get("product") if isinstance(payload.get("product"), dict) else {}

        spider_name = str(payload.get("spider_name") or "yiwugo_cn").strip()
        spider_url = str(
            payload.get("spider_url") or payload.get("url") or payload.get("urls") or ""
        ).strip()
        default_platform = 1 if spider_name == "1688" else 8
        supplier_platform = int(payload.get("supplier_platform") or default_platform)
        source_pid = extract_source_product_id(
            spider_url,
            str(
                raw_product.get("spuId")
                or payload.get("spu_id")
                or payload.get("source_product_id")
                or ""
            ),
        )
        spu = str(payload.get("spu") or "").strip() or generate_spu_code(spider_name, source_pid, spider_url)
        title = (
            str(raw_product.get("title") or payload.get("title") or "").strip()
            or f"采集商品-{spu}"
        )

        default_supplier_label = "1688供应商" if spider_name == "1688" else "义乌购供应商"
        supplier_name = (
            str(raw_supplier.get("name") or payload.get("supplier_name") or "").strip()
            or default_supplier_label
        )
        supplier_site = str(raw_supplier.get("site") or payload.get("supplier_site") or "").strip()
        shop_address = str(
            raw_supplier.get("address") or payload.get("shop_address") or ""
        ).strip()
        shop_contact = str(
            raw_supplier.get("telephone") or payload.get("shop_contact") or ""
        ).strip()

        category_id = payload.get("category_id")
        goods_class = str(payload.get("goods_class") or "").strip()
        if not goods_class and category_id:
            cls_obj = GoodsClass.objects.filter(id=str(category_id), is_delete=False).first()
            if not cls_obj:
                cls_obj = GoodsClass.objects.filter(goods_class=str(category_id), is_delete=False).first()
            if cls_obj:
                goods_class = cls_obj.goods_class

        try:
            base_cost = float(raw_product.get("price") or payload.get("cost") or 0)
        except (TypeError, ValueError):
            base_cost = 0.0
        try:
            cost_premium = float(payload.get("cost_premium") or 0)
        except (TypeError, ValueError):
            cost_premium = 0.0
        try:
            weight = float(payload.get("weight") or 0)
        except (TypeError, ValueError):
            weight = 0.0
        if weight <= 0:
            weight = 100.0

        default_price = (
            round_money(base_cost + cost_premium)
            if cost_premium > 0
            else round_money(max(base_cost * 1.3, base_cost))
        )

        raw_extra_images = (
            raw_product.get("spuGallery")
            or payload.get("extra_images")
            or payload.get("extra_image")
            or []
        )
        if isinstance(raw_extra_images, str):
            try:
                raw_extra_images = json.loads(raw_extra_images)
            except Exception:
                raw_extra_images = [raw_extra_images] if raw_extra_images else []
        raw_main_image = str(raw_product.get("picture") or payload.get("main_image") or "").strip()
        extra_images, main_image = normalize_goods_images(
            raw_extra_images if isinstance(raw_extra_images, list) else [],
            raw_main_image,
        )

        raw_detail_images = payload.get("detail_images") or payload.get("detail_images_data") or []
        if isinstance(raw_detail_images, str):
            try:
                raw_detail_images = json.loads(raw_detail_images)
            except Exception:
                raw_detail_images = []
        detail_images = [str(u).strip() for u in (raw_detail_images or []) if u and str(u).strip()]

        raw_size_chart = payload.get("size_chart_content") or []
        if isinstance(raw_size_chart, str) and raw_size_chart.strip():
            try:
                raw_size_chart = json.loads(raw_size_chart)
            except Exception:
                raw_size_chart = []
        size_chart_content = raw_size_chart if isinstance(raw_size_chart, list) else []

        raw_custom_attrs = payload.get("custom_attributes") or []
        if isinstance(raw_custom_attrs, str) and raw_custom_attrs.strip():
            try:
                raw_custom_attrs = json.loads(raw_custom_attrs)
            except Exception:
                raw_custom_attrs = []
        custom_attributes = list(raw_custom_attrs) if isinstance(raw_custom_attrs, list) else []

        shop_tags = raw_supplier.get("shopTags")
        if isinstance(shop_tags, list) and shop_tags:
            tags_str = ", ".join(str(t).strip() for t in shop_tags if str(t).strip())
            if tags_str:
                custom_attributes.append({"name": "店铺标签", "value": tags_str})
        main_product = str(raw_supplier.get("mainProduct") or "").strip()
        if main_product:
            custom_attributes.append({"name": "主营产品", "value": main_product})

        raw_price_ranges = payload.get("price_ranges") or []
        if isinstance(raw_price_ranges, str) and raw_price_ranges.strip():
            try:
                raw_price_ranges = json.loads(raw_price_ranges)
            except Exception:
                raw_price_ranges = []
        price_ranges = raw_price_ranges if isinstance(raw_price_ranges, list) else []

        try:
            min_order_qty = max(int(payload.get("min_order_qty") or 1), 1)
        except (TypeError, ValueError):
            min_order_qty = 1

        raw_sku_list = raw_product.get("skuList")
        raw_goods_list = (
            raw_sku_list
            if isinstance(raw_sku_list, list)
            else (payload.get("goods_list") or payload.get("skus") or [])
        )
        if isinstance(raw_goods_list, str) and raw_goods_list.strip():
            try:
                raw_goods_list = json.loads(raw_goods_list)
            except Exception:
                raw_goods_list = []
        if not isinstance(raw_goods_list, list):
            raw_goods_list = []

        dim_order: list[str] = []
        dim_values: dict[str, list[str]] = {}
        parsed_skus: list[dict] = []
        used_sku_codes: set[str] = get_existing_sku_codes(spu)

        def register_dim_value(k_name: str, v_val: str):
            if not k_name or not v_val:
                return
            if k_name not in dim_values:
                dim_order.append(k_name)
                dim_values[k_name] = []
            if v_val not in dim_values[k_name]:
                dim_values[k_name].append(v_val)

        for idx, item in enumerate(raw_goods_list, start=1):
            if not isinstance(item, dict):
                continue

            spec_attrs: dict[str, str] = {}
            attr_pics: list[str] = []

            attrs = item.get("attributes")
            if isinstance(attrs, list):
                for attr in attrs:
                    if not isinstance(attr, dict):
                        continue
                    k_str = str(attr.get("key") or attr.get("name") or "").strip()
                    v_str = str(attr.get("value") or "").strip()
                    p_str = str(attr.get("picture") or "").strip()
                    if p_str and p_str not in attr_pics:
                        attr_pics.append(p_str)
                    if not v_str:
                        continue
                    attr_key = k_str or "规格"
                    spec_attrs[attr_key] = v_str
                    register_dim_value(attr_key, v_str)
            elif isinstance(item.get("spec_attrs"), dict):
                spec_attrs = normalize_spec_attrs(item.get("spec_attrs"))
                for k_str, v_str in spec_attrs.items():
                    register_dim_value(k_str, v_str)
            else:
                c_val = str(item.get("color") or "").strip()
                s_val = str(item.get("size") or "").strip()
                if c_val and c_val.lower() not in ("one size", "one piece"):
                    spec_attrs["颜色"] = c_val
                    register_dim_value("颜色", c_val)
                if s_val and s_val.lower() not in ("one size", "one piece"):
                    spec_attrs["规格"] = s_val
                    register_dim_value("规格", s_val)

            candidate_sku_imgs: list[str] = []
            for raw_u in [item.get("picture"), *attr_pics, item.get("img"), item.get("sku_image")]:
                u_str = str(raw_u or "").strip()
                if u_str and u_str not in candidate_sku_imgs:
                    candidate_sku_imgs.append(u_str)
                    if u_str not in extra_images:
                        extra_images.append(u_str)
            if isinstance(item.get("sku_images"), list):
                for raw_u in item["sku_images"]:
                    u_str = str(raw_u or "").strip()
                    if u_str and u_str not in candidate_sku_imgs:
                        candidate_sku_imgs.append(u_str)

            sku_images_list, sku_primary_img = normalize_sku_images(candidate_sku_imgs)
            if not sku_primary_img:
                sku_primary_img = main_image

            try:
                raw_sku_price = (
                    item.get("price")
                    if item.get("price") not in (None, "")
                    else item.get("goods_cost")
                )
                sku_cost = float(raw_sku_price if raw_sku_price not in (None, "") else base_cost)
            except (TypeError, ValueError):
                sku_cost = base_cost
            if sku_cost <= 0 and base_cost > 0:
                sku_cost = base_cost

            sku_price = (
                round_money(sku_cost + cost_premium)
                if cost_premium > 0
                else round_money(max(sku_cost * 1.3, default_price))
            )
            raw_sku_code = str(item.get("sku_code") or "").strip()
            if raw_sku_code and raw_sku_code not in used_sku_codes:
                sku_code = raw_sku_code
                used_sku_codes.add(sku_code)
            else:
                sku_code = build_sku_code(spu, spec_attrs, idx, used_codes=used_sku_codes, check_db=False)

            raw_stock = item.get("stock_qty") if item.get("stock_qty") is not None else item.get("stock")
            try:
                stock_val = int(raw_stock) if raw_stock is not None else 999
            except (TypeError, ValueError):
                stock_val = 999

            parsed_skus.append({
                "sku_code": sku_code,
                "spec_attrs": spec_attrs,
                "sku_image": sku_primary_img,
                "sku_images": sku_images_list,
                "goods_cost": sku_cost,
                "goods_price": sku_price,
                "stock_qty": stock_val,
                "safety_stock": int(item.get("safety_stock") or 10),
                "goods_weight": float(item.get("goods_weight") or weight or 100),
                "goods_w": float(item.get("goods_w") or 100),
                "goods_d": float(item.get("goods_d") or 100),
                "goods_h": float(item.get("goods_h") or 100),
            })

        if not main_image and extra_images:
            main_image = extra_images[0]

        if not parsed_skus:
            parsed_skus.append({
                "sku_code": build_sku_code(spu, used_codes=used_sku_codes, check_db=False),
                "spec_attrs": {},
                "sku_image": main_image,
                "sku_images": [main_image] if main_image else [],
                "goods_cost": base_cost,
                "goods_price": default_price,
                "stock_qty": 999,
                "safety_stock": 10,
                "goods_weight": weight,
                "goods_w": 100,
                "goods_d": 100,
                "goods_h": 100,
            })

        if base_cost <= 0 and parsed_skus:
            non_zero_costs = [s["goods_cost"] for s in parsed_skus if s["goods_cost"] > 0]
            base_cost = non_zero_costs[0] if non_zero_costs else parsed_skus[0]["goods_cost"]
            default_price = (
                round_money(base_cost + cost_premium)
                if cost_premium > 0
                else round_money(max(base_cost * 1.3, base_cost))
            )

        spec_definitions = [{"name": k, "values": dim_values[k]} for k in dim_order]
        if isinstance(payload.get("spec_definitions"), list):
            spec_definitions = normalize_spec_definitions(spec_definitions + payload["spec_definitions"])

        existing_product = None
        if spider_url:
            existing_product = CrawlProduct.objects.filter(spider_url=spider_url, is_delete=False).first()
        if not existing_product and source_pid:
            existing_product = CrawlProduct.objects.filter(
                spider_name=spider_name, source_product_id=source_pid, is_delete=False
            ).first()

        safe_payload = {k: v for k, v in payload.items() if k not in ("password",)}

        description_val = str(
            raw_product.get("description")
            or payload.get("description")
            or payload.get("detail_html")
            or ""
        )

        product_defaults = {
            "spider_name": spider_name,
            "supplier_platform": supplier_platform,
            "spider_url": spider_url,
            "source_product_id": source_pid,
            "collection_type": str(payload.get("collection_type") or "1"),
            "spu": existing_product.spu if existing_product else spu,
            "title": title,
            "supplier_name": supplier_name,
            "supplier_site": supplier_site,
            "shop_address": shop_address or (existing_product.shop_address if existing_product else ""),
            "shop_contact": shop_contact or (existing_product.shop_contact if existing_product else ""),
            "goods_class": goods_class or (existing_product.goods_class if existing_product else ""),
            "goods_brand": str(payload.get("goods_brand") or (existing_product.goods_brand if existing_product else "通用品牌")),
            "goods_unit": str(payload.get("goods_unit") or (existing_product.goods_unit if existing_product else "件")),
            "goods_origin": str(payload.get("goods_origin") or (existing_product.goods_origin if existing_product else "中国义乌")),
            "goods_shape": str(payload.get("goods_shape") or (existing_product.goods_shape if existing_product else "")),
            "goods_suppliers": [supplier_name] if supplier_name else [],
            "min_order_qty": min_order_qty,
            "price_ranges": price_ranges,
            "cost": base_cost,
            "cost_premium": cost_premium,
            "default_price": default_price,
            "custom_attributes": custom_attributes,
            "size_chart_content": size_chart_content,
            "main_image": main_image,
            "extra_images": extra_images,
            "spec_definitions": spec_definitions,
            "short_desc": str(payload.get("short_desc") or ""),
            "description": description_val,
            "detail_images": detail_images,
            "weight": weight,
            "save_image": bool(int(payload.get("save_image") or 0)),
            "raw_payload": safe_payload,
        }

        if existing_product:
            for k, v in product_defaults.items():
                setattr(existing_product, k, v)
            if creator and not existing_product.creator_id:
                existing_product.creator = creator
            existing_product.save()
            product = existing_product
        else:
            if creator:
                product_defaults["creator"] = creator
            product = CrawlProduct.objects.create(**product_defaults)

        serializer = CrawlProductSerializer(instance=product)
        serializer._sync_skus(product, parsed_skus)
        return product

    @transaction.atomic
    def claim_to_goods(self, raw_ids) -> dict:
        """
        将采集箱中的商品（SPU + 多SKU变体）一键认领同步至商品管理 Goods 表：
        - 完整透传 SKU 的 spec_attrs 到 Goods.spec_attrs（供多平台刊登）
        - 同时智能映射出 WMS 所需的 goods_color / goods_specs（不写入字典表）
        """
        from apps.product_crawl.views.serializers import (
            CrawlProductSerializer,
            build_sku_code,
            derive_goods_color_and_specs,
            normalize_spec_attrs,
        )

        if isinstance(raw_ids, (str, int)):
            product_ids = [str(raw_ids).strip()] if str(raw_ids).strip() else []
        elif isinstance(raw_ids, list):
            product_ids = [str(i).strip() for i in raw_ids if str(i).strip()]
        else:
            product_ids = []

        if not product_ids:
            raise ServiceError("请选择要认领入库的采集商品", code=400)

        products = CrawlProduct.objects.filter(id__in=product_ids, is_delete=False).prefetch_related("skus")
        if not products.exists():
            raise ServiceError("未找到待认领的采集商品", code=400)

        user = self.user
        total_products = 0
        created_goods_count = 0
        updated_goods_count = 0

        for product in products:
            total_products += 1
            supplier_name = (product.supplier_name or "").strip() or "义乌购默认供应商"
            goods_suppliers, goods_supplier_str = normalize_goods_suppliers(product.goods_suppliers, supplier_name)
            if not goods_suppliers:
                goods_suppliers = [supplier_name]
                goods_supplier_str = supplier_name

            goods_unit = (product.goods_unit or "").strip() or "件"
            goods_class = (product.goods_class or "").strip() or "日用百货"
            goods_brand = (product.goods_brand or "").strip() or "通用品牌"
            goods_origin = (product.goods_origin or "").strip() or "中国义乌"
            goods_shape = (product.goods_shape or "").strip()

            for s_name in goods_suppliers:
                supplier_obj = Supplier.objects.filter(supplier_name=s_name, is_delete=False).first()
                if not supplier_obj:
                    Supplier.objects.create(
                        supplier_name=s_name,
                        supplier_city="义乌市",
                        supplier_address=product.shop_address or product.supplier_site or "义乌国际商贸城",
                        supplier_contact=product.shop_contact or "待完善",
                        supplier_manager="采集认领",
                        supplier_level=1,
                        creator=user,
                    )
                elif product.shop_address or product.shop_contact:
                    updated_fields = []
                    if product.shop_address and supplier_obj.supplier_address in ("", "待完善"):
                        supplier_obj.supplier_address = product.shop_address
                        updated_fields.append("supplier_address")
                    if product.shop_contact and supplier_obj.supplier_contact in ("", "待完善"):
                        supplier_obj.supplier_contact = product.shop_contact
                        updated_fields.append("supplier_contact")
                    if updated_fields:
                        supplier_obj.save(update_fields=updated_fields)

            if not GoodsUnit.objects.filter(goods_unit=goods_unit, is_delete=False).exists():
                GoodsUnit.objects.create(goods_unit=goods_unit, creator=user)
            if not GoodsClass.objects.filter(goods_class=goods_class, is_delete=False).exists():
                GoodsClass.objects.create(goods_class=goods_class, creator=user)
            if not GoodsBrand.objects.filter(goods_brand=goods_brand, is_delete=False).exists():
                GoodsBrand.objects.create(goods_brand=goods_brand, creator=user)
            if not GoodsOrigin.objects.filter(goods_origin=goods_origin, is_delete=False).exists():
                GoodsOrigin.objects.create(goods_origin=goods_origin, creator=user)
            if goods_shape and not GoodsShape.objects.filter(goods_shape=goods_shape, is_delete=False).exists():
                GoodsShape.objects.create(goods_shape=goods_shape, creator=user)

            skus = list(product.skus.filter(is_delete=False).order_by("sort", "create_datetime"))
            if not skus:
                serializer = CrawlProductSerializer(instance=product)
                serializer._sync_skus(product, None)
                skus = list(product.skus.filter(is_delete=False))

            claimed_sku_count = 0
            claim_used_codes: set[str] = {
                (s.sku_code or "").strip() for s in skus if (s.sku_code or "").strip()
            }

            for idx, sku in enumerate(skus, start=1):
                spec_attrs = normalize_spec_attrs(sku.spec_attrs)
                color_val, specs_val = derive_goods_color_and_specs(spec_attrs, product.spec_definitions)
                sku_code = (sku.sku_code or "").strip() or build_sku_code(
                    product.spu, spec_attrs, idx, product.spec_definitions, used_codes=claim_used_codes
                )

                candidate_images: list[str] = []
                if isinstance(sku.sku_images, list):
                    candidate_images.extend(sku.sku_images)
                if sku.sku_image and sku.sku_image not in candidate_images:
                    candidate_images.insert(0, sku.sku_image)
                if isinstance(product.extra_images, list):
                    candidate_images.extend(product.extra_images)
                primary_img = candidate_images[0] if candidate_images else (sku.sku_image or product.main_image)
                goods_images, goods_image = normalize_goods_images(candidate_images, primary_img)

                weight_val = float(sku.goods_weight or product.weight or 100)
                if weight_val <= 0:
                    weight_val = 100.0
                w_val = float(sku.goods_w or product.default_w or 100)
                if w_val <= 0:
                    w_val = 100.0
                d_val = float(sku.goods_d or product.default_d or 100)
                if d_val <= 0:
                    d_val = 100.0
                h_val = float(sku.goods_h or product.default_h or 100)
                if h_val <= 0:
                    h_val = 100.0

                cost_val = float(sku.goods_cost or product.cost or 1.0)
                if cost_val <= 0:
                    cost_val = 1.0
                price_val = float(sku.goods_price or product.default_price or max(cost_val * 1.3, 1.0))
                if price_val <= 0:
                    price_val = round_money(cost_val * 1.3)

                unit_volume = round((w_val * d_val * h_val) / 1000000000, 4)
                goods_desc = product.title[:250]

                goods_obj = None
                if sku.linked_goods_id:
                    goods_obj = Goods.objects.filter(id=sku.linked_goods_id, is_delete=False).first()
                if not goods_obj:
                    goods_obj = Goods.objects.filter(goods_code=sku_code, is_delete=False).first()

                goods_payload = {
                    "goods_code": sku_code,
                    "spu": product.spu,
                    "goods_desc": goods_desc,
                    "goods_supplier": goods_supplier_str,
                    "goods_suppliers": goods_suppliers,
                    "goods_weight": weight_val,
                    "goods_w": w_val,
                    "goods_d": d_val,
                    "goods_h": h_val,
                    "unit_volume": unit_volume,
                    "goods_unit": goods_unit,
                    "goods_class": goods_class,
                    "goods_brand": goods_brand,
                    "goods_color": color_val,
                    "goods_shape": goods_shape,
                    "goods_specs": specs_val,
                    "spec_attrs": spec_attrs,
                    "goods_origin": goods_origin,
                    "safety_stock": max(int(sku.safety_stock or 0), 0),
                    "goods_cost": cost_val,
                    "goods_price": price_val,
                    "goods_barcode": sku.goods_barcode or "",
                    "goods_image": goods_image,
                    "goods_images": goods_images,
                    "bar_code": generate_bar_code(sku_code),
                }

                if goods_obj:
                    for k, v in goods_payload.items():
                        setattr(goods_obj, k, v)
                    goods_obj.save()
                    updated_goods_count += 1
                else:
                    if user:
                        goods_payload["creator"] = user
                    goods_obj = Goods.objects.create(**goods_payload)
                    created_goods_count += 1

                sku.sku_code = sku_code
                sku.linked_goods_id = str(goods_obj.id)
                sku.save(update_fields=["sku_code", "linked_goods_id", "update_datetime"])
                claimed_sku_count += 1

            product.crawl_status = 2
            product.claimed_count = claimed_sku_count
            product.save(update_fields=["crawl_status", "claimed_count", "update_datetime"])

        return {
            "total_products": total_products,
            "created_goods_count": created_goods_count,
            "updated_goods_count": updated_goods_count,
        }
