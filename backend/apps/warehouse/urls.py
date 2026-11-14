# -*- coding: utf-8 -*-

"""
@Remark: 仓库管理路由配置
"""
from django.urls import path, re_path
from rest_framework import routers

from apps.warehouse.views.warehouse import WarehouseViewSet
from apps.warehouse.views.bin_size import BinSizeViewSet
from apps.warehouse.views.bin_property import BinPropertyViewSet
from apps.warehouse.views.bin_set import BinSetViewSet
from apps.warehouse.views.options import WarehouseOptionsAPIView

warehouse_router = routers.SimpleRouter()
warehouse_router.register(r"warehouse", WarehouseViewSet)
warehouse_router.register(r"binsize", BinSizeViewSet)
warehouse_router.register(r"binproperty", BinPropertyViewSet)
warehouse_router.register(r"binset", BinSetViewSet)

urlpatterns = [
    path("options/", WarehouseOptionsAPIView.as_view(), name="warehouse_options"),
    re_path(r"^warehouse/publish/$", WarehouseViewSet.as_view({"post": "publish"}), name="warehouse_publish"),
]

urlpatterns += warehouse_router.urls
