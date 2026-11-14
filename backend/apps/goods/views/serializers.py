# -*- coding: utf-8 -*-

"""
@Remark: 商品管理及供应商序列化器
"""
import hashlib
from rest_framework import serializers
from utils.serializers import CustomModelSerializer
from apps.goods.models import (
    Goods,
    GoodsUnit,
    GoodsClass,
    GoodsColor,
    GoodsBrand,
    GoodsShape,
    GoodsSpecs,
    GoodsOrigin,
    Supplier,
)


def generate_bar_code(text: str) -> str:
    """生成商品二维码/条形码 MD5 标识（与 GreaterWMS Md5.md5 保持一致）"""
    md5 = hashlib.md5()
    md5.update(str(text).encode("utf-8"))
    return md5.hexdigest()


def normalize_goods_images(goods_images, goods_image):
    """规范化商品图片列表与主图：默认第一张为主图，若手动指定的主图在列表中则保留。"""
    if goods_images is None:
        raw_list = []
    elif isinstance(goods_images, list):
        raw_list = goods_images
    else:
        raise serializers.ValidationError("商品图片列表格式不正确")

    cleaned_images = []
    seen = set()
    for item in raw_list:
        url = str(item or "").strip()
        if url and url not in seen:
            seen.add(url)
            cleaned_images.append(url)

    main_image = str(goods_image or "").strip()
    if cleaned_images:
        if not main_image or main_image not in seen:
            main_image = cleaned_images[0]
        elif cleaned_images[0] != main_image:
            cleaned_images = [main_image] + [u for u in cleaned_images if u != main_image]
    elif main_image:
        cleaned_images = [main_image]

    return cleaned_images, main_image


def normalize_goods_suppliers(goods_suppliers, goods_supplier):
    """规范化商品供应商列表与展示字符串（兼容单字符串与多选列表）。"""
    raw_items = []
    if goods_suppliers is not None:
        if not isinstance(goods_suppliers, list):
            raise serializers.ValidationError("供应商列表格式不正确")
        raw_items = goods_suppliers
    elif goods_supplier:
        raw_items = str(goods_supplier).replace("，", ",").split(",")

    cleaned = []
    seen = set()
    for item in raw_items:
        name = str(item or "").strip()
        if name and name not in seen:
            seen.add(name)
            cleaned.append(name)

    return cleaned, ", ".join(cleaned)


class BaseGoodsSerializer(CustomModelSerializer):
    """公共序列化基类，统一返回创建人名称"""
    creator_name = serializers.SerializerMethodField(read_only=True)

    def get_creator_name(self, obj):
        if getattr(obj, "creator", None):
            return obj.creator.name or obj.creator.username
        return "系统"


class GoodsUnitSerializer(BaseGoodsSerializer):
    """商品单位-序列化器"""

    def validate_goods_unit(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("请输入商品单位")
        qs = GoodsUnit.objects.filter(goods_unit=value, is_delete=False)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("商品单位已存在")
        return value

    class Meta:
        model = GoodsUnit
        fields = "__all__"
        read_only_fields = ["id"]


class GoodsClassSerializer(BaseGoodsSerializer):
    """商品类别-序列化器（支持无限级父子分类）"""
    parent_name = serializers.SerializerMethodField(read_only=True)

    def get_parent_name(self, obj):
        if getattr(obj, "parent", None) and not getattr(obj.parent, "is_delete", False):
            return obj.parent.goods_class
        return None

    def to_internal_value(self, data):
        if hasattr(data, "copy"):
            data = data.copy()
        elif isinstance(data, dict):
            data = dict(data)
        if isinstance(data, dict) and data.get("parent") == "":
            data["parent"] = None
        return super().to_internal_value(data)

    def validate_goods_class(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("请输入商品类别")
        qs = GoodsClass.objects.filter(goods_class=value, is_delete=False)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("商品类别已存在")
        return value

    def validate(self, attrs):
        parent = attrs.get("parent", getattr(self.instance, "parent", None))
        if parent:
            if getattr(parent, "is_delete", False):
                raise serializers.ValidationError("所选上级类别不存在或已删除")
            if self.instance:
                if str(parent.id) == str(self.instance.id):
                    raise serializers.ValidationError("上级类别不能选择自身")
                curr = parent.parent
                visited = {str(self.instance.id), str(parent.id)}
                while curr:
                    curr_id = str(curr.id)
                    if curr_id == str(self.instance.id):
                        raise serializers.ValidationError("上级类别不能选择自身的子孙类别")
                    if curr_id in visited:
                        break
                    visited.add(curr_id)
                    curr = curr.parent
        return attrs

    class Meta:
        model = GoodsClass
        fields = "__all__"
        read_only_fields = ["id"]


class GoodsClassImportSerializer(CustomModelSerializer):
    """商品类别-导入序列化器（支持按上级类别名称关联父级）"""
    parent_name = serializers.CharField(write_only=True, required=False, allow_blank=True, default="")

    def validate(self, attrs):
        goods_class = (attrs.get("goods_class") or "").strip()
        if not goods_class:
            raise serializers.ValidationError("商品类别不能为空")
        if GoodsClass.objects.filter(goods_class=goods_class, is_delete=False).exists():
            raise serializers.ValidationError(f"商品类别【{goods_class}】已存在")
        attrs["goods_class"] = goods_class

        parent_name = (attrs.pop("parent_name", "") or "").strip()
        if parent_name:
            if parent_name == goods_class:
                raise serializers.ValidationError("上级类别不能与当前商品类别相同")
            parent_obj = GoodsClass.objects.filter(goods_class=parent_name, is_delete=False).first()
            if not parent_obj:
                request = self.context.get("request")
                creator = getattr(request, "user", None) if request else None
                parent_obj = GoodsClass.objects.create(goods_class=parent_name, creator=creator)
            attrs["parent"] = parent_obj
        return attrs

    class Meta:
        model = GoodsClass
        fields = "__all__"
        read_only_fields = ["id"]


class GoodsColorSerializer(BaseGoodsSerializer):
    """商品颜色-序列化器"""

    def validate_goods_color(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("请输入商品颜色")
        qs = GoodsColor.objects.filter(goods_color=value, is_delete=False)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("商品颜色已存在")
        return value

    class Meta:
        model = GoodsColor
        fields = "__all__"
        read_only_fields = ["id"]


class GoodsBrandSerializer(BaseGoodsSerializer):
    """商品品牌-序列化器"""

    def validate_goods_brand(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("请输入商品品牌")
        qs = GoodsBrand.objects.filter(goods_brand=value, is_delete=False)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("商品品牌已存在")
        return value

    class Meta:
        model = GoodsBrand
        fields = "__all__"
        read_only_fields = ["id"]


class GoodsShapeSerializer(BaseGoodsSerializer):
    """商品形状-序列化器"""

    def validate_goods_shape(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("请输入商品形状")
        qs = GoodsShape.objects.filter(goods_shape=value, is_delete=False)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("商品形状已存在")
        return value

    class Meta:
        model = GoodsShape
        fields = "__all__"
        read_only_fields = ["id"]


class GoodsSpecsSerializer(BaseGoodsSerializer):
    """商品规格-序列化器"""

    def validate_goods_specs(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("请输入商品规格")
        qs = GoodsSpecs.objects.filter(goods_specs=value, is_delete=False)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("商品规格已存在")
        return value

    class Meta:
        model = GoodsSpecs
        fields = "__all__"
        read_only_fields = ["id"]


class GoodsOriginSerializer(BaseGoodsSerializer):
    """商品产地-序列化器"""

    def validate_goods_origin(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("请输入商品产地")
        qs = GoodsOrigin.objects.filter(goods_origin=value, is_delete=False)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("商品产地已存在")
        return value

    class Meta:
        model = GoodsOrigin
        fields = "__all__"
        read_only_fields = ["id"]


class SupplierSerializer(BaseGoodsSerializer):
    """供应商-序列化器"""

    def validate_supplier_name(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("请输入供应商名称")
        qs = Supplier.objects.filter(supplier_name=value, is_delete=False)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("供应商名称已存在")
        return value

    def validate_supplier_level(self, value):
        if value is None or int(value) <= 0:
            raise serializers.ValidationError("供应商等级必须大于0")
        return int(value)

    class Meta:
        model = Supplier
        fields = "__all__"
        read_only_fields = ["id"]


class GoodsSerializer(BaseGoodsSerializer):
    """商品列表-序列化器"""

    def validate_goods_code(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("请输入商品编码")
        qs = Goods.objects.filter(goods_code=value, is_delete=False)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("商品编码已存在")
        return value

    def validate(self, attrs):
        goods_code = (attrs.get("goods_code") or getattr(self.instance, "goods_code", "") or "").strip()
        spu = (attrs.get("spu") if "spu" in attrs else getattr(self.instance, "spu", "")) or ""
        spu = str(spu).strip()
        goods_desc = (attrs.get("goods_desc") if "goods_desc" in attrs else getattr(self.instance, "goods_desc", "")) or ""
        goods_desc = str(goods_desc).strip()
        if "goods_suppliers" in attrs:
            raw_suppliers = attrs.get("goods_suppliers")
            raw_supplier_str = attrs.get("goods_supplier", "")
        elif "goods_supplier" in attrs:
            raw_suppliers = None
            raw_supplier_str = attrs.get("goods_supplier")
        else:
            raw_suppliers = getattr(self.instance, "goods_suppliers", None) or None
            raw_supplier_str = getattr(self.instance, "goods_supplier", "")
        goods_suppliers, goods_supplier = normalize_goods_suppliers(raw_suppliers, raw_supplier_str)
        goods_unit = (attrs.get("goods_unit") or getattr(self.instance, "goods_unit", "") or "").strip()
        goods_class = (attrs.get("goods_class") or getattr(self.instance, "goods_class", "") or "").strip()
        goods_brand = (attrs.get("goods_brand") or getattr(self.instance, "goods_brand", "") or "").strip()
        goods_color = (attrs.get("goods_color") if "goods_color" in attrs else getattr(self.instance, "goods_color", "")) or ""
        goods_color = str(goods_color).strip()
        goods_shape = (attrs.get("goods_shape") if "goods_shape" in attrs else getattr(self.instance, "goods_shape", "")) or ""
        goods_shape = str(goods_shape).strip()
        goods_specs = (attrs.get("goods_specs") or getattr(self.instance, "goods_specs", "") or "").strip()
        goods_origin = (attrs.get("goods_origin") or getattr(self.instance, "goods_origin", "") or "").strip()
        goods_barcode = (attrs.get("goods_barcode") if "goods_barcode" in attrs else getattr(self.instance, "goods_barcode", "")) or ""
        goods_barcode = str(goods_barcode).strip()

        raw_images = attrs.get("goods_images") if "goods_images" in attrs else getattr(self.instance, "goods_images", [])
        raw_main_image = attrs.get("goods_image") if "goods_image" in attrs else getattr(self.instance, "goods_image", "")
        goods_images, goods_image = normalize_goods_images(raw_images, raw_main_image)

        goods_weight = attrs.get("goods_weight", getattr(self.instance, "goods_weight", 0))
        goods_w = attrs.get("goods_w", getattr(self.instance, "goods_w", 0))
        goods_d = attrs.get("goods_d", getattr(self.instance, "goods_d", 0))
        goods_h = attrs.get("goods_h", getattr(self.instance, "goods_h", 0))
        goods_cost = attrs.get("goods_cost", getattr(self.instance, "goods_cost", 0))
        goods_price = attrs.get("goods_price", getattr(self.instance, "goods_price", 0))

        if not goods_code:
            raise serializers.ValidationError("请输入商品编码")
        if not goods_supplier:
            raise serializers.ValidationError("请选择供应商")
        if goods_weight is None or float(goods_weight) <= 0:
            raise serializers.ValidationError("商品重量必须大于0")
        if goods_w is None or float(goods_w) <= 0:
            raise serializers.ValidationError("商品长度必须大于0")
        if goods_d is None or float(goods_d) <= 0:
            raise serializers.ValidationError("商品宽度必须大于0")
        if goods_h is None or float(goods_h) <= 0:
            raise serializers.ValidationError("商品高度必须大于0")
        if not goods_unit:
            raise serializers.ValidationError("请选择商品单位")
        if not goods_class:
            raise serializers.ValidationError("请选择商品类别")
        if not goods_brand:
            raise serializers.ValidationError("请选择商品品牌")
        if not goods_specs:
            raise serializers.ValidationError("请选择商品规格")
        if not goods_origin:
            raise serializers.ValidationError("请选择商品产地")
        if goods_cost is None or float(goods_cost) <= 0:
            raise serializers.ValidationError("商品成本必须大于0")
        if goods_price is None or float(goods_price) <= 0:
            raise serializers.ValidationError("商品价格必须大于0")

        # 校验各关联属性是否存在（颜色与形状支持手动自由填写，不强制校验字典表）
        existing_suppliers = set(
            Supplier.objects.filter(supplier_name__in=goods_suppliers, is_delete=False)
            .values_list("supplier_name", flat=True)
        )
        missing_suppliers = [name for name in goods_suppliers if name not in existing_suppliers]
        if missing_suppliers:
            raise serializers.ValidationError(f"所选供应商不存在或已被修改: {', '.join(missing_suppliers)}")
        if not GoodsUnit.objects.filter(goods_unit=goods_unit, is_delete=False).exists():
            raise serializers.ValidationError("所选商品单位不存在或已被修改")
        if not GoodsClass.objects.filter(goods_class=goods_class, is_delete=False).exists():
            raise serializers.ValidationError("所选商品类别不存在或已被修改")
        if not GoodsBrand.objects.filter(goods_brand=goods_brand, is_delete=False).exists():
            raise serializers.ValidationError("所选商品品牌不存在或已被修改")
        if not GoodsSpecs.objects.filter(goods_specs=goods_specs, is_delete=False).exists():
            raise serializers.ValidationError("所选商品规格不存在或已被修改")
        if not GoodsOrigin.objects.filter(goods_origin=goods_origin, is_delete=False).exists():
            raise serializers.ValidationError("所选商品产地不存在或已被修改")

        attrs["goods_code"] = goods_code
        attrs["spu"] = spu
        attrs["goods_desc"] = goods_desc
        attrs["goods_supplier"] = goods_supplier
        attrs["goods_suppliers"] = goods_suppliers
        attrs["goods_unit"] = goods_unit
        attrs["goods_class"] = goods_class
        attrs["goods_brand"] = goods_brand
        attrs["goods_color"] = goods_color
        attrs["goods_shape"] = goods_shape
        attrs["goods_specs"] = goods_specs
        attrs["goods_origin"] = goods_origin
        attrs["goods_barcode"] = goods_barcode
        attrs["goods_images"] = goods_images
        attrs["goods_image"] = goods_image
        attrs["unit_volume"] = round((float(goods_w) * float(goods_d) * float(goods_h)) / 1000000000, 4)
        attrs["bar_code"] = generate_bar_code(goods_code)
        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not data.get("goods_suppliers") and data.get("goods_supplier"):
            data["goods_suppliers"], _ = normalize_goods_suppliers(None, data.get("goods_supplier"))
        return data

    class Meta:
        model = Goods
        fields = "__all__"
        read_only_fields = ["id", "unit_volume", "bar_code"]
        extra_kwargs = {
            "goods_supplier": {"required": False, "allow_blank": True},
        }


class GoodsImportSerializer(CustomModelSerializer):
    """商品列表导入-序列化器（参考 GreaterWMS 批量上传逻辑，自动补齐字典项与计算体积条码）"""

    def validate(self, attrs):
        goods_code = (attrs.get("goods_code") or "").strip()
        if not goods_code:
            raise serializers.ValidationError("商品编码不能为空")
        if Goods.objects.filter(goods_code=goods_code, is_delete=False).exists():
            raise serializers.ValidationError(f"商品编码【{goods_code}】已存在")

        goods_desc = str(attrs.get("goods_desc") or "").strip()
        spu = str(attrs.get("spu") or "").strip()
        goods_suppliers, goods_supplier = normalize_goods_suppliers(
            attrs.get("goods_suppliers"),
            attrs.get("goods_supplier") or "N/A",
        )
        if not goods_suppliers:
            goods_suppliers = ["N/A"]
            goods_supplier = "N/A"
        goods_unit = (attrs.get("goods_unit") or "").strip() or "N/A"
        goods_class = (attrs.get("goods_class") or "").strip() or "N/A"
        goods_brand = (attrs.get("goods_brand") or "").strip() or "N/A"
        goods_color = str(attrs.get("goods_color") or "").strip()
        goods_shape = str(attrs.get("goods_shape") or "").strip()
        goods_specs = (attrs.get("goods_specs") or "").strip() or "N/A"
        goods_origin = (attrs.get("goods_origin") or "").strip() or "N/A"

        goods_w = float(attrs.get("goods_w") or 0)
        goods_d = float(attrs.get("goods_d") or 0)
        goods_h = float(attrs.get("goods_h") or 0)

        # 自动补齐关联字典项（与 GreaterWMS GoodlistfileAddViewSet 保持一致）
        for supplier_name in goods_suppliers:
            if not Supplier.objects.filter(supplier_name=supplier_name, is_delete=False).exists():
                Supplier.objects.create(
                    supplier_name=supplier_name,
                    supplier_city="待完善",
                    supplier_address="待完善",
                    supplier_contact="待完善",
                    supplier_manager="待完善",
                    supplier_level=1,
                )
        if not GoodsUnit.objects.filter(goods_unit=goods_unit, is_delete=False).exists():
            GoodsUnit.objects.create(goods_unit=goods_unit)
        if not GoodsClass.objects.filter(goods_class=goods_class, is_delete=False).exists():
            GoodsClass.objects.create(goods_class=goods_class)
        if not GoodsBrand.objects.filter(goods_brand=goods_brand, is_delete=False).exists():
            GoodsBrand.objects.create(goods_brand=goods_brand)
        if goods_color and not GoodsColor.objects.filter(goods_color=goods_color, is_delete=False).exists():
            GoodsColor.objects.create(goods_color=goods_color)
        if goods_shape and not GoodsShape.objects.filter(goods_shape=goods_shape, is_delete=False).exists():
            GoodsShape.objects.create(goods_shape=goods_shape)
        if not GoodsSpecs.objects.filter(goods_specs=goods_specs, is_delete=False).exists():
            GoodsSpecs.objects.create(goods_specs=goods_specs)
        if not GoodsOrigin.objects.filter(goods_origin=goods_origin, is_delete=False).exists():
            GoodsOrigin.objects.create(goods_origin=goods_origin)

        attrs["goods_code"] = goods_code
        attrs["spu"] = spu
        attrs["goods_desc"] = goods_desc
        attrs["goods_supplier"] = goods_supplier
        attrs["goods_suppliers"] = goods_suppliers
        attrs["goods_unit"] = goods_unit
        attrs["goods_class"] = goods_class
        attrs["goods_brand"] = goods_brand
        attrs["goods_color"] = goods_color
        attrs["goods_shape"] = goods_shape
        attrs["goods_specs"] = goods_specs
        attrs["goods_origin"] = goods_origin
        attrs["goods_barcode"] = str(attrs.get("goods_barcode") or "").strip()
        attrs["unit_volume"] = round((goods_w * goods_d * goods_h) / 1000000000, 4)
        attrs["bar_code"] = generate_bar_code(goods_code)
        return attrs

    class Meta:
        model = Goods
        fields = "__all__"
        read_only_fields = ["id"]
