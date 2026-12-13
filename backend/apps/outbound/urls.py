# -*- coding: utf-8 -*-

"""
@Remark: 发货管理路由配置
"""
from django.urls import path
from rest_framework import routers

from apps.outbound.views.dn import (
    CustomerViewSet,
    DispatchListViewSet,
    DnDetailViewSet,
    DnListViewSet,
    DriverViewSet,
    PickingListViewSet,
    WavePickViewSet,
)
from apps.outbound.views.options import OutboundGoodsSearchAPIView, OutboundOptionsAPIView
from apps.outbound.views.profit import OutboundProfitSummaryAPIView

outbound_router = routers.SimpleRouter()
outbound_router.register(r"dnlist", DnListViewSet)
outbound_router.register(r"dndetail", DnDetailViewSet)
outbound_router.register(r"pickinglist", PickingListViewSet)
outbound_router.register(r"wavepick", WavePickViewSet)
outbound_router.register(r"customer", CustomerViewSet)
outbound_router.register(r"driver", DriverViewSet)
outbound_router.register(r"dispatchlist", DispatchListViewSet)

urlpatterns = [
    path("outbound_options/", OutboundOptionsAPIView.as_view(), name="outbound_options"),
    path("goods_search/", OutboundGoodsSearchAPIView.as_view(), name="outbound_goods_search"),
    path("profit/summary/", OutboundProfitSummaryAPIView.as_view(), name="outbound_profit_summary"),
]

urlpatterns += outbound_router.urls
