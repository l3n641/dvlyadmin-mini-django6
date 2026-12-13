# -*- coding: utf-8 -*-

"""
@Remark: 自定义视图集
"""
from rest_framework import exceptions
from apps.base_service import ServiceError
from utils.jsonResponse import ErrorResponse
from utils.viewset import CustomModelViewSet as SystemCustomModelViewSet


def _format_validation_detail(detail, model=None):
    """将 DRF ValidationError.detail 解析为清晰易读的中文提示信息"""
    field_verbose_map = {}
    if model is not None and hasattr(model, "_meta"):
        for f in model._meta.fields:
            field_verbose_map[f.name] = getattr(f, "verbose_name", f.name)

    def _extract(node, field_key=None):
        if isinstance(node, list):
            if not node:
                return ""
            return _extract(node[0], field_key)
        if isinstance(node, dict):
            for k, v in node.items():
                res = _extract(v, k)
                if res:
                    return res
            return ""
        text = str(node)
        if field_key and field_key not in ("non_field_errors", "detail"):
            label = field_verbose_map.get(field_key, field_key)
            if text.startswith(("该字段", "此字段", "请填写", "输入有效", "无效")):
                return f"{label}：{text}"
        return text

    return _extract(detail) or str(detail)


class CustomModelViewSet(SystemCustomModelViewSet):
    def handle_exception(self, exc):
        if isinstance(exc, ServiceError):
            return ErrorResponse(code=exc.code, msg=exc.msg, data=exc.data)
        response = super().handle_exception(exc)
        if isinstance(exc, exceptions.ValidationError) and hasattr(response, "data") and isinstance(response.data, dict):
            model = getattr(getattr(self, "queryset", None), "model", None)
            response.data["msg"] = _format_validation_detail(exc.detail, model=model)
        return response
