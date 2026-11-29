# -*- coding: utf-8 -*-

"""
@Remark: Mercado Libre OAuth 2.0 授权流程接口视图
"""
from html import escape
import json

from django.http import HttpResponse
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView as DRFAPIView

from apps.custom_api_view import CustomAPIView
from apps.pim_listing.models import (
    ChannelShopConfig,
    PlatformChoices,
    ShopAuthStatusChoices,
    ShopTypeChoices,
)
from apps.pim_listing.serializers import ChannelShopConfigSerializer
from apps.pim_listing.services.meli_oauth import (
    MeliOAuthError,
    MeliOAuthService,
)
from utils.jsonResponse import DetailResponse, ErrorResponse


def _public_oauth_config_payload(cfg: dict) -> dict:
    return {
        "app_id": cfg["app_id"],
        "has_client_secret": cfg["has_client_secret"],
        "client_secret_masked": cfg["client_secret_masked"],
        "redirect_uri": cfg["redirect_uri"],
        "custom_redirect_uri": cfg["custom_redirect_uri"],
        "default_redirect_uri": cfg["default_redirect_uri"],
        "use_pkce": cfg["use_pkce"],
        "is_configured": cfg["is_configured"],
        "source": cfg["source"],
    }


def _render_oauth_callback_html(
    *,
    success: bool,
    title: str,
    message: str,
    detail: str = "",
    post_payload: dict | None = None,
    target_origin: str = "*",
) -> HttpResponse:
    safe_title = escape(title)
    safe_message = escape(message)
    safe_detail = escape(detail)
    icon_bg = "#ecfdf3" if success else "#fef2f2"
    icon_color = "#16a34a" if success else "#dc2626"
    icon_char = "&#10003;" if success else "&#10007;"
    btn_bg = "#0052d9" if success else "#4b5563"

    payload_json = json.dumps(post_payload or {"type": "PIM_MELI_OAUTH_RESULT", "success": success}, ensure_ascii=False)
    safe_origin = target_origin if target_origin.startswith(("http://", "https://")) else "*"
    origin_json = json.dumps(safe_origin)

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_title}</title>
  <style>
    body {{
      margin: 0;
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      background: #f3f6fb;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif;
      color: #1f2937;
    }}
    .card {{
      width: 440px;
      max-width: calc(100vw - 32px);
      background: #ffffff;
      border-radius: 12px;
      box-shadow: 0 12px 32px rgba(15, 23, 42, 0.10);
      padding: 32px 28px;
      text-align: center;
    }}
    .icon {{
      width: 56px;
      height: 56px;
      border-radius: 50%;
      margin: 0 auto 16px;
      background: {icon_bg};
      color: {icon_color};
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 28px;
      font-weight: 700;
    }}
    h1 {{
      margin: 0 0 10px;
      font-size: 20px;
      font-weight: 600;
      color: #111827;
    }}
    p {{
      margin: 0 0 8px;
      font-size: 14px;
      line-height: 1.6;
      color: #4b5563;
    }}
    .detail {{
      font-size: 12.5px;
      color: #6b7280;
      margin-top: 8px;
      padding: 10px 12px;
      background: #f9fafb;
      border-radius: 8px;
      word-break: break-all;
    }}
    .actions {{
      margin-top: 22px;
    }}
    .btn {{
      display: inline-block;
      padding: 9px 22px;
      border-radius: 6px;
      border: none;
      background: {btn_bg};
      color: #ffffff;
      font-size: 14px;
      cursor: pointer;
    }}
    .auto-tip {{
      margin-top: 10px;
      font-size: 12px;
      color: #9ca3af;
    }}
  </style>
</head>
<body>
  <div class="card">
    <div class="icon">{icon_char}</div>
    <h1>{safe_title}</h1>
    <p>{safe_message}</p>
    {f'<div class="detail">{safe_detail}</div>' if safe_detail else ''}
    <div class="actions">
      <button class="btn" onclick="window.close()">关闭窗口</button>
    </div>
    <div class="auto-tip" id="autoTip"></div>
  </div>
  <script>
    (function () {{
      var payload = {payload_json};
      var targetOrigin = {origin_json};
      try {{
        if (window.opener && !window.opener.closed) {{
          window.opener.postMessage(payload, targetOrigin);
          if (payload.success) {{
            var tip = document.getElementById('autoTip');
            if (tip) tip.textContent = '已通知店铺管理页面刷新，窗口即将自动关闭…';
            setTimeout(function () {{ window.close(); }}, 1500);
          }}
        }}
      }} catch (e) {{
        // 忽略跨域 postMessage 异常
      }}
    }})();
  </script>
</body>
</html>"""
    return HttpResponse(html, content_type="text/html; charset=utf-8")


class MeliOAuthConfigAPIView(CustomAPIView):
    """
    Mercado Libre OAuth 应用配置管理：
    GET / PUT /api/pim/oauth/mercado/config/
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        cfg = MeliOAuthService.get_config(request)
        return DetailResponse(data=_public_oauth_config_payload(cfg), msg="获取成功")

    def put(self, request, *args, **kwargs):
        app_id = str(request.data.get("app_id") or "").strip()
        client_secret = request.data.get("client_secret", None)
        redirect_uri = str(request.data.get("redirect_uri") or "").strip()
        use_pkce = bool(request.data.get("use_pkce", True))

        if not app_id:
            return ErrorResponse(msg="请填写 Mercado Libre App ID (client_id)", code=400)

        existing = MeliOAuthService.get_config(request)
        if not (client_secret and str(client_secret).strip()) and not existing["has_client_secret"]:
            return ErrorResponse(msg="首次配置请填写 Client Secret", code=400)

        saved = MeliOAuthService.save_config(
            app_id=app_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri,
            use_pkce=use_pkce,
            user=request.user,
        )
        return DetailResponse(data=_public_oauth_config_payload(saved), msg="美客多 OAuth 应用配置已保存")


class MeliOAuthAuthorizeUrlAPIView(CustomAPIView):
    """
    生成 Mercado Libre OAuth 2.0 授权链接（支持新建店铺授权 & 已有店铺重新授权）：
    POST /api/pim/oauth/mercado/authorize-url/
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        cfg = MeliOAuthService.get_config(request)
        if not cfg["is_configured"]:
            return ErrorResponse(
                msg="尚未配置 Mercado Libre OAuth 应用（App ID 与 Client Secret），请先完成应用配置。",
                code=400,
                data={"error_code": "oauth_not_configured"},
            )

        shop_pk = str(request.data.get("shop_pk") or request.data.get("id") or "").strip()
        site = str(request.data.get("site") or "").strip().upper()
        shop_name = str(request.data.get("shop_name") or "").strip()
        custom_shop_id = str(request.data.get("shop_id") or "").strip()
        sync_order = request.data.get("sync_platform_warehouse_order", True)
        frontend_origin = str(request.data.get("frontend_origin") or "").strip()

        if shop_pk:
            shop = ChannelShopConfig.objects.filter(id=shop_pk).first()
            if not shop:
                return ErrorResponse(msg="未找到需要重新授权的店铺", code=404)
            if shop.platform != PlatformChoices.MERCADO:
                return ErrorResponse(msg="当前仅支持对 Mercado Libre 店铺发起美客多 OAuth 授权", code=400)
            update_fields = []
            if site and site != shop.site:
                shop.site = site
                update_fields.append("site")
            if shop_name and shop_name != shop.shop_name:
                shop.shop_name = shop_name
                update_fields.append("shop_name")
            if "sync_platform_warehouse_order" in request.data:
                shop.sync_platform_warehouse_order = bool(sync_order)
                update_fields.append("sync_platform_warehouse_order")
            if update_fields:
                update_fields.append("update_datetime")
                shop.save(update_fields=update_fields)
        else:
            if not site:
                return ErrorResponse(msg="请选择 Mercado Libre 站点", code=400)
            if not shop_name:
                return ErrorResponse(msg="请输入店铺名称", code=400)
            if custom_shop_id and ChannelShopConfig.objects.filter(shop_id=custom_shop_id).exists():
                return ErrorResponse(msg="该店铺唯一标识 (shop_id) 已存在，请更换", code=400)

            audit_kwargs = {}
            user = getattr(request, "user", None)
            if user and getattr(user, "is_authenticated", False):
                audit_kwargs["creator"] = user
                audit_kwargs["modifier"] = str(getattr(user, "id", ""))
                audit_kwargs["dept_belong"] = getattr(user, "dept_id", None)

            shop = ChannelShopConfig.objects.create(
                shop_type=ShopTypeChoices.MERCADO,
                platform=PlatformChoices.MERCADO,
                site=site,
                shop_id=custom_shop_id,
                shop_name=shop_name,
                sync_platform_warehouse_order=bool(sync_order),
                auth_status=ShopAuthStatusChoices.PENDING,
                is_active=True,
                **audit_kwargs,
            )

        try:
            session_info = MeliOAuthService.build_authorize_session(
                shop=shop,
                request=request,
                frontend_origin=frontend_origin,
            )
        except MeliOAuthError as exc:
            return ErrorResponse(msg=str(exc), code=400, data={"error_code": exc.code})

        shop_data = ChannelShopConfigSerializer(shop, request=request).data
        return DetailResponse(
            data={
                **session_info,
                "shop": shop_data,
            },
            msg="已生成 Mercado Libre 授权链接",
        )


class MeliOAuthCallbackAPIView(DRFAPIView):
    """
    Mercado Libre OAuth 2.0 回调入口（由 Mercado Libre 授权页浏览器跳转，无需 JWT，靠一次性 state 校验）：
    GET /api/pim/oauth/mercado/callback/?code=TG-xxx&state=yyy
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, *args, **kwargs):
        error = str(request.query_params.get("error") or "").strip()
        error_desc = str(request.query_params.get("error_description") or "").strip()
        if error:
            reason = error_desc or error
            return _render_oauth_callback_html(
                success=False,
                title="Mercado Libre 授权未完成",
                message="您在 Mercado Libre 页面取消了授权或平台返回了错误。",
                detail=reason,
                post_payload={
                    "type": "PIM_MELI_OAUTH_RESULT",
                    "success": False,
                    "message": reason,
                },
            )

        code = str(request.query_params.get("code") or "").strip()
        state = str(request.query_params.get("state") or "").strip()

        try:
            result = MeliOAuthService.complete_callback(code=code, state=state, request=request)
        except MeliOAuthError as exc:
            return _render_oauth_callback_html(
                success=False,
                title="Mercado Libre 授权失败",
                message=str(exc),
                post_payload={
                    "type": "PIM_MELI_OAUTH_RESULT",
                    "success": False,
                    "message": str(exc),
                    "error_code": exc.code,
                },
            )

        shop: ChannelShopConfig = result["shop"]
        nickname = result.get("nickname") or ""
        meli_user_id = result.get("meli_user_id") or shop.shop_id
        detail_parts = [f"店铺：{shop.shop_name}", f"站点：{shop.site}"]
        if meli_user_id:
            detail_parts.append(f"卖家 ID：{meli_user_id}")
        if nickname:
            detail_parts.append(f"卖家昵称：{nickname}")

        return _render_oauth_callback_html(
            success=True,
            title="Mercado Libre 店铺授权成功",
            message="已完成平台 OAuth 授权并自动保存访问令牌，状态已更新为「已授权」。",
            detail=" | ".join(detail_parts),
            post_payload={
                "type": "PIM_MELI_OAUTH_RESULT",
                "success": True,
                "shop_pk": str(shop.id),
                "shop_id": shop.shop_id,
                "shop_name": shop.shop_name,
                "site": shop.site,
                "meli_user_id": meli_user_id,
                "nickname": nickname,
            },
            target_origin=result.get("frontend_origin") or "*",
        )


class MeliOAuthExchangeAPIView(CustomAPIView):
    """
    手动提交回调 URL 或授权码 (code + state) 完成令牌换取（适用于隔离浏览器/防关联浏览器授权场景）：
    POST /api/pim/oauth/mercado/exchange/
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        code = str(request.data.get("code") or request.data.get("callback_url") or "").strip()
        state = str(request.data.get("state") or "").strip()

        try:
            result = MeliOAuthService.complete_callback(code=code, state=state, request=request)
        except MeliOAuthError as exc:
            return ErrorResponse(msg=str(exc), code=400, data={"error_code": exc.code})

        shop_data = ChannelShopConfigSerializer(result["shop"], request=request).data
        return DetailResponse(
            data={
                "shop": shop_data,
                "meli_user_id": result.get("meli_user_id", ""),
                "nickname": result.get("nickname", ""),
            },
            msg="Mercado Libre 授权成功",
        )
