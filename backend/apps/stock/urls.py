# -*- coding: utf-8 -*-

from django.urls import include, path
from rest_framework import routers

from apps.stock.views import (
    CyclecountModeDayViewSet,
    CyclecountRecorderViewSet,
    EmptyBinViewSet,
    ManualCyclecountModeViewSet,
    ManualCyclecountRecorderViewSet,
    OccupiedBinViewSet,
    StockBinViewSet,
    StockCostAllocationViewSet,
    StockCostLayerViewSet,
    StockGoodsSearchView,
    StockListViewSet,
    StockQtyRecorderViewSet,
    StockTargetBinOptionsView,
)

router = routers.SimpleRouter()
router.register("stocklist", StockListViewSet, basename="stock-list")
router.register("stockbinlist", StockBinViewSet, basename="stock-bin-list")
router.register("emptybin", EmptyBinViewSet, basename="stock-empty-bin")
router.register("occupiedbin", OccupiedBinViewSet, basename="stock-occupied-bin")
router.register("cyclecount", CyclecountModeDayViewSet, basename="stock-cyclecount")
router.register("cyclecountrecorder", CyclecountRecorderViewSet, basename="stock-cyclecount-recorder")
router.register("handcount", ManualCyclecountModeViewSet, basename="stock-handcount")
router.register("handcountrecorder", ManualCyclecountRecorderViewSet, basename="stock-handcount-recorder")
router.register("qtyrecorder", StockQtyRecorderViewSet, basename="stock-qty-recorder")
router.register("costlayer", StockCostLayerViewSet, basename="stock-cost-layer")
router.register("costallocation", StockCostAllocationViewSet, basename="stock-cost-allocation")

urlpatterns = [
    path("goods_search/", StockGoodsSearchView.as_view(), name="stock-goods-search"),
    path("bin_options/", StockTargetBinOptionsView.as_view(), name="stock-bin-options"),
    path("", include(router.urls)),
]
