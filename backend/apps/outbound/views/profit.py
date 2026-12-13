# -*- coding: utf-8 -*-

"""
@Remark: 发货管理 FIFO 利润统计接口
"""
from rest_framework.permissions import IsAuthenticated

from apps.custom_api_view import CustomAPIView
from apps.outbound.services import get_profit_summary
from utils.jsonResponse import DetailResponse


class OutboundProfitSummaryAPIView(CustomAPIView):
    """
    出库 FIFO 利润统计接口（继承 apps.custom_api_view.CustomAPIView）
    参数：
    - group_by: order(按发货单) | sku(按商品) | customer(按客户)
    - dn_code / goods_code / customer / source_code / start_date / end_date
    """

    permission_classes = [IsAuthenticated]
    step_permission = True

    def get(self, request, *args, **kwargs):
        group_by = str(request.query_params.get("group_by") or "order").strip().lower()
        if group_by not in ("order", "sku", "customer"):
            group_by = "order"

        data = get_profit_summary(
            dn_code=str(request.query_params.get("dn_code") or "").strip(),
            goods_code=str(request.query_params.get("goods_code") or "").strip(),
            customer=str(request.query_params.get("customer") or "").strip(),
            source_code=str(request.query_params.get("source_code") or "").strip(),
            start_date=str(request.query_params.get("start_date") or "").strip(),
            end_date=str(request.query_params.get("end_date") or "").strip(),
            group_by=group_by,
        )
        return DetailResponse(data=data, msg="获取成功")
