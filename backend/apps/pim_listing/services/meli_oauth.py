# -*- coding: utf-8 -*-

"""
@Remark: Mercado Libre OAuth 2.0 授权服务（支持多站点授权链接、PKCE S256、回调换取 Token、
         /users/me 卖家信息同步、Refresh Token 轮换刷新及系统配置读取）
"""
from __future__ import annotations

import base64
from datetime import datetime, timedelta
import hashlib
import json
import logging
import secrets
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qs, urlencode, urlparse

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
import requests

from apps.base_service import BaseService
from apps.pim_listing.models import (
    ChannelShopConfig,
    PlatformChoices,
    ShopAuthStatusChoices,
    ShopTypeChoices,
)

logger = logging.getLogger(__name__)


class MeliOAuthError(Exception):
    """Mercado Libre OAuth 流程异常"""

    def __init__(
        self,
        message: str,
        *,
        code: str = "oauth_error",
        status_code: Optional[int] = None,
        response_body: Any = None,
    ):
        super().__init__(message)
        self.code = code
        self.status_code = status_code
        self.response_body = response_body


class MeliOAuthService(BaseService):
    """
    Mercado Libre OAuth 2.0 授权服务类：
    - 应用配置读取与持久化（SystemConfig 优先，回退 settings/.env）
    - 多站点 OAuth 授权会话与 PKCE S256 参数生成
    - 回调授权码换取 Token 与 /users/me 卖家资料同步
    - Refresh Token 轮换刷新与临期自动静默续期
    """

    # Mercado Libre 官方各站点 OAuth 授权域名
    AUTH_DOMAINS: Dict[str, str] = {
        "MLB": "https://auth.mercadolivre.com.br",
        "MLA": "https://auth.mercadolibre.com.ar",
        "MLM": "https://auth.mercadolibre.com.mx",
        "MLC": "https://auth.mercadolibre.cl",
        "MCO": "https://auth.mercadolibre.com.co",
        "MPE": "https://auth.mercadolibre.com.pe",
        "MLU": "https://auth.mercadolibre.com.uy",
    }

    API_BASE_URL = "https://api.mercadolibre.com"
    OAUTH_TOKEN_URL = f"{API_BASE_URL}/oauth/token"
    USERS_ME_URL = f"{API_BASE_URL}/users/me"

    CONFIG_KEY = "pim_meli_oauth"
    STATE_CACHE_PREFIX = "pim_meli_oauth_state:"
    STATE_TTL_SECONDS = 900  # 15 分钟有效
    REQUEST_TIMEOUT = 20

    @staticmethod
    def _mask_secret(secret: str) -> str:
        cleaned = (secret or "").strip()
        if not cleaned:
            return ""
        if len(cleaned) <= 6:
            return "*" * len(cleaned)
        return f"{cleaned[:2]}{'*' * (len(cleaned) - 6)}{cleaned[-4:]}"

    @staticmethod
    def get_default_redirect_uri(request=None) -> str:
        """推算默认的 Mercado Libre OAuth 回调地址"""
        if request is not None:
            try:
                return request.build_absolute_uri("/api/pim/oauth/mercado/callback/")
            except Exception:
                pass
        domain_host = str(getattr(settings, "DOMAIN_HOST", "http://127.0.0.1:8000")).rstrip("/")
        return f"{domain_host}/api/pim/oauth/mercado/callback/"

    @classmethod
    def get_config(cls, request=None) -> Dict[str, Any]:
        """
        获取 Mercado Libre OAuth 应用配置：
        优先级：mysystem.SystemConfig(key='pim_meli_oauth') > settings / .env 环境变量
        """
        env_app_id = str(getattr(settings, "MELI_APP_ID", "") or "").strip()
        env_secret = str(getattr(settings, "MELI_CLIENT_SECRET", "") or "").strip()
        env_redirect = str(getattr(settings, "MELI_REDIRECT_URI", "") or "").strip()
        env_use_pkce = bool(getattr(settings, "MELI_USE_PKCE", True))

        db_data: Dict[str, Any] = {}
        try:
            from mysystem.models import SystemConfig

            cfg = SystemConfig.objects.filter(key=cls.CONFIG_KEY, status=True).first()
            if cfg and cfg.value:
                parsed = json.loads(cfg.value)
                if isinstance(parsed, dict):
                    db_data = parsed
        except Exception as exc:
            logger.debug("读取 SystemConfig(%s) 失败，回退环境变量: %s", cls.CONFIG_KEY, exc)

        app_id = str(db_data.get("app_id") or env_app_id or "").strip()
        client_secret = str(db_data.get("client_secret") or env_secret or "").strip()
        redirect_uri = str(db_data.get("redirect_uri") or env_redirect or "").strip()
        if "use_pkce" in db_data:
            use_pkce = bool(db_data.get("use_pkce"))
        else:
            use_pkce = env_use_pkce

        default_redirect = cls.get_default_redirect_uri(request)
        effective_redirect = redirect_uri or default_redirect

        if db_data.get("app_id") or db_data.get("client_secret"):
            source = "system_config"
        elif env_app_id or env_secret:
            source = "env"
        else:
            source = "unconfigured"

        return {
            "app_id": app_id,
            "client_secret": client_secret,
            "has_client_secret": bool(client_secret),
            "client_secret_masked": cls._mask_secret(client_secret),
            "redirect_uri": effective_redirect,
            "custom_redirect_uri": redirect_uri,
            "default_redirect_uri": default_redirect,
            "use_pkce": use_pkce,
            "is_configured": bool(app_id and client_secret),
            "source": source,
        }

    @classmethod
    def save_config(
        cls,
        *,
        app_id: str,
        client_secret: Optional[str] = None,
        redirect_uri: str = "",
        use_pkce: bool = True,
        user=None,
    ) -> Dict[str, Any]:
        """将 Mercado Libre OAuth 应用配置持久化到 SystemConfig"""
        from mysystem.models import SystemConfig

        existing = cls.get_config()
        final_app_id = (app_id or "").strip()
        # 编辑时若 client_secret 为空且已有旧密钥，则保留旧密钥
        if client_secret is None or not str(client_secret).strip():
            final_secret = existing.get("client_secret", "")
        else:
            final_secret = str(client_secret).strip()

        payload = {
            "app_id": final_app_id,
            "client_secret": final_secret,
            "redirect_uri": (redirect_uri or "").strip(),
            "use_pkce": bool(use_pkce),
        }

        defaults: Dict[str, Any] = {
            "title": "Mercado Libre OAuth 应用配置",
            "value": json.dumps(payload, ensure_ascii=False),
            "status": True,
            "form_item_type": 3,
            "tip": "由 PIM 店铺管理模块维护的美客多 OAuth 应用配置",
        }
        if user and getattr(user, "is_authenticated", False):
            defaults["modifier"] = str(getattr(user, "id", ""))

        obj, created = SystemConfig.objects.update_or_create(
            key=cls.CONFIG_KEY,
            defaults=defaults,
        )
        if created and user and getattr(user, "is_authenticated", False):
            obj.creator = user
            obj.save(update_fields=["creator"])

        return cls.get_config()

    @staticmethod
    def generate_pkce_pair() -> Tuple[str, str]:
        """生成 PKCE (RFC 7636) code_verifier 与 S256 code_challenge"""
        verifier = secrets.token_urlsafe(64)[:96]
        digest = hashlib.sha256(verifier.encode("ascii")).digest()
        challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
        return verifier, challenge

    @classmethod
    def get_auth_domain(cls, site: str) -> str:
        """根据站点编码获取 Mercado Libre 官方授权域名"""
        code = (site or "MLB").strip().upper()
        return cls.AUTH_DOMAINS.get(code, cls.AUTH_DOMAINS["MLB"])

    @classmethod
    def build_authorize_session(
        cls,
        *,
        shop: ChannelShopConfig,
        request=None,
        frontend_origin: str = "",
    ) -> Dict[str, Any]:
        """
        为指定店铺生成 Mercado Libre OAuth 2.0 授权 URL 并在缓存中写入一次性 state + PKCE verifier。
        """
        cfg = cls.get_config(request)
        if not cfg["is_configured"]:
            raise MeliOAuthError(
                "尚未配置 Mercado Libre OAuth 应用（App ID 与 Client Secret），请先在「美客多应用配置」或 .env 中配置。",
                code="oauth_not_configured",
            )

        site_code = (shop.site or "MLB").strip().upper()
        auth_domain = cls.get_auth_domain(site_code)
        state = secrets.token_urlsafe(24)

        query_params: Dict[str, str] = {
            "response_type": "code",
            "client_id": cfg["app_id"],
            "redirect_uri": cfg["redirect_uri"],
            "state": state,
        }

        code_verifier = ""
        if cfg["use_pkce"]:
            code_verifier, code_challenge = cls.generate_pkce_pair()
            query_params["code_challenge"] = code_challenge
            query_params["code_challenge_method"] = "S256"

        state_payload = {
            "shop_pk": str(shop.id),
            "site": site_code,
            "redirect_uri": cfg["redirect_uri"],
            "code_verifier": code_verifier,
            "frontend_origin": (frontend_origin or "").strip(),
            "created_at": timezone.now().isoformat(),
        }
        cache.set(
            f"{cls.STATE_CACHE_PREFIX}{state}",
            state_payload,
            timeout=cls.STATE_TTL_SECONDS,
        )

        authorize_url = f"{auth_domain}/authorization?{urlencode(query_params)}"
        return {
            "authorize_url": authorize_url,
            "state": state,
            "site": site_code,
            "redirect_uri": cfg["redirect_uri"],
            "use_pkce": cfg["use_pkce"],
            "expires_in": cls.STATE_TTL_SECONDS,
        }

    @staticmethod
    def _extract_error(resp_data: Any, status_code: int) -> str:
        if isinstance(resp_data, dict):
            msg = resp_data.get("message") or resp_data.get("error_description") or resp_data.get("error")
            if msg:
                return str(msg)
        return f"HTTP {status_code}: {resp_data}"

    @classmethod
    def _post_oauth_token(
        cls,
        payload: Dict[str, str],
        session: Optional[requests.Session] = None,
    ) -> Dict[str, Any]:
        http = session or requests.Session()
        try:
            resp = http.post(
                cls.OAUTH_TOKEN_URL,
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                data=payload,
                timeout=cls.REQUEST_TIMEOUT,
            )
        except requests.RequestException as exc:
            raise MeliOAuthError(f"请求 Mercado Libre Token 接口网络异常: {exc}", code="network_error") from exc

        try:
            data = resp.json()
        except ValueError:
            data = resp.text

        if not resp.ok or not isinstance(data, dict) or not data.get("access_token"):
            err_msg = cls._extract_error(data, resp.status_code)
            raise MeliOAuthError(
                f"Mercado Libre 换取令牌失败: {err_msg}",
                code="token_exchange_failed",
                status_code=resp.status_code,
                response_body=data,
            )
        return data

    @classmethod
    def _fetch_user_profile(
        cls,
        access_token: str,
        session: Optional[requests.Session] = None,
    ) -> Dict[str, Any]:
        """调用 /users/me 拉取已授权卖家昵称、站点与卖家 ID（非阻塞，失败时返回空字典）"""
        http = session or requests.Session()
        try:
            resp = http.get(
                cls.USERS_ME_URL,
                headers={
                    "Accept": "application/json",
                    "Authorization": f"Bearer {access_token}",
                },
                timeout=cls.REQUEST_TIMEOUT,
            )
            if resp.ok:
                data = resp.json()
                if isinstance(data, dict):
                    return data
        except Exception as exc:
            logger.warning("拉取 Mercado Libre /users/me 信息失败（不影响主授权流程）: %s", exc)
        return {}

    @staticmethod
    def parse_callback_input(raw_code: str, raw_state: str = "") -> Tuple[str, str]:
        """
        兼容两种输入：
        1. 直接传 code 和 state
        2. 粘贴完整回调 URL（如 https://xxx/callback?code=TG-xxx&state=yyy）
        """
        code_text = (raw_code or "").strip()
        state_text = (raw_state or "").strip()
        if code_text.startswith(("http://", "https://")) or ("code=" in code_text and "?" in code_text):
            parsed = urlparse(code_text)
            qs = parse_qs(parsed.query)
            extracted_code = (qs.get("code") or [""])[0].strip()
            extracted_state = (qs.get("state") or [""])[0].strip()
            if extracted_code:
                code_text = extracted_code
            if extracted_state and not state_text:
                state_text = extracted_state
        return code_text, state_text

    @classmethod
    def complete_callback(
        cls,
        *,
        code: str,
        state: str,
        request=None,
        session: Optional[requests.Session] = None,
    ) -> Dict[str, Any]:
        """
        处理 Mercado Libre OAuth 回调：
        1. 校验并消费一次性 state
        2. 调用 POST https://api.mercadolibre.com/oauth/token 换取 access_token / refresh_token
        3. 调用 GET https://api.mercadolibre.com/users/me 补全卖家资料
        4. 更新 ChannelShopConfig 凭证、授权状态与过期时间
        """
        clean_code, clean_state = cls.parse_callback_input(code, state)
        if not clean_code:
            raise MeliOAuthError("缺少授权码 (code)", code="missing_code")
        if not clean_state:
            raise MeliOAuthError("缺少安全校验参数 (state)", code="missing_state")

        cache_key = f"{cls.STATE_CACHE_PREFIX}{clean_state}"
        state_data = cache.get(cache_key)
        if not isinstance(state_data, dict):
            raise MeliOAuthError("授权会话已过期或无效，请重新点击「授权店铺」发起授权。", code="invalid_state")

        cfg = cls.get_config(request)
        if not cfg["is_configured"]:
            raise MeliOAuthError("Mercado Libre OAuth 应用配置缺失", code="oauth_not_configured")

        shop_pk = state_data.get("shop_pk")
        shop = ChannelShopConfig.objects.filter(id=shop_pk).first()
        if not shop:
            raise MeliOAuthError("未找到对应的待授权店铺记录", code="shop_not_found")

        token_payload: Dict[str, str] = {
            "grant_type": "authorization_code",
            "client_id": cfg["app_id"],
            "client_secret": cfg["client_secret"],
            "code": clean_code,
            "redirect_uri": str(state_data.get("redirect_uri") or cfg["redirect_uri"]),
        }
        if state_data.get("code_verifier"):
            token_payload["code_verifier"] = str(state_data["code_verifier"])

        token_data = cls._post_oauth_token(token_payload, session=session)
        # 换取成功后立即销毁一次性 state，防止重放
        cache.delete(cache_key)

        access_token = str(token_data.get("access_token") or "")
        refresh_token = str(token_data.get("refresh_token") or "")
        expires_in = int(token_data.get("expires_in") or 21600)
        meli_user_id = str(token_data.get("user_id") or "").strip()
        now = timezone.now()
        expires_at = now + timedelta(seconds=expires_in)

        user_profile = cls._fetch_user_profile(access_token, session=session)
        nickname = str(user_profile.get("nickname") or "").strip()
        profile_site_id = str(user_profile.get("site_id") or "").strip().upper()
        if not meli_user_id and user_profile.get("id"):
            meli_user_id = str(user_profile.get("id"))

        merged_credentials = dict(shop.credentials or {})
        merged_credentials.update(
            {
                "access_token": access_token,
                "refresh_token": refresh_token or merged_credentials.get("refresh_token", ""),
                "token_type": token_data.get("token_type", "Bearer"),
                "scope": token_data.get("scope", ""),
                "user_id": meli_user_id,
                "expires_in": expires_in,
                "expires_at": expires_at.isoformat(),
                "obtained_at": now.isoformat(),
                "nickname": nickname or merged_credentials.get("nickname", ""),
                "site_id": profile_site_id or shop.site or "MLB",
                "permalink": user_profile.get("permalink", merged_credentials.get("permalink", "")),
            }
        )

        shop.shop_type = ShopTypeChoices.MERCADO
        shop.platform = PlatformChoices.MERCADO
        shop.credentials = merged_credentials
        shop.auth_status = ShopAuthStatusChoices.AUTHORIZED
        shop.auth_expires_at = expires_at
        shop.is_active = True

        if profile_site_id and profile_site_id in cls.AUTH_DOMAINS:
            shop.site = profile_site_id

        # 若 shop_id 为系统自动生成的占位编码且真实 MeLi user_id 未被其他店铺占用，则同步为真实卖家 ID
        if meli_user_id and "_" in (shop.shop_id or ""):
            conflict = (
                ChannelShopConfig.objects.filter(shop_id=meli_user_id)
                .exclude(id=shop.id)
                .exists()
            )
            if not conflict:
                shop.shop_id = meli_user_id

        shop.save()

        return {
            "shop": shop,
            "meli_user_id": meli_user_id,
            "nickname": nickname,
            "site_id": shop.site,
            "expires_at": expires_at,
            "frontend_origin": str(state_data.get("frontend_origin") or ""),
        }

    @classmethod
    def refresh_shop_token(
        cls,
        shop: ChannelShopConfig,
        *,
        request=None,
        session: Optional[requests.Session] = None,
    ) -> ChannelShopConfig:
        """
        使用 refresh_token 刷新 Mercado Libre access_token，并立即覆盖保存轮换后的新 refresh_token。
        """
        if shop.platform != PlatformChoices.MERCADO:
            raise MeliOAuthError("仅支持 Mercado Libre 店铺执行 OAuth 令牌刷新", code="unsupported_platform")

        creds = dict(shop.credentials or {})
        refresh_token = str(creds.get("refresh_token") or "").strip()
        if not refresh_token:
            raise MeliOAuthError(
                "该店铺缺少 refresh_token，无法自动续期，请点击「重新授权」完成 OAuth 授权。",
                code="missing_refresh_token",
            )

        cfg = cls.get_config(request)
        if not cfg["is_configured"]:
            raise MeliOAuthError("尚未配置 Mercado Libre OAuth 应用（App ID / Client Secret）", code="oauth_not_configured")

        payload = {
            "grant_type": "refresh_token",
            "client_id": cfg["app_id"],
            "client_secret": cfg["client_secret"],
            "refresh_token": refresh_token,
        }

        try:
            token_data = cls._post_oauth_token(payload, session=session)
        except MeliOAuthError as exc:
            if exc.status_code in (400, 401):
                shop.auth_status = ShopAuthStatusChoices.EXPIRED
                shop.save(update_fields=["auth_status", "update_datetime"])
            raise

        now = timezone.now()
        expires_in = int(token_data.get("expires_in") or 21600)
        expires_at = now + timedelta(seconds=expires_in)

        creds.update(
            {
                "access_token": str(token_data.get("access_token") or ""),
                # Mercado Libre 每次刷新都会轮换 refresh_token，必须立刻覆盖保存
                "refresh_token": str(token_data.get("refresh_token") or refresh_token),
                "token_type": token_data.get("token_type", "Bearer"),
                "scope": token_data.get("scope", creds.get("scope", "")),
                "expires_in": expires_in,
                "expires_at": expires_at.isoformat(),
                "refreshed_at": now.isoformat(),
            }
        )
        if token_data.get("user_id"):
            creds["user_id"] = str(token_data["user_id"])

        shop.credentials = creds
        shop.auth_status = ShopAuthStatusChoices.AUTHORIZED
        shop.auth_expires_at = expires_at
        shop.is_active = True
        shop.save(update_fields=["credentials", "auth_status", "auth_expires_at", "is_active", "update_datetime"])
        return shop

    @classmethod
    def ensure_access_token_fresh(
        cls,
        shop: Optional[ChannelShopConfig],
        *,
        buffer_seconds: int = 300,
        session: Optional[requests.Session] = None,
    ) -> Optional[str]:
        """
        在调用 Mercado Libre 业务 API 前检查 access_token 是否临期/过期；
        若已配置 OAuth 应用且有 refresh_token，则自动静默续期。
        """
        if shop is None:
            return None
        creds = shop.credentials or {}
        access_token = str(creds.get("access_token") or "").strip()
        refresh_token = str(creds.get("refresh_token") or "").strip()

        expires_at: Optional[datetime] = shop.auth_expires_at
        if expires_at is None and creds.get("expires_at"):
            try:
                expires_at = datetime.fromisoformat(str(creds["expires_at"]))
                if timezone.is_naive(expires_at):
                    expires_at = timezone.make_aware(expires_at)
            except ValueError:
                expires_at = None

        needs_refresh = False
        if not access_token and refresh_token:
            needs_refresh = True
        elif expires_at is not None and refresh_token:
            if expires_at <= timezone.now() + timedelta(seconds=buffer_seconds):
                needs_refresh = True

        if needs_refresh:
            cfg = cls.get_config()
            if cfg["is_configured"]:
                updated_shop = cls.refresh_shop_token(shop, session=session)
                return str((updated_shop.credentials or {}).get("access_token") or "")

        return access_token or None
