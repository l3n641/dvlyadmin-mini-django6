# -*- coding: utf-8 -*-

"""
@Remark: 多平台 PIM 与一键刊登模块路由配置（挂载于 /api/pim/）
"""
from django.urls import path
from rest_framework import routers

from apps.pim_listing.views.attribute_mapping import ChannelAttributeMappingViewSet
from apps.pim_listing.views.category import CategoryPredictAPIView, CategorySchemaAPIView
from apps.pim_listing.views.listing import ChannelListingViewSet
from apps.pim_listing.views.meli_oauth import (
    MeliOAuthAuthorizeUrlAPIView,
    MeliOAuthCallbackAPIView,
    MeliOAuthConfigAPIView,
    MeliOAuthExchangeAPIView,
)
from apps.pim_listing.views.profile import MasterProductProfileViewSet
from apps.pim_listing.views.shop import ChannelShopConfigViewSet

pim_router = routers.SimpleRouter()
pim_router.register(r"profiles", MasterProductProfileViewSet, basename="pim-profiles")
pim_router.register(r"listings", ChannelListingViewSet, basename="pim-listings")
pim_router.register(r"shops", ChannelShopConfigViewSet, basename="pim-shops")
pim_router.register(
    r"attribute-mappings",
    ChannelAttributeMappingViewSet,
    basename="pim-attribute-mappings",
)

urlpatterns = [
    path("categories/predict/", CategoryPredictAPIView.as_view(), name="pim_category_predict"),
    path("categories/schema/", CategorySchemaAPIView.as_view(), name="pim_category_schema"),
    path("oauth/mercado/config/", MeliOAuthConfigAPIView.as_view(), name="pim_meli_oauth_config"),
    path("oauth/mercado/authorize-url/", MeliOAuthAuthorizeUrlAPIView.as_view(), name="pim_meli_oauth_authorize_url"),
    path("oauth/mercado/callback/", MeliOAuthCallbackAPIView.as_view(), name="pim_meli_oauth_callback"),
    path("oauth/mercado/exchange/", MeliOAuthExchangeAPIView.as_view(), name="pim_meli_oauth_exchange"),
]

urlpatterns += pim_router.urls
