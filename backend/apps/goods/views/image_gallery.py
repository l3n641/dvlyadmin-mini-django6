# -*- coding: utf-8 -*-

"""
@Remark: 商品图册（已上传图片列表）接口
"""
import datetime
import os

from django.conf import settings
from rest_framework.permissions import IsAuthenticated

from apps.custom_api_view import CustomAPIView
from apps.goods.models import Goods
from config import DOMAIN_HOST
from utils.jsonResponse import DetailResponse

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}


class GoodsImageGalleryAPIView(CustomAPIView):
    """
    获取系统已上传的图片图册列表（按修改时间倒序）
    """
    permission_classes = [IsAuthenticated]
    step_permission = True

    def get(self, request, *args, **kwargs):
        keyword = (request.query_params.get("keyword") or "").strip().lower()
        domain = (DOMAIN_HOST or "").rstrip("/")
        media_url = settings.MEDIA_URL if settings.MEDIA_URL.startswith("/") else f"/{settings.MEDIA_URL}"
        if not media_url.endswith("/"):
            media_url += "/"

        items = []
        seen_urls = set()

        media_root = str(settings.MEDIA_ROOT)
        if os.path.isdir(media_root):
            disk_files = []
            for root, _dirs, files in os.walk(media_root):
                for fname in files:
                    ext = os.path.splitext(fname)[1].lower()
                    if ext not in IMAGE_EXTENSIONS:
                        continue
                    if keyword and keyword not in fname.lower():
                        continue
                    full_path = os.path.join(root, fname)
                    try:
                        mtime = os.path.getmtime(full_path)
                    except OSError:
                        mtime = 0
                    rel_path = os.path.relpath(full_path, media_root).replace(os.sep, "/")
                    disk_files.append((mtime, fname, rel_path))

            disk_files.sort(key=lambda x: x[0], reverse=True)
            for mtime, fname, rel_path in disk_files:
                url = f"{domain}{media_url}{rel_path}"
                if url not in seen_urls:
                    seen_urls.add(url)
                    update_time = (
                        datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
                        if mtime
                        else ""
                    )
                    items.append({
                        "url": url,
                        "name": fname,
                        "update_time": update_time,
                    })

        # 补充商品中引用但可能不在本地 media 目录的外部图片 URL
        for goods_obj in Goods.objects.filter(is_delete=False).only("goods_image", "goods_images"):
            urls = []
            if isinstance(goods_obj.goods_images, list):
                urls.extend(goods_obj.goods_images)
            if goods_obj.goods_image:
                urls.append(goods_obj.goods_image)
            for raw_url in urls:
                url = str(raw_url or "").strip()
                if not url or url in seen_urls:
                    continue
                fname = os.path.basename(url.split("?")[0]) or url
                if keyword and keyword not in fname.lower():
                    continue
                seen_urls.add(url)
                items.append({
                    "url": url,
                    "name": fname,
                    "update_time": "",
                })

        return DetailResponse(data={"list": items})
