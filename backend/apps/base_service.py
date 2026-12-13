# -*- coding: utf-8 -*-

"""
@Remark: 全局业务 Service 基类与统一业务异常定义
"""
from __future__ import annotations

import logging

from apps.common_utils import (
    build_create_audit_fields,
    build_update_audit_fields,
    resolve_modifier,
    resolve_operator_name,
)


class ServiceError(Exception):
    """
    统一业务异常，配合 CustomModelViewSet / CustomAPIView 的 handle_exception 自动转为 ErrorResponse。
    """

    def __init__(self, msg: str, code: int = 400, data=None):
        super().__init__(msg)
        self.msg = msg
        self.code = code
        self.data = data


class BaseService:
    """
    所有业务 Service 的基类：
    - 统一管理操作人上下文（user / creater / modifier）
    - 提供 from_request(request) 与跨 Service 透传上下文的 use(OtherService)
    - 提供基于实例上下文的审计字段快捷方法
    """

    default_creater: str = ""

    def __init__(self, user=None, creater: str = ""):
        self.user = user if (user and getattr(user, "is_authenticated", False)) else None
        self.creater = (creater or "").strip() or resolve_operator_name(
            self.user, default=self.default_creater
        )
        self.modifier = resolve_modifier(self.user)
        self.logger = logging.getLogger(f"{self.__class__.__module__}.{self.__class__.__name__}")

    @classmethod
    def from_request[TService: BaseService](cls: type[TService], request, creater: str = "") -> TService:
        """从 DRF Request 构建绑定当前登录用户上下文的 Service 实例"""
        return cls(user=getattr(request, "user", None), creater=creater)

    def use[TService: BaseService](self, service_cls: type[TService]) -> TService:
        """跨 Service 调用时复用当前操作人上下文"""
        return service_cls(user=self.user, creater=self.creater)

    def create_audit_fields(self) -> dict:
        """返回模型创建时的公共审计字段（creater / creator）"""
        return build_create_audit_fields(
            user=self.user,
            creater=self.creater,
            default_creater=self.default_creater,
        )

    def update_audit_fields(self) -> dict:
        """返回模型更新时的修改人字段（modifier）"""
        return build_update_audit_fields(user=self.user)
