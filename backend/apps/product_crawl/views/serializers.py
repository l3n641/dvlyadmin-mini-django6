# -*- coding: utf-8 -*-

"""
@Remark: 商品数据采集序列化器（动态多维变体 spec_attrs + SKU独立图集 + 一键认领至Goods商品库）
"""
import hashlib
import json
import random
import re
import secrets
import time
from django.db import transaction
from rest_framework import serializers
from utils.serializers import CustomModelSerializer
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
from apps.product_crawl.models import CrawlProduct, CrawlProductSku


PLATFORM_NAME_MAP = {
    "yiwugo_cn": "义乌购(中文站)",
    "yiwugo_en": "义乌购(英文站)",
    "1688": "1688(阿里巴巴)",
    "aliexpress": "速卖通",
    "pingduoduo": "拼多多批发",
    "vvic": "搜款网(VVIC)",
    "vova": "VOVA",
    "manual": "手动录入",
}

COLOR_ATTR_KEYWORDS = ("颜色", "色", "color", "colour")


def is_color_attr_name(name: str) -> bool:
    """判断属性名是否属于颜色维度（用于认领到Goods时映射goods_color）"""
    n = str(name or "").strip().lower()
    if not n:
        return False
    return any(kw in n for kw in COLOR_ATTR_KEYWORDS)


def normalize_spec_attrs(raw_attrs) -> dict[str, str]:
    """
    规范化 SKU 变体属性键值对，保持原始属性顺序。
    支持 dict ({'颜色': '黑色', '插头': '欧规'}) 或 list ([{'key'/'name': '颜色', 'value': '黑色'}])。
    """
    result: dict[str, str] = {}
    if isinstance(raw_attrs, dict):
        for k, v in raw_attrs.items():
            k_str = str(k or "").strip()
            v_str = str(v or "").strip()
            if k_str and v_str:
                result[k_str] = v_str
    elif isinstance(raw_attrs, list):
        for item in raw_attrs:
            if not isinstance(item, dict):
                continue
            k_str = str(item.get("name") or item.get("key") or "").strip()
            v_str = str(item.get("value") or "").strip()
            if k_str and v_str:
                result[k_str] = v_str
    return result


def normalize_spec_definitions(raw_defs) -> list[dict]:
    """
    规范化 SPU 变体属性维度定义列表：
    [{'name': '颜色', 'values': ['樱花粉', '星空蓝']}, {'name': '容量', 'values': ['350ml', '500ml']}]
    """
    if not isinstance(raw_defs, list):
        return []
    result: list[dict] = []
    seen_names: dict[str, int] = {}
    for item in raw_defs:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or item.get("key") or "").strip()
        if not name:
            continue
        raw_vals = item.get("values")
        if raw_vals is None:
            raw_vals = item.get("selected") or []
        vals: list[str] = []
        if isinstance(raw_vals, list):
            for v in raw_vals:
                v_str = str(v or "").strip()
                if v_str and v_str not in vals:
                    vals.append(v_str)
        if name in seen_names:
            existing_vals = result[seen_names[name]]["values"]
            for v in vals:
                if v not in existing_vals:
                    existing_vals.append(v)
        else:
            seen_names[name] = len(result)
            result.append({"name": name, "values": vals})
    return result


def normalize_sku_images(raw_images, primary_image: str = "") -> tuple[list[str], str]:
    """规范化 SKU 专属图片列表（最多50张）与 SKU 主图"""
    cleaned: list[str] = []
    if isinstance(raw_images, list):
        for u in raw_images:
            u_str = str(u or "").strip()
            if u_str and u_str not in cleaned and len(cleaned) < 50:
                cleaned.append(u_str)

    primary = str(primary_image or "").strip()
    if primary and primary not in cleaned and len(cleaned) < 50:
        cleaned.insert(0, primary)
    elif cleaned and (not primary or primary not in cleaned):
        primary = cleaned[0]
    elif cleaned and cleaned[0] != primary:
        cleaned = [primary] + [u for u in cleaned if u != primary]

    return cleaned, primary


def extract_source_product_id(spider_url: str, fallback: str = "") -> str:
    """从义乌购/1688等详情页URL中提取源商品ID"""
    if fallback:
        return str(fallback).strip()
    url = str(spider_url or "").strip()
    if not url:
        return ""
    match = re.search(r"/(\d{5,20})\.html", url)
    if match:
        return match.group(1)
    match_id = re.search(r"[?&](?:id|product_id|offerId)=(\d+)", url)
    if match_id:
        return match_id.group(1)
    return hashlib.md5(url.encode("utf-8")).hexdigest()[:10].upper()


def generate_spu_code(spider_name: str, source_product_id: str = "", spider_url: str = "") -> str:
    """生成规范的 SPU 编码"""
    prefix_map = {
        "yiwugo_cn": "YWG",
        "yiwugo_en": "YWGE",
        "1688": "ALI",
        "aliexpress": "AE",
        "pingduoduo": "PDD",
        "vvic": "VVIC",
        "vova": "VOVA",
    }
    prefix = prefix_map.get(spider_name, "CRAWL")
    pid = extract_source_product_id(spider_url, source_product_id)
    if pid:
        return f"{prefix}-{pid}"
    return f"{prefix}-{int(time.time() * 1000) % 100000000}"


def clean_sku_part(text: str) -> str:
    """清理SKU编码片段中的特殊空白与斜杠"""
    val = str(text or "").strip()
    if not val or val.lower() in ("one size", "one piece", "default", "默认"):
        return "STD"
    val = re.sub(r"[\s/\\,;，；:：]+", "-", val)
    return val[:32]


def ordered_spec_items(spec_attrs: dict[str, str], spec_definitions: list | None = None) -> list[tuple[str, str]]:
    """
    按 SPU 的 spec_definitions 维度顺序返回 (属性名, 属性值) 列表，
    避免 MySQL JSON Object 按键名重排导致 SKU 编码或规格拼接顺序错乱。
    """
    if not isinstance(spec_attrs, dict) or not spec_attrs:
        return []
    ordered: list[tuple[str, str]] = []
    seen: set[str] = set()
    if isinstance(spec_definitions, list):
        for dim in spec_definitions:
            if not isinstance(dim, dict):
                continue
            k = str(dim.get("name") or "").strip()
            if k and k in spec_attrs and k not in seen:
                ordered.append((k, spec_attrs[k]))
                seen.add(k)
    for k, v in spec_attrs.items():
        if k not in seen:
            ordered.append((k, v))
            seen.add(k)
    return ordered


def normalize_sku_prefix(prefix: str, fallback: str = "SPU") -> str:
    """规范化 SKU 编码前缀（去除首尾空白及末尾多余横线）"""
    cleaned = str(prefix or "").strip().rstrip("-").strip()
    return cleaned or fallback


def get_existing_sku_codes(prefix: str) -> set[str]:
    """查询数据库中已占用的同前缀 SKU 编码（同时检查采集箱 SKU 与商品库 Goods）"""
    clean_prefix = normalize_sku_prefix(prefix)
    starts = f"{clean_prefix}-"
    existing: set[str] = set(
        CrawlProductSku.objects.filter(is_delete=False, sku_code__startswith=starts)
        .values_list("sku_code", flat=True)
    )
    existing.update(
        Goods.objects.filter(is_delete=False, goods_code__startswith=starts)
        .values_list("goods_code", flat=True)
    )
    return existing


def generate_unique_sku_codes(
    prefix: str,
    count: int = 1,
    used_codes: set[str] | None = None,
    check_db: bool = True,
) -> list[str]:
    """
    批量生成不重复的 SKU 编码：{前缀}-{5位随机数}
    - 优先在 10000~99999 范围随机生成 5 位数字
    - 自动排除 used_codes、CrawlProductSku(is_delete=False) 与 Goods(is_delete=False) 中已存在的编码
    """
    if count <= 0:
        return []

    clean_prefix = normalize_sku_prefix(prefix)
    occupied: set[str] = set(used_codes) if used_codes is not None else set()
    if check_db:
        occupied.update(get_existing_sku_codes(clean_prefix))

    generated: list[str] = []
    max_random_attempts = max(count * 30, 300)
    attempts = 0

    while len(generated) < count and attempts < max_random_attempts:
        attempts += 1
        candidate = f"{clean_prefix}-{secrets.randbelow(90000) + 10000}"
        if candidate not in occupied:
            occupied.add(candidate)
            generated.append(candidate)

    # 高密度占用兜底：直接从剩余未占用 5 位数池中抽样，保证绝不死循环且不重复
    if len(generated) < count:
        need = count - len(generated)
        prefix_dash = f"{clean_prefix}-"
        occupied_nums: set[str] = {
            c[len(prefix_dash):]
            for c in occupied
            if c.startswith(prefix_dash) and len(c) == len(prefix_dash) + 5
        }
        pool = [f"{n:05d}" for n in range(10000, 100000) if f"{n:05d}" not in occupied_nums]
        if len(pool) < need:
            pool.extend(f"{n:05d}" for n in range(0, 10000) if f"{n:05d}" not in occupied_nums)
        if len(pool) < need:
            raise serializers.ValidationError(f"前缀【{clean_prefix}】下可用的 5 位随机 SKU 编码已耗尽，请更换前缀")
        for num_str in random.sample(pool, need):
            code = f"{prefix_dash}{num_str}"
            occupied.add(code)
            generated.append(code)

    if used_codes is not None:
        used_codes.update(generated)

    return generated


def build_sku_code(
    spu: str,
    spec_attrs: dict[str, str] | None = None,
    idx: int = 1,
    spec_definitions: list | None = None,
    used_codes: set[str] | None = None,
    check_db: bool = True,
) -> str:
    """生成默认 SKU 编码：{SPU}-{5位不重复随机数}"""
    return generate_unique_sku_codes(spu, 1, used_codes=used_codes, check_db=check_db)[0]


def derive_goods_color_and_specs(spec_attrs: dict[str, str], spec_definitions: list | None = None) -> tuple[str, str]:
    """
    认领入库到下游 Goods 表时，将通用 spec_attrs 按维度顺序智能映射为 WMS 的 goods_color 与 goods_specs：
    - 首个命中颜色关键词的属性值 -> goods_color（无则留空）
    - 其余属性：
      * 0 项 -> "标准装"（满足 Goods.goods_specs 必填校验）
      * 1 项 -> 直接取该属性值（如 "500ml"、"欧规"）
      * 2+ 项 -> "属性名:属性值 / 属性名:属性值"（如 "容量:400ml / 包装:礼盒装"）
    """
    color_val = ""
    remaining: list[tuple[str, str]] = []
    for k, v in ordered_spec_items(spec_attrs, spec_definitions):
        if not color_val and is_color_attr_name(k):
            color_val = v[:255]
        else:
            remaining.append((k, v))

    if not remaining:
        specs_val = "标准装"
    elif len(remaining) == 1:
        specs_val = remaining[0][1][:255]
    else:
        specs_val = " / ".join(f"{k}:{v}" for k, v in remaining)[:255]

    return color_val, specs_val


class CrawlProductSkuSerializer(CustomModelSerializer):
    """采集商品SKU变体序列化器"""
    unit_volume = serializers.SerializerMethodField(read_only=True)

    def get_unit_volume(self, obj):
        w = float(getattr(obj, "goods_w", 0) or 0)
        d = float(getattr(obj, "goods_d", 0) or 0)
        h = float(getattr(obj, "goods_h", 0) or 0)
        return round((w * d * h) / 1000000000, 6)

    class Meta:
        model = CrawlProductSku
        fields = [
            "id",
            "sku_code",
            "spec_attrs",
            "goods_barcode",
            "sku_image",
            "sku_images",
            "goods_cost",
            "goods_price",
            "stock_qty",
            "safety_stock",
            "goods_weight",
            "goods_w",
            "goods_d",
            "goods_h",
            "unit_volume",
            "linked_goods_id",
            "sort",
        ]
        read_only_fields = ["id", "unit_volume"]


class CrawlProductSerializer(CustomModelSerializer):
    """采集商品主表序列化器（包含动态多维变体定义与嵌套SKU矩阵保存）"""
    creator_name = serializers.SerializerMethodField(read_only=True)
    platform_label = serializers.SerializerMethodField(read_only=True)
    sku_count = serializers.SerializerMethodField(read_only=True)
    skus = serializers.ListField(
        child=serializers.DictField(),
        write_only=True,
        required=False,
        help_text="变体SKU矩阵列表",
    )
    sku_list = serializers.SerializerMethodField(read_only=True)

    def get_creator_name(self, obj):
        if getattr(obj, "creator", None):
            return obj.creator.name or obj.creator.username
        return "系统"

    def get_platform_label(self, obj):
        return PLATFORM_NAME_MAP.get(obj.spider_name, obj.spider_name or "义乌购")

    def get_sku_count(self, obj):
        if hasattr(obj, "_prefetched_objects_cache") and "skus" in obj._prefetched_objects_cache:
            return len([s for s in obj.skus.all() if not s.is_delete])
        return obj.skus.filter(is_delete=False).count()

    def get_sku_list(self, obj):
        if hasattr(obj, "_prefetched_objects_cache") and "skus" in obj._prefetched_objects_cache:
            qs = [s for s in obj.skus.all() if not s.is_delete]
        else:
            qs = obj.skus.filter(is_delete=False).order_by("sort", "create_datetime")
        return CrawlProductSkuSerializer(qs, many=True).data

    def validate(self, attrs):
        title = str(attrs.get("title") if "title" in attrs else getattr(self.instance, "title", "")).strip()
        if not title:
            raise serializers.ValidationError("请输入产品标题")
        attrs["title"] = title

        spider_name = str(
            attrs.get("spider_name") if "spider_name" in attrs else getattr(self.instance, "spider_name", "yiwugo_cn")
        ).strip() or "yiwugo_cn"
        attrs["spider_name"] = spider_name

        spider_url = str(
            attrs.get("spider_url") if "spider_url" in attrs else getattr(self.instance, "spider_url", "")
        ).strip()
        attrs["spider_url"] = spider_url

        source_pid = str(
            attrs.get("source_product_id")
            if "source_product_id" in attrs
            else getattr(self.instance, "source_product_id", "")
        ).strip()
        if not source_pid and spider_url:
            source_pid = extract_source_product_id(spider_url)
        attrs["source_product_id"] = source_pid

        spu = str(attrs.get("spu") if "spu" in attrs else getattr(self.instance, "spu", "")).strip()
        if not spu:
            spu = generate_spu_code(spider_name, source_pid, spider_url)
        attrs["spu"] = spu

        # 规范化轮播图与主图
        raw_extra = (
            attrs.get("extra_images")
            if "extra_images" in attrs
            else getattr(self.instance, "extra_images", [])
        )
        raw_main = (
            attrs.get("main_image")
            if "main_image" in attrs
            else getattr(self.instance, "main_image", "")
        )
        extra_images, main_image = normalize_goods_images(raw_extra, raw_main)
        attrs["extra_images"] = extra_images
        attrs["main_image"] = main_image

        # 规范化变体属性维度定义
        if "spec_definitions" in attrs:
            attrs["spec_definitions"] = normalize_spec_definitions(attrs["spec_definitions"])

        # 规范化供应商列表
        supplier_name = str(
            attrs.get("supplier_name")
            if "supplier_name" in attrs
            else getattr(self.instance, "supplier_name", "")
        ).strip()
        raw_suppliers = attrs.get("goods_suppliers")
        if raw_suppliers is None and self.instance:
            raw_suppliers = self.instance.goods_suppliers
        goods_suppliers, norm_supplier_str = normalize_goods_suppliers(raw_suppliers, supplier_name)
        if not supplier_name and norm_supplier_str:
            supplier_name = norm_supplier_str
        attrs["supplier_name"] = supplier_name
        attrs["goods_suppliers"] = goods_suppliers

        # 校验提交的 SKU 编码在当前商品内及采集箱全局唯一
        skus_data = attrs.get("skus")
        if isinstance(skus_data, list):
            seen_codes: set[str] = set()
            for item in skus_data:
                if not isinstance(item, dict):
                    continue
                code = str(item.get("sku_code") or "").strip()
                if not code:
                    continue
                if code in seen_codes:
                    raise serializers.ValidationError(f"SKU编码不能重复：{code}")
                seen_codes.add(code)
            if seen_codes:
                conflict_qs = CrawlProductSku.objects.filter(
                    is_delete=False,
                    sku_code__in=seen_codes,
                )
                if self.instance is not None:
                    conflict_qs = conflict_qs.exclude(crawl_product=self.instance)
                conflict_code = conflict_qs.values_list("sku_code", flat=True).first()
                if conflict_code:
                    raise serializers.ValidationError(f"SKU编码已存在，不能重复：{conflict_code}")

        return attrs

    def _sync_skus(self, product: CrawlProduct, skus_data: list | None):
        """同步保存采集产品的变体 SKU 矩阵"""
        if skus_data is None:
            # 如果是新建且未传 skus，自动创建一条默认单品 SKU（不强加颜色/规格）
            if not product.skus.filter(is_delete=False).exists():
                default_price = product.default_price or round(
                    max(product.cost + product.cost_premium, product.cost * 1.3, 1.0), 2
                )
                init_images = [product.main_image] if product.main_image else []
                CrawlProductSku.objects.create(
                    crawl_product=product,
                    sku_code=build_sku_code(product.spu),
                    spec_attrs={},
                    sku_image=product.main_image,
                    sku_images=init_images,
                    goods_cost=max(product.cost, 0),
                    goods_price=default_price,
                    stock_qty=999,
                    safety_stock=10,
                    goods_weight=product.weight or 100,
                    goods_w=product.default_w or 100,
                    goods_d=product.default_d or 100,
                    goods_h=product.default_h or 100,
                    sort=1,
                    creator=product.creator,
                )
            return

        existing_map = {
            str(sku.id): sku for sku in product.skus.filter(is_delete=False)
        }
        existing_by_code = {
            sku.sku_code: sku for sku in existing_map.values()
        }
        keep_ids = set()

        # 收集本次已填写的 SKU 编码并预生成空白行的唯一编码
        used_codes: set[str] = {
            str(item.get("sku_code") or "").strip()
            for item in skus_data
            if isinstance(item, dict) and str(item.get("sku_code") or "").strip()
        }
        blank_count = sum(
            1 for item in skus_data
            if isinstance(item, dict) and not str(item.get("sku_code") or "").strip()
        )
        generated_iter = iter(
            generate_unique_sku_codes(product.spu, blank_count, used_codes=used_codes)
            if blank_count > 0
            else []
        )

        for idx, item in enumerate(skus_data, start=1):
            sku_id = str(item.get("id") or "").strip()
            spec_attrs = normalize_spec_attrs(item.get("spec_attrs"))
            sku_code = str(item.get("sku_code") or "").strip()
            if not sku_code:
                sku_code = next(generated_iter)

            raw_sku_images = item.get("sku_images")
            raw_sku_image = str(item.get("sku_image") or "").strip()
            sku_images_list, sku_image = normalize_sku_images(raw_sku_images, raw_sku_image)
            if not sku_image and product.main_image:
                sku_image = product.main_image

            cost_val = float(item.get("goods_cost") if item.get("goods_cost") not in (None, "") else product.cost or 0)
            price_val = float(
                item.get("goods_price")
                if item.get("goods_price") not in (None, "")
                else product.default_price or max(cost_val + product.cost_premium, cost_val, 0)
            )
            weight_val = float(
                item.get("goods_weight")
                if item.get("goods_weight") not in (None, "")
                else product.weight or 100
            )
            w_val = float(item.get("goods_w") if item.get("goods_w") not in (None, "") else product.default_w or 100)
            d_val = float(item.get("goods_d") if item.get("goods_d") not in (None, "") else product.default_d or 100)
            h_val = float(item.get("goods_h") if item.get("goods_h") not in (None, "") else product.default_h or 100)
            stock_qty = int(item.get("stock_qty") if item.get("stock_qty") not in (None, "") else 999)
            safety_stock = int(item.get("safety_stock") if item.get("safety_stock") not in (None, "") else 10)
            barcode = str(item.get("goods_barcode") or "").strip()

            target_sku = existing_map.get(sku_id) or existing_by_code.get(sku_code)
            if target_sku and str(target_sku.id) not in keep_ids:
                target_sku.sku_code = sku_code
                target_sku.spec_attrs = spec_attrs
                target_sku.goods_barcode = barcode
                target_sku.sku_image = sku_image
                target_sku.sku_images = sku_images_list
                target_sku.goods_cost = cost_val
                target_sku.goods_price = price_val
                target_sku.stock_qty = stock_qty
                target_sku.safety_stock = safety_stock
                target_sku.goods_weight = weight_val
                target_sku.goods_w = w_val
                target_sku.goods_d = d_val
                target_sku.goods_h = h_val
                target_sku.sort = idx
                target_sku.is_delete = False
                target_sku.save()
                keep_ids.add(str(target_sku.id))
            else:
                new_sku = CrawlProductSku.objects.create(
                    crawl_product=product,
                    sku_code=sku_code,
                    spec_attrs=spec_attrs,
                    goods_barcode=barcode,
                    sku_image=sku_image,
                    sku_images=sku_images_list,
                    goods_cost=cost_val,
                    goods_price=price_val,
                    stock_qty=stock_qty,
                    safety_stock=safety_stock,
                    goods_weight=weight_val,
                    goods_w=w_val,
                    goods_d=d_val,
                    goods_h=h_val,
                    sort=idx,
                    creator=product.creator,
                )
                keep_ids.add(str(new_sku.id))

        # 软删除被移除的变体行
        for old_id, old_sku in existing_map.items():
            if old_id not in keep_ids:
                old_sku.is_delete = True
                old_sku.save(update_fields=["is_delete", "update_datetime"])

    @transaction.atomic
    def create(self, validated_data):
        skus_data = validated_data.pop("skus", None)
        product = super().create(validated_data)
        self._sync_skus(product, skus_data)
        return product

    @transaction.atomic
    def update(self, instance, validated_data):
        skus_data = validated_data.pop("skus", None)
        # 编辑保存后若原本为0(待编辑草稿)，自动推进到1(已完善)
        if instance.crawl_status == 0 and "crawl_status" not in validated_data:
            validated_data["crawl_status"] = 1
        product = super().update(instance, validated_data)
        self._sync_skus(product, skus_data)
        return product

    class Meta:
        model = CrawlProduct
        fields = "__all__"
        read_only_fields = ["id", "claimed_count"]


@transaction.atomic
def ingest_extension_payload(payload: dict, creator=None) -> CrawlProduct:
    """
    将浏览器插件采集上报的 ProductPayload 解析并入库为 CrawlProduct + CrawlProductSku。
    原样保留源站的动态多维变体属性（attributes: [{key, value, picture?}]），不强行拆成颜色/规格，
    也不凭空捏造「默认/标准装」属性。
    """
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

    # 解析分类 category_id（可为 GoodsClass.id 或直接为分类名称）
    category_id = payload.get("category_id")
    goods_class = str(payload.get("goods_class") or "").strip()
    if not goods_class and category_id:
        cls_obj = GoodsClass.objects.filter(id=str(category_id), is_delete=False).first()
        if not cls_obj:
            cls_obj = GoodsClass.objects.filter(goods_class=str(category_id), is_delete=False).first()
        if cls_obj:
            goods_class = cls_obj.goods_class

    # 解析价格与溢价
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

    default_price = round(base_cost + cost_premium, 2) if cost_premium > 0 else round(max(base_cost * 1.3, base_cost), 2)

    # 解析图片列表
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

    # 解析尺码表与扩展属性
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

    # 解析 SKU 变体列表：优先读取新版 product.skuList，其次兼容 goods_list / skus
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

        # 1. 新版插件结构: item = { attributes: [{ key, value, picture? }], price?, picture?, stock? }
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
            # 兼容旧版扁平字段 { color, size }
            c_val = str(item.get("color") or "").strip()
            s_val = str(item.get("size") or "").strip()
            if c_val and c_val.lower() not in ("one size", "one piece"):
                spec_attrs["颜色"] = c_val
                register_dim_value("颜色", c_val)
            if s_val and s_val.lower() not in ("one size", "one piece"):
                spec_attrs["规格"] = s_val
                register_dim_value("规格", s_val)

        # 组装该 SKU 的专属图片列表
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

        sku_price = round(sku_cost + cost_premium, 2) if cost_premium > 0 else round(max(sku_cost * 1.3, default_price), 2)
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
        default_price = round(base_cost + cost_premium, 2) if cost_premium > 0 else round(max(base_cost * 1.3, base_cost), 2)

    spec_definitions = [{"name": k, "values": dim_values[k]} for k in dim_order]
    if isinstance(payload.get("spec_definitions"), list):
        spec_definitions = normalize_spec_definitions(spec_definitions + payload["spec_definitions"])

    # 按 spider_url 或 source_product_id 查找是否已采集过，避免重复创建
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
def claim_crawl_products_to_goods(product_ids: list, user=None) -> dict:
    """
    将采集箱中的商品（SPU + 多SKU变体）一键认领同步至商品管理 Goods 表：
    - 完整透传 SKU 的 spec_attrs 到 Goods.spec_attrs（供多平台刊登）
    - 同时智能映射出 WMS 所需的 goods_color / goods_specs（不写入 goods_color / goods_specs 字典表）
    """
    products = CrawlProduct.objects.filter(id__in=product_ids, is_delete=False).prefetch_related("skus")
    if not products.exists():
        raise serializers.ValidationError("未找到待认领的采集商品")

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

        # 1. 自动补齐商品管理基础字典表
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

        # 2. 遍历该 SPU 下的所有 SKU 变体并生成/更新 Goods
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

            # 组装该 SKU 的商品图片列表（当前SKU专属图集 > SKU主图 > 产品轮播主图）
            candidate_images: list[str] = []
            if isinstance(sku.sku_images, list):
                candidate_images.extend(sku.sku_images)
            if sku.sku_image and sku.sku_image not in candidate_images:
                candidate_images.insert(0, sku.sku_image)
            if isinstance(product.extra_images, list):
                candidate_images.extend(product.extra_images)
            primary_img = candidate_images[0] if candidate_images else (sku.sku_image or product.main_image)
            goods_images, goods_image = normalize_goods_images(candidate_images, primary_img)

            # 确保重量、长宽高、成本、售价满足 Goods > 0 的业务约束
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
                price_val = round(cost_val * 1.3, 2)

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
