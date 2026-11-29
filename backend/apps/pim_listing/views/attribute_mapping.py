# -*- coding: utf-8 -*-

"""
@Remark: 标准属性 -> 平台属性映射配置视图集
"""
from apps.custom_model_viewset import CustomModelViewSet
from apps.pim_listing.models import ChannelAttributeMapping
from apps.pim_listing.serializers import ChannelAttributeMappingSerializer


class ChannelAttributeMappingViewSet(CustomModelViewSet):
    """
    标准属性 -> 平台属性映射配置接口：
    GET / POST / PUT / DELETE /api/pim/attribute-mappings/
    """
    queryset = ChannelAttributeMapping.objects.all().order_by(
        "platform", "category_id", "platform_attr_id"
    )
    serializer_class = ChannelAttributeMappingSerializer
    filterset_fields = ("platform", "category_id", "platform_attr_id")
    search_fields = ("category_id", "local_field_key", "platform_attr_id")
