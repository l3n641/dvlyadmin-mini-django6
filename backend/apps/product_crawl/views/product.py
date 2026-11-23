# -*- coding: utf-8 -*-

"""
@Remark: 采集商品箱后台管理视图集
"""
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from apps.custom_model_viewset import CustomModelViewSet
from apps.product_crawl.models import CrawlProduct
from apps.product_crawl.views.filters import CrawlProductFilterSet
from apps.product_crawl.views.serializers import (
    CrawlProductSerializer,
    claim_crawl_products_to_goods,
    generate_unique_sku_codes,
    normalize_sku_prefix,
)
from utils.jsonResponse import DetailResponse, ErrorResponse


class CrawlProductViewSet(CustomModelViewSet):
    """
    采集商品管理接口
    list: 查询采集商品列表
    create: 手动新增采集商品
    update: 编辑采集商品（支持店小秘式多规格矩阵与规格附图全量保存）
    retrieve: 获取采集商品详情
    destroy: 逻辑删除采集商品（支持批量删除）
    claim: 一键认领入库至商品管理（Goods）
    """
    queryset = (
        CrawlProduct.objects.filter(is_delete=False)
        .select_related("creator")
        .prefetch_related("skus")
        .order_by("-create_datetime")
    )
    serializer_class = CrawlProductSerializer
    create_serializer_class = CrawlProductSerializer
    update_serializer_class = CrawlProductSerializer
    filterset_class = CrawlProductFilterSet
    search_fields = [
        "spu",
        "title",
        "supplier_name",
        "goods_class",
        "goods_brand",
        "spider_url",
        "source_product_id",
    ]
    export_field_dict = {
        "spu": "SPU编码",
        "title": "产品标题",
        "platform_label": "采集平台",
        "spider_url": "采集源链接",
        "supplier_name": "供应商/档口",
        "shop_address": "档口地址",
        "shop_contact": "联系方式",
        "goods_class": "商品类别",
        "goods_brand": "商品品牌",
        "goods_unit": "商品单位",
        "goods_origin": "商品产地",
        "cost": "默认采购成本",
        "default_price": "默认销售价格",
        "sku_count": "变体SKU数",
        "claimed_count": "已认领SKU数",
        "creator_name": "创建人",
        "create_datetime": "采集时间",
        "update_datetime": "更新时间",
    }

    def destroy(self, request, *args, **kwargs):
        instance_qs = self.get_object_list()
        for obj in instance_qs:
            obj.skus.update(is_delete=True)
        instance_qs.update(is_delete=True)
        return DetailResponse(data=[], msg="删除成功")

    @action(methods=["post"], detail=False, url_path="claim")
    def claim(self, request, *args, **kwargs):
        """
        将选中的采集商品（单个或批量）一键认领同步到商品管理 Goods 表
        请求体: {"ids": ["id1", "id2"]} 或 {"id": "id1"}
        """
        raw_ids = request.data.get("ids") or request.data.get("id")
        if isinstance(raw_ids, (str, int)):
            product_ids = [str(raw_ids).strip()] if str(raw_ids).strip() else []
        elif isinstance(raw_ids, list):
            product_ids = [str(i).strip() for i in raw_ids if str(i).strip()]
        else:
            product_ids = []

        if not product_ids:
            return ErrorResponse(msg="请选择要认领入库的采集商品", code=400)

        result = claim_crawl_products_to_goods(product_ids, user=getattr(request, "user", None))
        msg = (
            f"成功认领 {result['total_products']} 款产品："
            f"新增商品库 SKU {result['created_goods_count']} 个，"
            f"更新商品库 SKU {result['updated_goods_count']} 个"
        )
        return DetailResponse(data=result, msg=msg)

    @action(
        methods=["post"],
        detail=False,
        url_path="generate_skus",
        permission_classes=[IsAuthenticated],
    )
    def generate_skus(self, request, *args, **kwargs):
        """
        一键生成不重复 SKU 编码：{前缀}-{5位随机数}
        请求体: {"prefix": "YWG-123456", "count": 6, "exclude_codes": [...]}
        """
        raw_prefix = str(request.data.get("prefix") or "").strip().rstrip("-").strip()
        if not raw_prefix:
            return ErrorResponse(msg="请输入 SKU 编码前缀", code=400)
        if len(raw_prefix) > 200:
            return ErrorResponse(msg="SKU 编码前缀长度不能超过 200 个字符", code=400)

        try:
            count = int(request.data.get("count", 1))
        except (TypeError, ValueError):
            return ErrorResponse(msg="生成数量必须为正整数", code=400)

        if count < 1 or count > 5000:
            return ErrorResponse(msg="单次生成数量须在 1~5000 之间", code=400)

        raw_exclude = request.data.get("exclude_codes")
        exclude_codes: set[str] = set()
        if isinstance(raw_exclude, list):
            for c in raw_exclude:
                c_str = str(c or "").strip()
                if c_str:
                    exclude_codes.add(c_str)

        prefix = normalize_sku_prefix(raw_prefix)
        sku_codes = generate_unique_sku_codes(prefix, count, used_codes=exclude_codes)
        return DetailResponse(
            data={
                "prefix": prefix,
                "sku_codes": sku_codes,
            },
            msg=f"已按前缀【{prefix}】生成 {len(sku_codes)} 个不重复 SKU 编码",
        )
