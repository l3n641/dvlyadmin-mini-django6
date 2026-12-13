from rest_framework import exceptions
from utils.apiview import APIView as SystemAPIView
from utils.jsonResponse import ErrorResponse
from apps.base_service import ServiceError
from apps.custom_model_viewset import _format_validation_detail


class CustomAPIView(SystemAPIView):
    def handle_exception(self, exc):
        if isinstance(exc, ServiceError):
            return ErrorResponse(code=exc.code, msg=exc.msg, data=exc.data)
        response = super().handle_exception(exc)
        if isinstance(exc, exceptions.ValidationError) and hasattr(response, "data") and isinstance(response.data, dict):
            response.data["msg"] = _format_validation_detail(exc.detail)
        return response
