# -*- coding: utf-8 -*-

"""
@Remark: 发货管理序列化器
"""
from rest_framework import serializers

from apps.goods.models import Goods
from apps.outbound.models import Customer, DispatchList, DnDetail, DnList, Driver, PickingList, WavePick
from utils.serializers import CustomModelSerializer

DN_STATUS_LABEL_MAP = {
    1: "预发货单",
    2: "新发货单",
    3: "待拣货",
    4: "已拣货",
    5: "已发货",
    6: "已签收",
}

PICKING_STATUS_LABEL_MAP = {
    0: "待拣货",
    1: "已拣货",
}

WAVE_STATUS_LABEL_MAP = {
    1: "待拣货",
    2: "已完成",
    3: "已取消",
}


class BaseOutboundSerializer(CustomModelSerializer):
    """公共序列化基类，统一返回创建人名称"""
    creator_name = serializers.SerializerMethodField(read_only=True)

    def get_creator_name(self, obj):
        if getattr(obj, "creator", None):
            return obj.creator.name or obj.creator.username
        return "系统"


class DnDetailSerializer(BaseOutboundSerializer):
    """发货单明细-序列化器"""
    dn_status_label = serializers.SerializerMethodField(read_only=True)
    back_order_label_text = serializers.SerializerMethodField(read_only=True)

    def get_dn_status_label(self, obj):
        return DN_STATUS_LABEL_MAP.get(obj.dn_status, "未知状态")

    def get_back_order_label_text(self, obj):
        return "是" if obj.back_order_label else "否"

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not data.get("goods_image") and instance.goods_code:
            cache = getattr(self, "_goods_img_cache", None)
            if cache is None:
                cache = {}
                self._goods_img_cache = cache
            if instance.goods_code not in cache:
                goods_row = (
                    Goods.objects.filter(goods_code=instance.goods_code, is_delete=False)
                    .values("goods_image", "goods_images")
                    .first()
                )
                img = ""
                if goods_row:
                    img = str(goods_row.get("goods_image") or "").strip()
                    if not img and isinstance(goods_row.get("goods_images"), list) and goods_row["goods_images"]:
                        img = str(goods_row["goods_images"][0] or "").strip()
                cache[instance.goods_code] = img
            data["goods_image"] = cache[instance.goods_code]
        return data

    class Meta:
        model = DnDetail
        fields = "__all__"
        read_only_fields = ["id"]


class DnListSerializer(BaseOutboundSerializer):
    """发货单主表-序列化器"""
    dn_status_label = serializers.SerializerMethodField(read_only=True)
    back_order_label_text = serializers.SerializerMethodField(read_only=True)
    details = serializers.SerializerMethodField(read_only=True)

    def get_dn_status_label(self, obj):
        return DN_STATUS_LABEL_MAP.get(obj.dn_status, "未知状态")

    def get_back_order_label_text(self, obj):
        return "是" if obj.back_order_label else "否"

    def get_details(self, obj):
        qs = DnDetail.objects.filter(dn_code=obj.dn_code, is_delete=False).order_by("create_datetime", "id")
        return DnDetailSerializer(qs, many=True).data

    class Meta:
        model = DnList
        fields = "__all__"
        read_only_fields = ["id"]


class PickingListSerializer(BaseOutboundSerializer):
    """拣货单明细-序列化器"""
    picking_status_label = serializers.SerializerMethodField(read_only=True)

    def get_picking_status_label(self, obj):
        return PICKING_STATUS_LABEL_MAP.get(obj.picking_status, "未知状态")

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not data.get("goods_desc") and instance.goods_code:
            cache = getattr(self, "_goods_desc_cache", None)
            if cache is None:
                cache = {}
                self._goods_desc_cache = cache
            if instance.goods_code not in cache:
                goods_row = (
                    Goods.objects.filter(goods_code=instance.goods_code, is_delete=False)
                    .values("goods_desc")
                    .first()
                )
                cache[instance.goods_code] = str(goods_row.get("goods_desc") or "") if goods_row else ""
            data["goods_desc"] = cache[instance.goods_code]
        return data

    class Meta:
        model = PickingList
        fields = "__all__"
        read_only_fields = ["id"]


class CustomerSerializer(BaseOutboundSerializer):
    """客户-序列化器"""

    class Meta:
        model = Customer
        fields = "__all__"
        read_only_fields = ["id"]


class DriverSerializer(BaseOutboundSerializer):
    """司机-序列化器"""

    class Meta:
        model = Driver
        fields = "__all__"
        read_only_fields = ["id"]


class DispatchListSerializer(BaseOutboundSerializer):
    """派车记录-序列化器"""

    class Meta:
        model = DispatchList
        fields = "__all__"
        read_only_fields = ["id"]


class WavePickSerializer(BaseOutboundSerializer):
    """波次拣货-序列化器"""
    wave_status_label = serializers.SerializerMethodField(read_only=True)

    def get_wave_status_label(self, obj):
        return WAVE_STATUS_LABEL_MAP.get(obj.wave_status, "未知状态")

    class Meta:
        model = WavePick
        fields = "__all__"
        read_only_fields = ["id"]
