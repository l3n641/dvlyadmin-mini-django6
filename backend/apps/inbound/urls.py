# -*- coding: utf-8 -*-

"""
@Remark: 收货管理路由配置
"""
from django.urls import path
from rest_framework import routers

from apps.inbound.views.asn import AsnListViewSet, AsnDetailViewSet
from apps.inbound.views.options import InboundGoodsSearchAPIView, InboundOptionsAPIView

inbound_router = routers.SimpleRouter()
inbound_router.register(r"asnlist", AsnListViewSet)
inbound_router.register(r"asndetail", AsnDetailViewSet)

urlpatterns = [
    path("inbound_options/", InboundOptionsAPIView.as_view(), name="inbound_options"),
    path("goods_search/", InboundGoodsSearchAPIView.as_view(), name="inbound_goods_search"),
]

urlpatterns += inbound_router.urls
