# -*- coding: utf-8 -*-

"""
@Remark: 商品数据采集模块路由配置
"""
from django.urls import path
from rest_framework import routers

from apps.product_crawl.views.product import CrawlProductViewSet
from apps.product_crawl.views.extension import (
    ExtensionCategoriesAPIView,
    ExtensionCheckExistsAPIView,
    ExtensionCollectAPIView,
    ExtensionProductGroupsAPIView,
    ExtensionSessionAPIView,
    ExtensionSizeChartDetailAPIView,
    ExtensionSizeChartListAPIView,
    ExtensionUploadImageAPIView,
)

crawl_router = routers.SimpleRouter()
crawl_router.register(r"product", CrawlProductViewSet)

urlpatterns = [
    path("extension/session/", ExtensionSessionAPIView.as_view(), name="crawl_extension_session"),
    path("extension/categories/", ExtensionCategoriesAPIView.as_view(), name="crawl_extension_categories"),
    path("extension/product_groups/", ExtensionProductGroupsAPIView.as_view(), name="crawl_extension_groups"),
    path("extension/size_charts/", ExtensionSizeChartListAPIView.as_view(), name="crawl_extension_size_charts"),
    path(
        "extension/size_charts/<str:chart_id>/",
        ExtensionSizeChartDetailAPIView.as_view(),
        name="crawl_extension_size_chart_detail",
    ),
    path("extension/check_exists/", ExtensionCheckExistsAPIView.as_view(), name="crawl_extension_check_exists"),
    path("extension/upload_image/", ExtensionUploadImageAPIView.as_view(), name="crawl_extension_upload_image"),
    path("extension/collect/", ExtensionCollectAPIView.as_view(), name="crawl_extension_collect"),
]

urlpatterns += crawl_router.urls
