# -*- coding: utf-8 -*-

"""
@Remark: 浏览器采集插件（chrome_extension）专属对接接口
支持：
1. 插件账号密码登录校验 (session)
2. 获取商品管理无限级分类树 (categories)
3. 获取尺码表模板与分组列表 (size_charts / product_groups)
4. 接收义乌购中文站、义乌购英文站、1688、速卖通、拼多多批发、搜款网等商品采集上报 (collect)
"""
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.base_service import ServiceError
from apps.product_crawl.services import CrawlExtensionService
from apps.product_crawl.services.crawl_extension_service import (
    ALLOWED_IMAGE_EXTS,
    CONTENT_TYPE_EXT_MAP,
    DEFAULT_SIZE_CHARTS,
)

resolve_extension_user = CrawlExtensionService.resolve_extension_user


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
        try:
            data = CrawlExtensionService.from_request(request).authenticate_session(username, password)
            return Response(data)
        except ServiceError as exc:
            return Response({"code": exc.code, "message": exc.msg}, status=exc.code)


class ExtensionCategoriesAPIView(APIView):
    """
    获取商品管理分类树接口（供插件 CategoryCascader 级联选择器使用）
    GET /api/product_crawl/extension/categories/ (同时兼容 /api/product_category_all)
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, *args, **kwargs):
        roots = CrawlExtensionService.from_request(request).get_category_tree()
        return Response(roots)


class ExtensionProductGroupsAPIView(APIView):
    """
    获取采集分组列表接口（供插件 Popup 分组下拉框使用）
    GET /api/product_crawl/extension/product_groups/ (同时兼容 /api/product_group_all)
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, *args, **kwargs):
        groups = CrawlExtensionService.from_request(request).get_product_groups()
        return Response(groups)


class ExtensionSizeChartListAPIView(APIView):
    """
    获取尺码表列表接口（供插件 Popup 尺码表下拉框使用）
    GET /api/product_crawl/extension/size_charts/ (同时兼容 /api/size_chart_all)
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, *args, **kwargs):
        options = CrawlExtensionService.from_request(request).get_size_charts()
        return Response({"code": 2000, "data": options})


class ExtensionSizeChartDetailAPIView(APIView):
    """
    获取尺码表详情接口
    GET /api/product_crawl/extension/size_charts/<chart_id>/ (同时兼容 /api/size_chart/<chart_id>)
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, chart_id, *args, **kwargs):
        content = CrawlExtensionService.from_request(request).get_size_chart_detail(chart_id)
        return Response({"code": 2000, "content": content})


class ExtensionCollectAPIView(APIView):
    """
    接收浏览器插件上报的商品采集数据
    POST /api/product_crawl/extension/collect/
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        payload = request.data if isinstance(request.data, dict) else {}
        try:
            result = CrawlExtensionService.from_request(request).collect_product(payload, request)
            return Response(result)
        except ServiceError as exc:
            return Response({"code": "ERROR", "message": exc.msg}, status=exc.code)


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
        try:
            full_url = CrawlExtensionService.from_request(request).upload_image(img, request)
            return Response({
                "code": "SUCCESS",
                "status_code": 2000,
                "message": "上传成功",
                "url": full_url,
            })
        except ServiceError as exc:
            return Response({"code": "ERROR", "message": exc.msg}, status=exc.code)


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
        result = CrawlExtensionService.from_request(request).check_spider_url_exists(spider_url)
        return Response(result)
