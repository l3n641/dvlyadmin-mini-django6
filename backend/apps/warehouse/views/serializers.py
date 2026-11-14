# -*- coding: utf-8 -*-

"""
@Remark: 仓库管理序列化器
"""
import hashlib
from rest_framework import serializers
from utils.serializers import CustomModelSerializer
from apps.warehouse.models import Warehouse, BinSize, BinProperty, BinSet


def generate_bar_code(text: str) -> str:
    """生成库位二维码/条形码 MD5 标识（与 GreaterWMS Md5.md5 保持一致）"""
    md5 = hashlib.md5()
    md5.update(str(text).encode("utf-8"))
    return md5.hexdigest()


class BaseWarehouseSerializer(CustomModelSerializer):
    """公共序列化基类，统一返回创建人名称"""
    creator_name = serializers.SerializerMethodField(read_only=True)

    def get_creator_name(self, obj):
        if getattr(obj, "creator", None):
            return obj.creator.name or obj.creator.username
        return "系统"


class WarehouseSerializer(BaseWarehouseSerializer):
    """仓库设置-序列化器"""

    def validate_warehouse_name(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("请输入仓库名称")
        if len(value) > 45:
            raise serializers.ValidationError("仓库名称不能超过45个字符")
        qs = Warehouse.objects.filter(warehouse_name=value, is_delete=False)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("仓库名称已存在")
        return value

    class Meta:
        model = Warehouse
        fields = "__all__"
        read_only_fields = ["id"]


class BinSizeSerializer(BaseWarehouseSerializer):
    """库位尺寸-序列化器"""

    def validate_bin_size(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("请输入库位尺寸")
        qs = BinSize.objects.filter(bin_size=value, is_delete=False)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("库位尺寸已存在")
        return value

    def validate_bin_size_w(self, value):
        if value is None or float(value) <= 0:
            raise serializers.ValidationError("库位长度必须大于0")
        return value

    def validate_bin_size_d(self, value):
        if value is None or float(value) <= 0:
            raise serializers.ValidationError("库位宽度必须大于0")
        return value

    def validate_bin_size_h(self, value):
        if value is None or float(value) <= 0:
            raise serializers.ValidationError("库位高度必须大于0")
        return value

    class Meta:
        model = BinSize
        fields = "__all__"
        read_only_fields = ["id"]


class BinPropertySerializer(BaseWarehouseSerializer):
    """库位属性-序列化器"""

    def validate_bin_property(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("请输入库位属性")
        qs = BinProperty.objects.filter(bin_property=value, is_delete=False)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("库位属性已存在")
        return value

    class Meta:
        model = BinProperty
        fields = "__all__"
        read_only_fields = ["id"]


class BinSetSerializer(BaseWarehouseSerializer):
    """库位设置-序列化器"""
    warehouse_name = serializers.SerializerMethodField(read_only=True)

    def get_warehouse_name(self, obj):
        if getattr(obj, "warehouse", None):
            return obj.warehouse.warehouse_name
        return ""

    def validate(self, attrs):
        warehouse = attrs.get("warehouse") or getattr(self.instance, "warehouse", None)
        bin_name = (attrs.get("bin_name") or getattr(self.instance, "bin_name", "") or "").strip()
        bin_size = (attrs.get("bin_size") or getattr(self.instance, "bin_size", "") or "").strip()
        bin_property = (attrs.get("bin_property") or getattr(self.instance, "bin_property", "") or "").strip()

        if not warehouse:
            raise serializers.ValidationError("请选择所属仓库")
        if not bin_name:
            raise serializers.ValidationError("请输入库位名称")
        if not bin_size:
            raise serializers.ValidationError("请选择库位尺寸")
        if not bin_property:
            raise serializers.ValidationError("请选择库位属性")

        # 检查同仓库下库位名称唯一性
        qs = BinSet.objects.filter(warehouse=warehouse, bin_name=bin_name, is_delete=False)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError(f"该仓库下库位名称【{bin_name}】已存在")

        # 校验库位尺寸是否存在（参考 GreaterWMS 逻辑）
        if not BinSize.objects.filter(bin_size=bin_size, is_delete=False).exists():
            raise serializers.ValidationError("所选库位尺寸不存在或已被修改")

        # 校验库位属性是否存在（参考 GreaterWMS 逻辑）
        if not BinProperty.objects.filter(bin_property=bin_property, is_delete=False).exists():
            raise serializers.ValidationError("所选库位属性不存在或已被修改")

        attrs["bin_name"] = bin_name
        attrs["bin_size"] = bin_size
        attrs["bin_property"] = bin_property
        if not self.instance or not getattr(self.instance, "bar_code", ""):
            attrs["bar_code"] = generate_bar_code(f"{warehouse.id}:{bin_name}")
        return attrs

    class Meta:
        model = BinSet
        fields = "__all__"
        read_only_fields = ["id", "bar_code"]


class BinSetImportSerializer(CustomModelSerializer):
    """库位设置导入-序列化器（支持按仓库名称或仓库ID导入）"""
    warehouse_name = serializers.CharField(write_only=True, required=False, allow_blank=True)

    def validate(self, attrs):
        warehouse = attrs.get("warehouse")
        warehouse_name = (attrs.pop("warehouse_name", "") or "").strip()
        if not warehouse and warehouse_name:
            warehouse = Warehouse.objects.filter(warehouse_name=warehouse_name, is_delete=False).first()
            if not warehouse:
                raise serializers.ValidationError(f"所属仓库【{warehouse_name}】不存在")
            attrs["warehouse"] = warehouse
        if not attrs.get("warehouse"):
            raise serializers.ValidationError("请填写有效的所属仓库")

        bin_name = (attrs.get("bin_name") or "").strip()
        if not bin_name:
            raise serializers.ValidationError("库位名称不能为空")
        if BinSet.objects.filter(warehouse=attrs["warehouse"], bin_name=bin_name, is_delete=False).exists():
            raise serializers.ValidationError(f"库位【{bin_name}】在仓库【{attrs['warehouse'].warehouse_name}】中已存在")

        bin_size = (attrs.get("bin_size") or "").strip()
        if not BinSize.objects.filter(bin_size=bin_size, is_delete=False).exists():
            raise serializers.ValidationError(f"库位尺寸【{bin_size}】不存在")

        bin_property = (attrs.get("bin_property") or "").strip()
        if not BinProperty.objects.filter(bin_property=bin_property, is_delete=False).exists():
            raise serializers.ValidationError(f"库位属性【{bin_property}】不存在")

        attrs["bar_code"] = generate_bar_code(f"{attrs['warehouse'].id}:{bin_name}")
        return attrs

    class Meta:
        model = BinSet
        fields = "__all__"
        read_only_fields = ["id"]
