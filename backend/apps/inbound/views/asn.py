# -*- coding: utf-8 -*-

"""
@Remark: 收货管理（到货通知书 ASN、到货/卸货/分拣/上架/短少/多到货/收货明细）视图集
"""
from django.db import transaction
from django.utils import timezone
from rest_framework.decorators import action

from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import Goods, Supplier
from apps.goods.views.serializers import generate_bar_code
from apps.inbound.models import AsnDetail, AsnList, AsnPutawayRecord
from apps.inbound.views.filters import AsnDetailFilterSet, AsnListFilterSet
from apps.inbound.views.options import get_bin_stored_goods_map
from apps.inbound.views.serializers import AsnDetailSerializer, AsnListSerializer
from apps.stock.services import record_putaway_to_stock, sync_multiple_goods_stock
from apps.warehouse.models import BinSet, Warehouse
from utils.jsonResponse import DetailResponse, ErrorResponse


def _get_operator_name(request) -> str:
    user = getattr(request, "user", None)
    if user and getattr(user, "is_authenticated", False):
        return getattr(user, "name", "") or getattr(user, "username", "") or "系统"
    return "系统"


def _generate_asn_code() -> str:
    """生成到货通知书单号：ASN{YYYYMMDD}{序号}"""
    order_day = timezone.now().strftime("%Y%m%d")
    prefix = f"ASN{order_day}"
    last_obj = (
        AsnList.objects.filter(asn_code__startswith=prefix)
        .order_by("-asn_code")
        .first()
    )
    if last_obj and last_obj.asn_code[len(prefix):].isdigit():
        seq = int(last_obj.asn_code[len(prefix):]) + 1
    else:
        seq = 1
    return f"{prefix}{seq}"


def _parse_and_build_asn_items(raw_items, asn_code: str, supplier_name: str, creater: str):
    """校验并合并明细行（相同 goods_code 自动合并数量），计算重量/体积/成本"""
    if not isinstance(raw_items, list) or len(raw_items) == 0:
        raise ValueError("请至少添加一条商品明细")

    merged_qty_map = {}
    merged_image_map = {}
    ordered_codes = []
    for idx, item in enumerate(raw_items, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"第 {idx} 行商品数据格式不正确")
        code = str(item.get("goods_code") or "").strip()
        if not code:
            raise ValueError(f"第 {idx} 行请选择商品编码")
        try:
            qty = int(item.get("goods_qty") or 0)
        except (TypeError, ValueError):
            raise ValueError(f"商品 {code} 的数量必须为正整数")
        if qty <= 0:
            raise ValueError(f"商品 {code} 的数量必须大于 0")
        if code not in merged_qty_map:
            merged_qty_map[code] = 0
            ordered_codes.append(code)
        merged_qty_map[code] += qty
        item_image = str(item.get("goods_image") or "").strip()
        if item_image and not merged_image_map.get(code):
            merged_image_map[code] = item_image

    goods_map = {
        g.goods_code: g
        for g in Goods.objects.filter(goods_code__in=ordered_codes, is_delete=False)
    }
    missing = [code for code in ordered_codes if code not in goods_map]
    if missing:
        raise ValueError(f"商品编码不存在：{', '.join(missing)}")

    detail_objs = []
    total_weight = 0.0
    total_volume = 0.0
    total_cost = 0.0

    for code in ordered_codes:
        g = goods_map[code]
        qty = merged_qty_map[code]
        w = round((g.goods_weight or 0) * qty / 1000, 4)
        v = round((g.unit_volume or 0) * qty, 4)
        c = round((g.goods_cost or 0) * qty, 2)
        total_weight = round(total_weight + w, 4)
        total_volume = round(total_volume + v, 4)
        total_cost = round(total_cost + c, 2)
        fallback_image = str(g.goods_image or "").strip()
        if not fallback_image and isinstance(g.goods_images, list) and g.goods_images:
            fallback_image = str(g.goods_images[0] or "").strip()
        goods_image = merged_image_map.get(code) or fallback_image
        detail_objs.append(
            AsnDetail(
                asn_code=asn_code,
                asn_status=1,
                supplier=supplier_name,
                goods_code=code,
                goods_desc=g.goods_desc or "",
                goods_image=goods_image,
                goods_qty=qty,
                goods_weight=w,
                goods_volume=v,
                goods_cost=c,
                creater=creater,
            )
        )

    return detail_objs, total_weight, total_volume, total_cost


class AsnListViewSet(CustomModelViewSet):
    """
    到货通知书主表接口（继承 apps.custom_model_viewset.CustomModelViewSet）
    list: 查询到货通知书列表
    create: 新增到货通知书（支持多产品明细）
    update: 编辑到货通知书（仅待到货状态可编辑）
    destroy: 删除到货通知书（仅待到货状态可删除，支持批量删除）
    view_print: 查看到货通知书详情与打印数据
    preload: 确认已经到货 (1 -> 2)
    presort: 确认卸货完成 (2 -> 3)
    sorted: 确认分拣完成 (3 -> 4/5)
    """
    queryset = AsnList.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime")
    serializer_class = AsnListSerializer
    create_serializer_class = AsnListSerializer
    update_serializer_class = AsnListSerializer
    filterset_class = AsnListFilterSet
    search_fields = ["asn_code", "supplier", "creater", "bar_code"]
    export_field_dict = {
        "asn_code": "到货通知书单号",
        "asn_status_label": "到货通知书状态",
        "total_weight": "总重量(kg)",
        "total_volume": "总体积(m³)",
        "total_cost": "总成本",
        "supplier": "供应商",
        "creater": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }

    def create(self, request, *args, **kwargs):
        data = request.data
        supplier_name = str(data.get("supplier") or "").strip()
        if not supplier_name:
            return ErrorResponse(msg="请选择供应商")
        if not Supplier.objects.filter(supplier_name=supplier_name, is_delete=False).exists():
            return ErrorResponse(msg=f"供应商不存在：{supplier_name}")

        custom_asn = str(data.get("asn_code") or "").strip()
        asn_code = custom_asn or _generate_asn_code()
        if AsnList.objects.filter(asn_code=asn_code, is_delete=False).exists():
            return ErrorResponse(msg=f"到货通知书单号已存在：{asn_code}")

        creater = _get_operator_name(request)
        try:
            detail_objs, total_weight, total_volume, total_cost = _parse_and_build_asn_items(
                data.get("items"), asn_code, supplier_name, creater
            )
        except ValueError as exc:
            return ErrorResponse(msg=str(exc))

        with transaction.atomic():
            asn_obj = AsnList.objects.create(
                asn_code=asn_code,
                asn_status=1,
                total_weight=total_weight,
                total_volume=total_volume,
                total_cost=total_cost,
                supplier=supplier_name,
                creater=creater,
                bar_code=generate_bar_code(asn_code),
                creator=request.user if getattr(request.user, "is_authenticated", False) else None,
            )
            for detail in detail_objs:
                detail.creator = asn_obj.creator
            AsnDetail.objects.bulk_create(detail_objs)
            sync_multiple_goods_stock(
                [d.goods_code for d in detail_objs],
                creater=creater,
                user=request.user,
            )

        serializer = self.get_serializer(asn_obj)
        return DetailResponse(data=serializer.data, msg="新增成功")

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.asn_status != 1:
            return ErrorResponse(msg="仅待到货状态的到货通知书允许编辑")

        data = request.data
        supplier_name = str(data.get("supplier") or instance.supplier).strip()
        if not supplier_name:
            return ErrorResponse(msg="请选择供应商")
        if not Supplier.objects.filter(supplier_name=supplier_name, is_delete=False).exists():
            return ErrorResponse(msg=f"供应商不存在：{supplier_name}")

        creater = _get_operator_name(request)
        try:
            detail_objs, total_weight, total_volume, total_cost = _parse_and_build_asn_items(
                data.get("items"), instance.asn_code, supplier_name, creater
            )
        except ValueError as exc:
            return ErrorResponse(msg=str(exc))

        with transaction.atomic():
            old_codes = list(
                AsnDetail.objects.filter(asn_code=instance.asn_code, is_delete=False).values_list("goods_code", flat=True)
            )
            AsnDetail.objects.filter(asn_code=instance.asn_code, is_delete=False).update(is_delete=True)
            for detail in detail_objs:
                detail.creator = request.user if getattr(request.user, "is_authenticated", False) else None
            AsnDetail.objects.bulk_create(detail_objs)

            instance.supplier = supplier_name
            instance.total_weight = total_weight
            instance.total_volume = total_volume
            instance.total_cost = total_cost
            instance.save()
            sync_multiple_goods_stock(
                old_codes + [d.goods_code for d in detail_objs],
                creater=creater,
                user=request.user,
            )

        serializer = self.get_serializer(instance)
        return DetailResponse(data=serializer.data, msg="修改成功")

    def destroy(self, request, *args, **kwargs):
        instance_qs = self.get_object_list()
        if instance_qs.exclude(asn_status=1).exists():
            return ErrorResponse(msg="仅待到货状态的到货通知书允许删除")
        asn_codes = list(instance_qs.values_list("asn_code", flat=True))
        affected_codes = list(
            AsnDetail.objects.filter(asn_code__in=asn_codes, is_delete=False).values_list("goods_code", flat=True)
        )
        with transaction.atomic():
            instance_qs.update(is_delete=True)
            AsnDetail.objects.filter(asn_code__in=asn_codes, is_delete=False).update(is_delete=True)
            sync_multiple_goods_stock(
                affected_codes,
                creater=_get_operator_name(request),
                user=request.user,
            )
        return DetailResponse(data=[], msg="删除成功")

    @action(detail=True, methods=["get"])
    def view_print(self, request, pk=None):
        """查看到货通知书详情与打印数据"""
        instance = self.get_object()
        details = AsnDetail.objects.filter(asn_code=instance.asn_code, is_delete=False).order_by("create_datetime", "id")
        supplier_obj = Supplier.objects.filter(supplier_name=instance.supplier, is_delete=False).first()
        warehouse_obj = Warehouse.objects.filter(is_delete=False).order_by("-is_published", "-create_datetime").first()

        return DetailResponse(
            data={
                "asn": AsnListSerializer(instance).data,
                "asn_detail": AsnDetailSerializer(details, many=True).data,
                "supplier_detail": {
                    "supplier_name": supplier_obj.supplier_name if supplier_obj else instance.supplier,
                    "supplier_city": supplier_obj.supplier_city if supplier_obj else "",
                    "supplier_address": supplier_obj.supplier_address if supplier_obj else "",
                    "supplier_contact": supplier_obj.supplier_contact if supplier_obj else "",
                },
                "warehouse_detail": {
                    "warehouse_name": warehouse_obj.warehouse_name if warehouse_obj else "",
                    "warehouse_city": warehouse_obj.warehouse_city if warehouse_obj else "",
                    "warehouse_address": warehouse_obj.warehouse_address if warehouse_obj else "",
                    "warehouse_contact": warehouse_obj.warehouse_contact if warehouse_obj else "",
                },
            },
            msg="获取成功",
        )

    @action(detail=True, methods=["post"])
    def preload(self, request, pk=None):
        """确认已经到货（1 -> 2）"""
        instance = self.get_object()
        if instance.asn_status != 1:
            return ErrorResponse(msg="当前到货通知书状态不是待到货")
        detail_qs = AsnDetail.objects.filter(asn_code=instance.asn_code, asn_status=1, is_delete=False)
        if not detail_qs.exists():
            return ErrorResponse(msg="请先录入到货通知书商品明细")
        affected_codes = list(detail_qs.values_list("goods_code", flat=True))
        with transaction.atomic():
            instance.asn_status = 2
            instance.save()
            detail_qs.update(asn_status=2)
            sync_multiple_goods_stock(
                affected_codes,
                creater=_get_operator_name(request),
                user=request.user,
            )
        return DetailResponse(data=self.get_serializer(instance).data, msg="确认到货成功")

    @action(detail=True, methods=["post"])
    def presort(self, request, pk=None):
        """确认卸货完成（2 -> 3）"""
        instance = self.get_object()
        if instance.asn_status != 2:
            return ErrorResponse(msg="当前到货通知书状态不是待卸货")
        detail_qs = AsnDetail.objects.filter(asn_code=instance.asn_code, asn_status=2, is_delete=False)
        affected_codes = list(detail_qs.values_list("goods_code", flat=True))
        with transaction.atomic():
            instance.asn_status = 3
            instance.save()
            detail_qs.update(asn_status=3)
            sync_multiple_goods_stock(
                affected_codes,
                creater=_get_operator_name(request),
                user=request.user,
            )
        return DetailResponse(data=self.get_serializer(instance).data, msg="确认卸货完成")

    @action(detail=True, methods=["post"])
    def sorted(self, request, pk=None):
        """确认分拣完成（3 -> 4/5），计算短少与多到货"""
        instance = self.get_object()
        if instance.asn_status != 3:
            return ErrorResponse(msg="当前到货通知书状态不是待分拣")

        goods_data = request.data.get("goodsData")
        if not isinstance(goods_data, list) or len(goods_data) == 0:
            return ErrorResponse(msg="请提交分拣商品明细")

        actual_map = {}
        for row in goods_data:
            code = str(row.get("goods_code") or "").strip()
            if not code:
                return ErrorResponse(msg="商品编码不能为空")
            try:
                actual_qty = int(row.get("goods_actual_qty"))
            except (TypeError, ValueError):
                return ErrorResponse(msg=f"商品 {code} 的实际到货数量必须为整数")
            if actual_qty < 0:
                return ErrorResponse(msg=f"商品 {code} 的实际到货数量不能小于 0")
            actual_map[code] = actual_qty

        details = list(AsnDetail.objects.filter(asn_code=instance.asn_code, asn_status=3, is_delete=False))
        if not details:
            return ErrorResponse(msg="未找到待分拣的商品明细")

        goods_cost_map = {
            g.goods_code: float(g.goods_cost or 0)
            for g in Goods.objects.filter(goods_code__in=[d.goods_code for d in details], is_delete=False)
        }

        with transaction.atomic():
            total_cost = 0.0
            has_pending_putaway = False
            for detail in details:
                if detail.goods_code not in actual_map:
                    return ErrorResponse(msg=f"缺少商品 {detail.goods_code} 的实际到货数量")
                actual_qty = actual_map[detail.goods_code]
                unit_cost = goods_cost_map.get(detail.goods_code, 0.0)
                diff = detail.goods_qty - actual_qty

                detail.goods_actual_qty = actual_qty
                if actual_qty == 0:
                    detail.goods_shortage_qty = detail.goods_qty
                    detail.goods_more_qty = 0
                    detail.goods_cost = 0.0
                    detail.asn_status = 5
                else:
                    if diff > 0:
                        detail.goods_shortage_qty = diff
                        detail.goods_more_qty = 0
                    elif diff < 0:
                        detail.goods_shortage_qty = 0
                        detail.goods_more_qty = abs(diff)
                    else:
                        detail.goods_shortage_qty = 0
                        detail.goods_more_qty = 0
                    detail.goods_cost = round(unit_cost * actual_qty, 2)
                    detail.asn_status = 4
                    has_pending_putaway = True

                total_cost = round(total_cost + detail.goods_cost, 2)
                detail.save()

            instance.total_cost = total_cost
            instance.asn_status = 4 if has_pending_putaway else 5
            instance.save()
            sync_multiple_goods_stock(
                [d.goods_code for d in details],
                creater=_get_operator_name(request),
                user=request.user,
            )

        return DetailResponse(data=self.get_serializer(instance).data, msg="确认分拣完成")


class AsnDetailViewSet(CustomModelViewSet):
    """
    到货通知书明细接口（继承 apps.custom_model_viewset.CustomModelViewSet）
    用于待到货、待卸货、待分拣、已分拣、来货短少、多到货、收货明细及上架操作
    """
    queryset = AsnDetail.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime")
    serializer_class = AsnDetailSerializer
    create_serializer_class = AsnDetailSerializer
    update_serializer_class = AsnDetailSerializer
    filterset_class = AsnDetailFilterSet
    search_fields = ["asn_code", "goods_code", "goods_desc", "supplier", "creater"]
    export_field_dict = {
        "asn_code": "到货通知书单号",
        "asn_status_label": "到货通知书状态",
        "goods_code": "商品编码",
        "goods_desc": "商品描述",
        "goods_image": "商品主图",
        "goods_qty": "到货通知书数量",
        "goods_actual_qty": "实际到货数量",
        "sorted_qty": "已入库数量",
        "goods_shortage_qty": "到货短少数量",
        "goods_more_qty": "多到货数量",
        "goods_damage_qty": "到货破损数量",
        "goods_weight": "商品重量(kg)",
        "goods_volume": "商品体积(m³)",
        "goods_cost": "商品成本",
        "supplier": "供应商",
        "creater": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }

    @action(detail=True, methods=["post"])
    def movetobin(self, request, pk=None):
        """已分拣商品上架移入库位"""
        detail = self.get_object()
        if detail.asn_status != 4:
            return ErrorResponse(msg="仅已分拣状态的商品可以上架")

        bin_name = str(request.data.get("bin_name") or "").strip()
        if not bin_name:
            return ErrorResponse(msg="请选择上架库位")

        bin_obj = BinSet.objects.filter(bin_name=bin_name, is_delete=False).first()
        if not bin_obj:
            return ErrorResponse(msg=f"库位不存在：{bin_name}")

        try:
            qty = int(request.data.get("qty") or 0)
        except (TypeError, ValueError):
            return ErrorResponse(msg="上架数量必须为正整数")
        if qty <= 0:
            return ErrorResponse(msg="上架数量必须大于 0")

        remaining = detail.goods_actual_qty - detail.sorted_qty - qty
        if remaining < 0:
            return ErrorResponse(msg="上架数量不能超过待上架数量")

        raw_confirm = request.data.get("confirm_merge", False)
        confirm_merge = (
            raw_confirm
            if isinstance(raw_confirm, bool)
            else str(raw_confirm).strip().lower() in ("true", "1", "yes")
        )
        stored_goods = get_bin_stored_goods_map(bin_obj.bin_name).get(bin_obj.bin_name, [])
        other_goods = [item for item in stored_goods if item["goods_code"] != detail.goods_code]
        if other_goods and not confirm_merge:
            goods_summary = "、".join(
                f"{item['goods_code']}({item['total_qty']})" for item in other_goods
            )
            return ErrorResponse(
                code=4009,
                data={
                    "require_confirm": True,
                    "bin_name": bin_obj.bin_name,
                    "current_goods_code": detail.goods_code,
                    "existing_goods": other_goods,
                },
                msg=f"库位 {bin_obj.bin_name} 中已存在其他商品：{goods_summary}，是否将当前商品并入该库位？",
            )

        creater = _get_operator_name(request)
        with transaction.atomic():
            detail.sorted_qty += qty
            prop_lower = (bin_obj.bin_property or "").lower()
            if "damage" in prop_lower or "破损" in prop_lower or "残次" in prop_lower:
                detail.goods_damage_qty += qty
            if remaining == 0:
                detail.asn_status = 5
            detail.save()

            AsnPutawayRecord.objects.create(
                asn_code=detail.asn_code,
                asn_detail_id=str(detail.id),
                goods_code=detail.goods_code,
                goods_desc=detail.goods_desc,
                goods_image=detail.goods_image,
                bin_name=bin_obj.bin_name,
                bin_size=bin_obj.bin_size,
                bin_property=bin_obj.bin_property,
                qty=qty,
                creater=creater,
                creator=request.user if getattr(request.user, "is_authenticated", False) else None,
            )

            if bin_obj.empty_label:
                bin_obj.empty_label = False
                bin_obj.save(update_fields=["empty_label", "update_datetime"])

            record_putaway_to_stock(
                asn_code=detail.asn_code,
                goods_code=detail.goods_code,
                goods_desc=detail.goods_desc,
                bin_obj=bin_obj,
                qty=qty,
                creater=creater,
                user=request.user,
            )

            if remaining == 0:
                has_other_sorting = AsnDetail.objects.filter(
                    asn_code=detail.asn_code,
                    asn_status=4,
                    is_delete=False,
                ).exists()
                if not has_other_sorting:
                    AsnList.objects.filter(asn_code=detail.asn_code, is_delete=False).update(asn_status=5)

        return DetailResponse(data=self.get_serializer(detail).data, msg="上架成功")
