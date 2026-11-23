# -*- coding: utf-8 -*-

"""
@Remark: 浏览器采集插件（chrome_extension）专属对接接口
支持：
1. 插件账号密码登录校验 (session)
2. 获取商品管理无限级分类树 (categories)
3. 获取尺码表模板与分组列表 (size_charts / product_groups)
4. 接收义乌购中文站、义乌购英文站、1688、速卖通、拼多多批发、搜款网等商品采集上报 (collect)
"""
import datetime
import os
import uuid
from django.conf import settings
from django.contrib.auth import authenticate
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.goods.models import GoodsClass
from apps.product_crawl.models import CrawlProduct
from apps.product_crawl.views.serializers import ingest_extension_payload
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
        # 兼容未加密或明文对比的兜底查询
        user_obj = Users.objects.filter(username=username, is_active=True).first()
        if user_obj and user_obj.check_password(password):
            return user_obj
        return None

    if username:
        user_obj = Users.objects.filter(username=username, is_active=True).first()
        if user_obj:
            return user_obj

    return Users.objects.filter(is_superuser=True, is_active=True).first() or Users.objects.filter(is_active=True).first()


class ExtensionSessionAPIView(APIView):
    """
    插件配置页登录验证接口
    POST /api/product_crawl/extension/session/ (同时兼容 /api/session)
    请求体: {"name": "admin", "password": "..."}
    返回: {"code": 2000, "user_id": "...", "name": "admin"}
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        username = str(request.data.get("name") or request.data.get("username") or "").strip()
        password = str(request.data.get("password") or "").strip()
        if not username or not password:
            return Response({"code": 400, "message": "请输入用户名和密码"}, status=400)

        user = authenticate(username=username, password=password)
        if not user:
            user_obj = Users.objects.filter(username=username, is_active=True).first()
            if user_obj and user_obj.check_password(password):
                user = user_obj

        if not user or not user.is_active:
            return Response({"code": 401, "message": "用户名或密码错误"}, status=401)

        return Response({
            "code": 2000,
            "user_id": str(user.id),
            "name": user.username,
            "display_name": getattr(user, "name", "") or user.username,
            "message": "登录成功",
        })


class ExtensionCategoriesAPIView(APIView):
    """
    获取商品管理分类树接口（供插件 CategoryCascader 级联选择器使用）
    GET /api/product_crawl/extension/categories/ (同时兼容 /api/product_category_all)
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, *args, **kwargs):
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

        return Response(roots)


class ExtensionProductGroupsAPIView(APIView):
    """
    获取采集分组列表接口（供插件 Popup 分组下拉框使用）
    GET /api/product_crawl/extension/product_groups/ (同时兼容 /api/product_group_all)
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, *args, **kwargs):
        groups = [
            {"id": "yiwugo_hot", "name": "义乌购爆款选品"},
            {"id": "daily_goods", "name": "日用百货采集"},
            {"id": "hardware_tools", "name": "五金工具采集"},
        ]
        return Response(groups)


class ExtensionSizeChartListAPIView(APIView):
    """
    获取尺码表列表接口（供插件 Popup 尺码表下拉框使用）
    GET /api/product_crawl/extension/size_charts/ (同时兼容 /api/size_chart_all)
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, *args, **kwargs):
        options = [
            {"value": k, "label": v["label"]}
            for k, v in DEFAULT_SIZE_CHARTS.items()
        ]
        return Response({"code": 2000, "data": options})


class ExtensionSizeChartDetailAPIView(APIView):
    """
    获取尺码表详情接口
    GET /api/product_crawl/extension/size_charts/<chart_id>/ (同时兼容 /api/size_chart/<chart_id>)
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, chart_id, *args, **kwargs):
        chart = DEFAULT_SIZE_CHARTS.get(str(chart_id))
        content = chart["content"] if chart else []
        return Response({"code": 2000, "content": content})


class ExtensionCollectAPIView(APIView):
    """
    接收浏览器插件上报的商品采集数据
    POST /api/product_crawl/extension/collect/
    同时兼容:
      - /api/yiwugo_cn_collection
      - /api/yiwugo_en_collection
      - /api/collection_product_alibaba
      - /api/collection_product_alibaba_new
      - /api/collection_product_aliexpress
      - /api/collection_product_pingduoduo
      - /api/collection_product_vvic
      - /api/collection_product_vova
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        payload = request.data if isinstance(request.data, dict) else {}
        if not payload:
            return Response({"code": "ERROR", "message": "采集数据不能为空"}, status=400)

        # 若携带了用户名与密码，则校验凭据合法性
        username = str(payload.get("user") or "").strip()
        password = str(payload.get("password") or "").strip()
        user = resolve_extension_user(request)
        if username and password and user is None:
            return Response({"code": "ERROR", "message": "采集插件账号或密码错误，请在插件设置页重新验证登录"}, status=401)

        # 检查当前链接对应的采集记录是否已存在，存在则直接提示已采集
        spider_url = str(
            payload.get("spider_url") or payload.get("url") or payload.get("urls") or ""
        ).strip()
        if spider_url and CrawlProduct.objects.filter(spider_url=spider_url, is_delete=False).exists():
            return Response({
                "code": "ERROR",
                "message": "该链接已经采集",
            })

        try:
            product = ingest_extension_payload(payload, creator=user)
            return Response({
                "code": "SUCCESS",
                "status_code": 2000,
                "message": "采集成功",
                "data": {
                    "id": str(product.id),
                    "spu": product.spu,
                    "title": product.title,
                    "sku_count": product.skus.filter(is_delete=False).count(),
                },
            })
        except Exception as exc:
            return Response({
                "code": "ERROR",
                "message": f"保存采集数据失败: {str(exc)}",
            }, status=400)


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


class ExtensionUploadImageAPIView(APIView):
    """
    接收浏览器插件下载并上传的商品图片，保存到本地 media 目录并返回可访问的图片 URL
    POST /api/product_crawl/extension/upload_image/
    """
    authentication_classes = []
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, *args, **kwargs):
        img = request.FILES.get("file")
        if not img:
            return Response({"code": "ERROR", "message": "上传的图片不能为空"}, status=400)

        # 若携带了用户名与密码，则校验凭据合法性
        username = str(request.data.get("user") or "").strip()
        password = str(request.data.get("password") or "").strip()
        user = resolve_extension_user(request)
        if username and password and user is None:
            return Response(
                {"code": "ERROR", "message": "采集插件账号或密码错误，请在插件设置页重新验证登录"},
                status=401,
            )

        max_size = 20 * 1024 * 1024  # 20MB
        if img.size > max_size:
            return Response({"code": "ERROR", "message": "图片大小不能超过 20MB"}, status=400)

        ext = os.path.splitext(img.name or "")[1].lower()
        content_type = (getattr(img, "content_type", "") or "").lower().split(";")[0].strip()
        if ext not in ALLOWED_IMAGE_EXTS:
            ext = CONTENT_TYPE_EXT_MAP.get(content_type, "")
        if not ext and content_type.startswith("image/"):
            ext = ".jpg"
        if not ext:
            return Response({"code": "ERROR", "message": "不支持的图片格式"}, status=400)

        time_path = datetime.datetime.now().strftime("%Y-%m-%d")
        filename = f"{uuid.uuid4().hex}{ext}"
        relative_path = os.path.join("crawl", time_path, filename)

        try:
            saved_path = default_storage.save(relative_path, ContentFile(img.read()))
        except Exception as exc:
            return Response({"code": "ERROR", "message": f"保存图片失败: {str(exc)}"}, status=500)

        domain = (DOMAIN_HOST or "").rstrip("/")
        media_url = settings.MEDIA_URL if settings.MEDIA_URL.startswith("/") else f"/{settings.MEDIA_URL}"
        if not media_url.endswith("/"):
            media_url += "/"
        clean_rel = saved_path.replace("\\", "/").lstrip("/")
        if domain:
            full_url = f"{domain}{media_url}{clean_rel}"
        else:
            full_url = request.build_absolute_uri(f"{media_url}{clean_rel}")

        return Response({
            "code": "SUCCESS",
            "status_code": 2000,
            "message": "上传成功",
            "url": full_url,
        })


class ExtensionCheckExistsAPIView(APIView):
    """
    采集前查询当前链接是否已在数据库中存在采集记录
    GET /api/product_crawl/extension/check_exists/?spider_url=...
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, *args, **kwargs):
        spider_url = str(
            request.query_params.get("spider_url")
            or request.query_params.get("url")
            or ""
        ).strip()
        if not spider_url:
            return Response({"code": "SUCCESS", "exists": False, "message": ""})

        existing = (
            CrawlProduct.objects.filter(spider_url=spider_url, is_delete=False)
            .only("id", "spu", "title")
            .first()
        )
        if existing:
            return Response({
                "code": "SUCCESS",
                "exists": True,
                "message": "该链接已经采集，记录已存在",
                "data": {
                    "id": str(existing.id),
                    "spu": existing.spu,
                    "title": existing.title,
                },
            })
        return Response({"code": "SUCCESS", "exists": False, "message": ""})
