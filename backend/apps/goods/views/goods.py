# -*- coding: utf-8 -*-

"""
@Remark: 商品列表视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import Goods
from apps.goods.services import GoodsService
from apps.goods.views.serializers import GoodsSerializer, GoodsImportSerializer
from apps.goods.views.filters import GoodsFilterSet
from utils.jsonResponse import DetailResponse


class GoodsViewSet(CustomModelViewSet):
    """
    商品列表接口
    list: 查询商品列表
    create: 新增商品
    update: 修改商品
    retrieve: 商品详情
    destroy: 删除商品（支持批量删除）
    """
    queryset = Goods.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime")
    serializer_class = GoodsSerializer
    create_serializer_class = GoodsSerializer
    update_serializer_class = GoodsSerializer
    filterset_class = GoodsFilterSet
    search_fields = [
        "goods_code",
        "spu",
        "goods_desc",
        "goods_supplier",
        "goods_unit",
        "goods_class",
        "goods_brand",
        "goods_color",
        "goods_shape",
        "goods_specs",
        "goods_origin",
        "goods_barcode",
    ]
    export_field_dict = {
        "goods_code": "商品编码",
        "spu": "SPU",
        "goods_barcode": "商品条形码",
        "goods_desc": "商品描述",
        "goods_supplier": "商品供应商",
        "goods_weight": "商品单位重量",
        "goods_w": "商品单位长度",
        "goods_d": "商品单位宽度",
        "goods_h": "商品单位高度",
        "unit_volume": "最小单位体积",
        "goods_unit": "商品单位",
        "goods_class": "商品类别",
        "goods_brand": "商品品牌",
        "goods_color": "商品颜色",
        "goods_shape": "商品形状",
        "goods_specs": "商品规格",
        "goods_origin": "商品产地",
        "goods_cost": "商品成本",
        "goods_price": "商品价格",
        "creator_name": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }
    import_field_dict = {
        "商品编码": {"field": "goods_code", "example": "SKU-001"},
        "SPU": {"field": "spu", "example": "SPU-001"},
        "商品条形码": {"field": "goods_barcode", "example": "6901234567890"},
        "商品描述": {"field": "goods_desc", "example": "无线蓝牙耳机"},
        "商品供应商": {"field": "goods_supplier", "example": "华东一号供应商"},
        "商品单位重量": {"field": "goods_weight", "example": 250},
        "商品单位长度": {"field": "goods_w", "example": 150},
        "商品单位宽度": {"field": "goods_d", "example": 100},
        "商品单位高度": {"field": "goods_h", "example": 60},
        "商品单位": {"field": "goods_unit", "example": "件"},
        "商品类别": {"field": "goods_class", "example": "数码产品"},
        "商品品牌": {"field": "goods_brand", "example": "自有品牌"},
        "商品颜色": {"field": "goods_color", "example": "黑色"},
        "商品形状": {"field": "goods_shape", "example": "标准盒装"},
        "商品规格": {"field": "goods_specs", "example": "标准版"},
        "商品产地": {"field": "goods_origin", "example": "中国深圳"},
        "商品成本": {"field": "goods_cost", "example": 85.0},
        "商品价格": {"field": "goods_price", "example": 129.0},
    }
    import_serializer_class = GoodsImportSerializer

    def before_import_row(self, row_data, row_num):
        for field in ("goods_weight", "goods_w", "goods_d", "goods_h", "goods_cost", "goods_price"):
            val = row_data.get(field)
            if val not in (None, ""):
                row_data[field] = float(val)
            else:
                row_data[field] = 0.0
        return row_data

    def destroy(self, request, *args, **kwargs):
        GoodsService.from_request(request).soft_delete_goods(self.get_object_list())
        return DetailResponse(data=[], msg="删除成功")
