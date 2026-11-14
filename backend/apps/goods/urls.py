# -*- coding: utf-8 -*-

"""
@Remark: 商品管理路由配置
"""
from django.urls import path
from rest_framework import routers

from apps.goods.views.goods import GoodsViewSet
from apps.goods.views.goods_unit import GoodsUnitViewSet
from apps.goods.views.goods_class import GoodsClassViewSet
from apps.goods.views.goods_color import GoodsColorViewSet
from apps.goods.views.goods_brand import GoodsBrandViewSet
from apps.goods.views.goods_shape import GoodsShapeViewSet
from apps.goods.views.goods_specs import GoodsSpecsViewSet
from apps.goods.views.goods_origin import GoodsOriginViewSet
from apps.goods.views.supplier import SupplierViewSet
from apps.goods.views.options import GoodsOptionsAPIView
from apps.goods.views.image_gallery import GoodsImageGalleryAPIView

goods_router = routers.SimpleRouter()
goods_router.register(r"goods", GoodsViewSet)
goods_router.register(r"goodsunit", GoodsUnitViewSet)
goods_router.register(r"goodsclass", GoodsClassViewSet)
goods_router.register(r"goodscolor", GoodsColorViewSet)
goods_router.register(r"goodsbrand", GoodsBrandViewSet)
goods_router.register(r"goodsshape", GoodsShapeViewSet)
goods_router.register(r"goodsspecs", GoodsSpecsViewSet)
goods_router.register(r"goodsorigin", GoodsOriginViewSet)
goods_router.register(r"supplier", SupplierViewSet)

urlpatterns = [
    path("options/", GoodsOptionsAPIView.as_view(), name="goods_options"),
    path("image_gallery/", GoodsImageGalleryAPIView.as_view(), name="goods_image_gallery"),
]

urlpatterns += goods_router.urls
