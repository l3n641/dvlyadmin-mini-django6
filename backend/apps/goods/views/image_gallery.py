# -*- coding: utf-8 -*-

"""
@Remark: 商品图册（已上传图片列表）接口
"""
from rest_framework.permissions import IsAuthenticated

from apps.custom_api_view import CustomAPIView
from apps.goods.services import GoodsService
from utils.jsonResponse import DetailResponse


class GoodsImageGalleryAPIView(CustomAPIView):
    """
    获取系统已上传的图片图册列表（按修改时间倒序）
    """
    permission_classes = [IsAuthenticated]
    step_permission = True

    def get(self, request, *args, **kwargs):
        keyword = (request.query_params.get("keyword") or "").strip()
        items = GoodsService.from_request(request).list_gallery_images(keyword=keyword)
        return DetailResponse(data={"list": items})
