# -*- coding: utf-8 -*-

"""
@Remark: pim_listing 视图包聚合导出
"""
from apps.pim_listing.views.attribute_mapping import ChannelAttributeMappingViewSet
from apps.pim_listing.views.category import CategoryPredictAPIView, CategorySchemaAPIView
from apps.pim_listing.views.listing import ChannelListingViewSet
from apps.pim_listing.views.profile import MasterProductProfileViewSet
from apps.pim_listing.views.shop import ChannelShopConfigViewSet

__all__ = [
    "CategoryPredictAPIView",
    "CategorySchemaAPIView",
    "ChannelAttributeMappingViewSet",
    "ChannelListingViewSet",
    "ChannelShopConfigViewSet",
    "MasterProductProfileViewSet",
]
