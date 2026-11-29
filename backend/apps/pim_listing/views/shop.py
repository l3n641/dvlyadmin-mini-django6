# -*- coding: utf-8 -*-

"""
@Remark: 多平台店铺授权管理视图集
"""
from datetime import timedelta

from django.db.models import Count
from django.utils import timezone
from rest_framework.decorators import action

from apps.custom_model_viewset import CustomModelViewSet
from apps.pim_listing.models import (
    ChannelShopConfig,
    SHOP_SITES_BY_TYPE,
    SHOP_TYPE_TO_PLATFORM,
    ShopAuthStatusChoices,
    ShopTypeChoices,
)
from apps.pim_listing.serializers import ChannelShopConfigSerializer
from apps.pim_listing.services.meli_oauth import MeliOAuthError, MeliOAuthService
from utils.jsonResponse import DetailResponse, ErrorResponse


class ChannelShopConfigViewSet(CustomModelViewSet):
    """
    多平台店铺授权管理接口：
    GET / POST / PUT / DELETE /api/pim/shops/
    GET /api/pim/shops/meta/
    POST /api/pim/shops/{id}/reauthorize/
    POST /api/pim/shops/{id}/toggle-sync/
    """
    queryset = ChannelShopConfig.objects.all().order_by("-create_datetime")
    serializer_class = ChannelShopConfigSerializer
    filterset_fields = (
        "platform",
        "shop_type",
        "site",
        "auth_status",
        "is_active",
        "sync_platform_warehouse_order",
    )
    search_fields = ("shop_id", "shop_name", "site")

    @action(detail=False, methods=["get"], url_path="meta")
    def meta(self, request):
        """返回店铺类型、站点配置、授权状态枚举及各平台店铺统计"""
        counts_qs = (
            ChannelShopConfig.objects.values("shop_type")
            .annotate(total=Count("id"))
        )
        count_map = {int(row["shop_type"]): int(row["total"]) for row in counts_qs}

        shop_types = [
            {
                "value": int(choice.value),
                "platform": str(SHOP_TYPE_TO_PLATFORM[choice.value]),
                "label": str(choice.label),
                "count": count_map.get(int(choice.value), 0),
                "sites": SHOP_SITES_BY_TYPE.get(choice.value, []),
            }
            for choice in ShopTypeChoices
        ]
        auth_statuses = [
            {"value": str(choice.value), "label": str(choice.label)}
            for choice in ShopAuthStatusChoices
        ]

        return DetailResponse(
            data={
                "total": sum(count_map.values()),
                "shop_types": shop_types,
                "auth_statuses": auth_statuses,
            },
            msg="获取成功",
        )

    @action(detail=True, methods=["post"], url_path="reauthorize")
    def reauthorize(self, request, pk=None):
        """刷新/重新授权店铺状态"""
        instance = self.get_object()
        instance.auth_status = ShopAuthStatusChoices.AUTHORIZED
        instance.is_active = True
        instance.auth_expires_at = timezone.now() + timedelta(days=180)
        instance.save(update_fields=["auth_status", "is_active", "auth_expires_at", "update_datetime"])
        serializer = self.get_serializer(instance)
        return DetailResponse(data=serializer.data, msg="店铺授权已刷新")

    @action(detail=True, methods=["post"], url_path="refresh-token")
    def refresh_token(self, request, pk=None):
        """使用 refresh_token 调用平台 OAuth 接口续期并轮换刷新令牌"""
        instance = self.get_object()
        try:
            updated = MeliOAuthService.refresh_shop_token(instance, request=request)
        except MeliOAuthError as exc:
            return ErrorResponse(msg=str(exc), code=400, data={"error_code": exc.code})
        serializer = self.get_serializer(updated)
        return DetailResponse(data=serializer.data, msg="Mercado Libre 令牌刷新成功")

    @action(detail=True, methods=["post"], url_path="toggle-sync")
    def toggle_sync(self, request, pk=None):
        """快捷切换平台仓订单同步开关"""
        instance = self.get_object()
        raw_val = request.data.get("sync_platform_warehouse_order", None)
        if raw_val is None:
            new_val = not instance.sync_platform_warehouse_order
        else:
            new_val = bool(raw_val)
        instance.sync_platform_warehouse_order = new_val
        instance.save(update_fields=["sync_platform_warehouse_order", "update_datetime"])
        serializer = self.get_serializer(instance)
        return DetailResponse(
            data=serializer.data,
            msg="已开启平台仓订单同步" if new_val else "已关闭平台仓订单同步",
        )
