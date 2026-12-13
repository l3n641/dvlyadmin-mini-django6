# -*- coding: utf-8 -*-

"""
@Remark: 浏览器采集插件对接业务服务类
"""
from __future__ import annotations

import datetime
import os
import uuid

from django.conf import settings
from django.contrib.auth import authenticate
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

from apps.base_service import BaseService, ServiceError
from apps.goods.models import GoodsClass
from apps.product_crawl.models import CrawlProduct
from apps.product_crawl.services.crawl_product_service import CrawlProductService
from config import DOMAIN_HOST
from mysystem.models import Users

DEFAULT_SIZE_CHARTS = {
    "1": {
        "label": "通用服装标准尺码表",
        "content": [
            {"option_key": "Size", "values": "S M L XL XXL"},
            {"option_key": "Chest(cm)", "values": "92 96 100 104 108"},
            {"option_key": "Length(cm)", "values": "64 66 68 70 72"},
        ],
    },
    "2": {
        "label": "日用百货/杯壶容量规格表",
        "content": [
            {"option_key": "规格", "values": "350ml 500ml 750ml 1000ml"},
        ],
    },
    "3": {
        "label": "鞋靴欧码标准尺码表",
        "content": [
            {"option_key": "Size", "values": "36 37 38 39 40 41 42 43"},
        ],
    },
}

DEFAULT_PRODUCT_GROUPS = [
    {"id": "yiwugo_hot", "name": "义乌购爆款选品"},
    {"id": "daily_goods", "name": "日用百货采集"},
    {"id": "hardware_tools", "name": "五金工具采集"},
]

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".avif"}
CONTENT_TYPE_EXT_MAP = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/gif": ".gif",
    "image/bmp": ".bmp",
    "image/webp": ".webp",
    "image/avif": ".avif",
}


class CrawlExtensionService(BaseService):
    """浏览器采集插件（chrome_extension）业务服务"""

    @staticmethod
    def resolve_extension_user(request) -> Users | None:
        """
        从请求中解析操作用户：
        1. 若携带有效 JWT，直接取 request.user
        2. 若请求体包含 user/name + password，执行账号密码验证
        3. 兜底返回超级管理员或首个激活账号（方便本地开发免密快捷采集）
        """
        if getattr(request, "user", None) and request.user.is_authenticated:
            return request.user

        data = request.data if isinstance(request.data, dict) else {}
        username = str(data.get("user") or data.get("name") or data.get("username") or "").strip()
        password = str(data.get("password") or "").strip()

        if username and password:
            user = authenticate(username=username, password=password)
            if user and user.is_active:
                return user
            user_obj = Users.objects.filter(username=username, is_active=True).first()
            if user_obj and user_obj.check_password(password):
                return user_obj
            return None

        if username:
            user_obj = Users.objects.filter(username=username, is_active=True).first()
            if user_obj:
                return user_obj

        return (
            Users.objects.filter(is_superuser=True, is_active=True).first()
            or Users.objects.filter(is_active=True).first()
        )

    def authenticate_session(self, username: str, password: str) -> dict:
        """插件配置页登录校验"""
        uname = str(username or "").strip()
        pwd = str(password or "").strip()
        if not uname or not pwd:
            raise ServiceError("请输入用户名和密码", code=400)

        user = authenticate(username=uname, password=pwd)
        if not user:
            user_obj = Users.objects.filter(username=uname, is_active=True).first()
            if user_obj and user_obj.check_password(pwd):
                user = user_obj

        if not user or not user.is_active:
            raise ServiceError("用户名或密码错误", code=401)

        return {
            "code": 2000,
            "user_id": str(user.id),
            "name": user.username,
            "display_name": getattr(user, "name", "") or user.username,
            "message": "登录成功",
        }

    def get_category_tree(self) -> list[dict]:
        """构建商品管理无限级分类树（供插件级联选择器使用）"""
        classes = list(
            GoodsClass.objects.filter(is_delete=False)
            .order_by("sort", "create_datetime")
            .values("id", "goods_class", "parent_id")
        )
        nodes_by_id = {}
        for item in classes:
            cid = str(item["id"])
            nodes_by_id[cid] = {
                "id": item["goods_class"],
                "raw_id": cid,
                "name": item["goods_class"],
                "parent_id": str(item["parent_id"]) if item["parent_id"] else None,
            }

        roots = []
        for cid, node in nodes_by_id.items():
            pid = node.pop("parent_id", None)
            if pid and pid in nodes_by_id and pid != cid:
                nodes_by_id[pid].setdefault("children", []).append(node)
            else:
                roots.append(node)
        return roots

    def get_product_groups(self) -> list[dict]:
        return list(DEFAULT_PRODUCT_GROUPS)

    def get_size_charts(self) -> list[dict]:
        return [{"value": k, "label": v["label"]} for k, v in DEFAULT_SIZE_CHARTS.items()]

    def get_size_chart_detail(self, chart_id) -> list[dict]:
        chart = DEFAULT_SIZE_CHARTS.get(str(chart_id))
        return chart["content"] if chart else []

    def check_spider_url_exists(self, spider_url: str) -> dict:
        url = str(spider_url or "").strip()
        if not url:
            return {"code": "SUCCESS", "exists": False, "message": ""}

        existing = (
            CrawlProduct.objects.filter(spider_url=url, is_delete=False)
            .only("id", "spu", "title")
            .first()
        )
        if existing:
            return {
                "code": "SUCCESS",
                "exists": True,
                "message": "该链接已经采集，记录已存在",
                "data": {
                    "id": str(existing.id),
                    "spu": existing.spu,
                    "title": existing.title,
                },
            }
        return {"code": "SUCCESS", "exists": False, "message": ""}

    def collect_product(self, payload: dict, request) -> dict:
        """校验采集插件上报数据并入库"""
        if not isinstance(payload, dict) or not payload:
            raise ServiceError("采集数据不能为空", code=400)

        username = str(payload.get("user") or "").strip()
        password = str(payload.get("password") or "").strip()
        user = self.resolve_extension_user(request)
        if username and password and user is None:
            raise ServiceError("采集插件账号或密码错误，请在插件设置页重新验证登录", code=401)

        spider_url = str(
            payload.get("spider_url") or payload.get("url") or payload.get("urls") or ""
        ).strip()
        if spider_url and CrawlProduct.objects.filter(spider_url=spider_url, is_delete=False).exists():
            raise ServiceError("该链接已经采集", code=200)

        try:
            product = CrawlProductService(user=user).ingest_extension_payload(payload)
        except ServiceError:
            raise
        except Exception as exc:
            raise ServiceError(f"保存采集数据失败: {str(exc)}", code=400) from exc

        return {
            "code": "SUCCESS",
            "status_code": 2000,
            "message": "采集成功",
            "data": {
                "id": str(product.id),
                "spu": product.spu,
                "title": product.title,
                "sku_count": product.skus.filter(is_delete=False).count(),
            },
        }

    def upload_image(self, img, request) -> str:
        """保存浏览器插件上传的图片并返回可访问的完整 URL"""
        if not img:
            raise ServiceError("上传的图片不能为空", code=400)

        username = str(request.data.get("user") or "").strip()
        password = str(request.data.get("password") or "").strip()
        user = self.resolve_extension_user(request)
        if username and password and user is None:
            raise ServiceError("采集插件账号或密码错误，请在插件设置页重新验证登录", code=401)

        max_size = 20 * 1024 * 1024  # 20MB
        if img.size > max_size:
            raise ServiceError("图片大小不能超过 20MB", code=400)

        ext = os.path.splitext(img.name or "")[1].lower()
        content_type = (getattr(img, "content_type", "") or "").lower().split(";")[0].strip()
        if ext not in ALLOWED_IMAGE_EXTS:
            ext = CONTENT_TYPE_EXT_MAP.get(content_type, "")
        if not ext and content_type.startswith("image/"):
            ext = ".jpg"
        if not ext:
            raise ServiceError("不支持的图片格式", code=400)

        time_path = datetime.datetime.now().strftime("%Y-%m-%d")
        filename = f"{uuid.uuid4().hex}{ext}"
        relative_path = os.path.join("crawl", time_path, filename)

        try:
            saved_path = default_storage.save(relative_path, ContentFile(img.read()))
        except Exception as exc:
            raise ServiceError(f"保存图片失败: {str(exc)}", code=500) from exc

        domain = (DOMAIN_HOST or "").rstrip("/")
        media_url = settings.MEDIA_URL if settings.MEDIA_URL.startswith("/") else f"/{settings.MEDIA_URL}"
        if not media_url.endswith("/"):
            media_url += "/"
        clean_rel = saved_path.replace("\\", "/").lstrip("/")
        if domain:
            return f"{domain}{media_url}{clean_rel}"
        return request.build_absolute_uri(f"{media_url}{clean_rel}")
