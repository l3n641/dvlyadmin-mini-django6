# -*- coding: utf-8 -*-

"""
@Remark: 收货管理序列化器
"""
from rest_framework import serializers
from utils.serializers import CustomModelSerializer
from apps.goods.models import Goods
from apps.inbound.models import AsnList, AsnDetail, AsnPutawayRecord


ASN_STATUS_LABEL_MAP = {
    1: "待到货",
    2: "待卸货",
    3: "待分拣",
    4: "已分拣",
    5: "收货完成",
}


class BaseInboundSerializer(CustomModelSerializer):
    """公共序列化基类，统一返回创建人名称"""
    creator_name = serializers.SerializerMethodField(read_only=True)

    def get_creator_name(self, obj):
        if getattr(obj, "creator", None):
            return obj.creator.name or obj.creator.username
        return "系统"


class AsnDetailSerializer(BaseInboundSerializer):
    """到货通知书明细-序列化器"""
    asn_status_label = serializers.SerializerMethodField(read_only=True)
    pending_putaway_qty = serializers.SerializerMethodField(read_only=True)

    def get_asn_status_label(self, obj):
        return ASN_STATUS_LABEL_MAP.get(obj.asn_status, "未知状态")

    def get_pending_putaway_qty(self, obj):
        return max((obj.goods_actual_qty or 0) - (obj.sorted_qty or 0), 0)

    def _get_goods_meta(self, goods_code: str) -> dict:
        cache = getattr(self, "_goods_meta_cache", None)
        if cache is None:
            cache = {}
            self._goods_meta_cache = cache
        if goods_code not in cache:
            goods_row = (
                Goods.objects.filter(goods_code=goods_code, is_delete=False)
                .values("goods_image", "goods_images", "goods_cost")
                .first()
            )
            img = ""
            cost = 0.0
            if goods_row:
                img = str(goods_row.get("goods_image") or "").strip()
                if not img and isinstance(goods_row.get("goods_images"), list) and goods_row["goods_images"]:
                    img = str(goods_row["goods_images"][0] or "").strip()
                cost = float(goods_row.get("goods_cost") or 0)
            cache[goods_code] = {"goods_image": img, "goods_cost": cost}
        return cache[goods_code]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not data.get("goods_image") and instance.goods_code:
            data["goods_image"] = self._get_goods_meta(instance.goods_code)["goods_image"]
        if instance.purchase_price is not None:
            data["purchase_price"] = round(float(instance.purchase_price), 2)
        else:
            base_qty = (
                instance.goods_actual_qty
                if (instance.asn_status >= 4 and instance.goods_actual_qty)
                else instance.goods_qty
            )
            if base_qty and instance.goods_cost:
                data["purchase_price"] = round(float(instance.goods_cost) / base_qty, 2)
            elif instance.goods_code:
                data["purchase_price"] = round(self._get_goods_meta(instance.goods_code)["goods_cost"], 2)
            else:
                data["purchase_price"] = 0.0
        return data

    class Meta:
        model = AsnDetail
        fields = "__all__"
        read_only_fields = ["id"]


class AsnListSerializer(BaseInboundSerializer):
    """到货通知书主表-序列化器"""
    asn_status_label = serializers.SerializerMethodField(read_only=True)
    details = serializers.SerializerMethodField(read_only=True)

    def get_asn_status_label(self, obj):
        return ASN_STATUS_LABEL_MAP.get(obj.asn_status, "未知状态")

    def get_details(self, obj):
        qs = AsnDetail.objects.filter(asn_code=obj.asn_code, is_delete=False).order_by("create_datetime", "id")
        return AsnDetailSerializer(qs, many=True).data

    class Meta:
        model = AsnList
        fields = "__all__"
        read_only_fields = ["id"]


class AsnPutawayRecordSerializer(BaseInboundSerializer):
    """收货上架记录-序列化器"""

    class Meta:
        model = AsnPutawayRecord
        fields = "__all__"
        read_only_fields = ["id"]
