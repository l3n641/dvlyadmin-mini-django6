# -*- coding: utf-8 -*-

"""
@Remark: 发货管理（发货单 DN、预发货单/新发货单/欠货订单/待拣货/已拣货/拣货单明细/已发货/签收回单）视图集
"""
from collections import defaultdict
from django.db import transaction
from django.utils import timezone
from rest_framework.decorators import action

from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import Goods
from apps.goods.views.serializers import generate_bar_code
from apps.outbound.models import Customer, DispatchList, DnDetail, DnList, Driver, PickingList, WavePick
from apps.outbound.views.filters import (
    DnDetailFilterSet,
    DnListFilterSet,
    PickingListFilterSet,
    WavePickFilterSet,
)
from apps.outbound.views.serializers import (
    CustomerSerializer,
    DispatchListSerializer,
    DnDetailSerializer,
    DnListSerializer,
    DriverSerializer,
    PickingListSerializer,
    WavePickSerializer,
)
from apps.stock.models import QtyRecorder, StockBin
from apps.stock.services import (
    get_bin_property_bucket,
    refresh_bin_empty_label,
    sync_multiple_goods_stock,
    upsert_daily_cyclecount,
)
from apps.warehouse.models import Warehouse
from utils.jsonResponse import DetailResponse, ErrorResponse


def _get_operator_name(request) -> str:
    user = getattr(request, "user", None)
    if user and getattr(user, "is_authenticated", False):
        return getattr(user, "name", "") or getattr(user, "username", "") or "系统"
    return "系统"


def _get_auth_user(request):
    user = getattr(request, "user", None)
    if user and getattr(user, "is_authenticated", False):
        return user
    return None


def _generate_dn_code() -> str:
    """生成发货单号：DN{YYYYMMDD}{序号}"""
    order_day = timezone.now().strftime("%Y%m%d")
    prefix = f"DN{order_day}"
    existing_codes = list(
        DnList.objects.filter(dn_code__startswith=prefix).values_list("dn_code", flat=True)
    )
    max_seq = 0
    for code in existing_codes:
        suffix = code[len(prefix):]
        if suffix.isdigit():
            max_seq = max(max_seq, int(suffix))
    return f"{prefix}{max_seq + 1}"


def _generate_wave_code() -> str:
    """生成波次单号：WV{YYYYMMDD}{序号}"""
    order_day = timezone.now().strftime("%Y%m%d")
    prefix = f"WV{order_day}"
    existing_codes = list(
        WavePick.objects.filter(wave_code__startswith=prefix).values_list("wave_code", flat=True)
    )
    max_seq = 0
    for code in existing_codes:
        suffix = code[len(prefix):]
        if suffix.isdigit():
            max_seq = max(max_seq, int(suffix))
    return f"{prefix}{max_seq + 1}"


def _sync_wave_status_if_needed(wave_code: str) -> None:
    """当波次内的某张发货单通过单笔拣货完成时，检查并同步波次整体完成状态"""
    if not wave_code:
        return
    wave_obj = WavePick.objects.filter(wave_code=wave_code, is_delete=False).first()
    if not wave_obj or wave_obj.wave_status != 1:
        return
    picks = list(PickingList.objects.filter(wave_code=wave_code, is_delete=False))
    if not picks:
        return
    total_picked = sum(int(p.picked_qty or 0) for p in picks)
    all_done = all(p.picking_status == 1 for p in picks)
    wave_obj.total_picked_qty = total_picked
    if all_done:
        wave_obj.wave_status = 2
    wave_obj.save(update_fields=["total_picked_qty", "wave_status", "update_datetime"])


def _ensure_customer_exists(customer_name: str, creater: str, user=None) -> Customer:
    obj = Customer.objects.filter(customer_name=customer_name, is_delete=False).first()
    if obj:
        return obj
    return Customer.objects.create(
        customer_name=customer_name,
        customer_city="",
        customer_address="",
        customer_contact="",
        customer_manager=creater,
        customer_level=1,
        creater=creater,
        creator=user,
    )


def _ensure_driver_exists(driver_name: str, creater: str, user=None) -> Driver:
    obj = Driver.objects.filter(driver_name=driver_name, is_delete=False).first()
    if obj:
        return obj
    return Driver.objects.create(
        driver_name=driver_name,
        license_plate="",
        contact="",
        creater=creater,
        creator=user,
    )


def _get_goods_unit_price(goods_obj: Goods) -> float:
    price = float(goods_obj.goods_price or 0)
    if price > 0:
        return price
    return float(goods_obj.goods_cost or 0)


def _parse_and_build_dn_items(raw_items, dn_code: str, customer_name: str, creater: str):
    """校验并合并发货单明细行（相同 goods_code 自动合并数量），计算重量/体积/金额"""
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
        unit_price = _get_goods_unit_price(g)
        c = round(unit_price * qty, 2)
        total_weight = round(total_weight + w, 4)
        total_volume = round(total_volume + v, 4)
        total_cost = round(total_cost + c, 2)
        fallback_image = str(g.goods_image or "").strip()
        if not fallback_image and isinstance(g.goods_images, list) and g.goods_images:
            fallback_image = str(g.goods_images[0] or "").strip()
        goods_image = merged_image_map.get(code) or fallback_image
        detail_objs.append(
            DnDetail(
                dn_code=dn_code,
                dn_status=1,
                customer=customer_name,
                goods_code=code,
                goods_desc=g.goods_desc or "",
                goods_image=goods_image,
                goods_qty=qty,
                goods_weight=w,
                goods_volume=v,
                goods_cost=c,
                creater=creater,
                back_order_label=False,
            )
        )

    return detail_objs, total_weight, total_volume, total_cost


def _release_single_dn(dn_obj: DnList, creater: str, user=None) -> dict:
    """
    释放单笔新发货单（dn_status=2 -> 3），生成拣货单 PickingList；
    库存不足部分参考 GreaterWMS 自动拆分为欠货订单（back_order_label=True, dn_status=2）。
    """
    details = list(
        DnDetail.objects.select_for_update()
        .filter(dn_code=dn_obj.dn_code, dn_status=2, is_delete=False)
        .order_by("create_datetime", "id")
    )
    if not details:
        return {
            "released": False,
            "picked_count": 0,
            "back_order_dn_code": None,
            "affected_codes": [],
        }

    goods_codes = [d.goods_code for d in details]
    goods_map = {
        g.goods_code: g
        for g in Goods.objects.filter(goods_code__in=goods_codes, is_delete=False)
    }

    picking_list: list[PickingList] = []
    back_order_details: list[DnDetail] = []
    zero_stock_details: list[DnDetail] = []

    for detail in details:
        g = goods_map.get(detail.goods_code)
        unit_weight_kg = ((g.goods_weight or 0) / 1000.0) if g else (
            (detail.goods_weight / detail.goods_qty) if detail.goods_qty else 0.0
        )
        unit_volume = (g.unit_volume or 0.0) if g else (
            (detail.goods_volume / detail.goods_qty) if detail.goods_qty else 0.0
        )
        unit_price = _get_goods_unit_price(g) if g else (
            (detail.goods_cost / detail.goods_qty) if detail.goods_qty else 0.0
        )

        candidate_bins = list(
            StockBin.objects.select_for_update()
            .filter(goods_code=detail.goods_code, is_delete=False, goods_qty__gt=0)
            .order_by("create_datetime", "id")
        )
        normal_bins = [
            b for b in candidate_bins if get_bin_property_bucket(b.bin_property) == "can_order_stock"
        ]
        can_pick_qty = sum(
            max(0, int(b.goods_qty or 0) - int(b.pick_qty or 0)) for b in normal_bins
        )
        need_qty = int(detail.goods_qty or 0)

        if can_pick_qty > 0 and need_qty > 0:
            target_pick = min(need_qty, can_pick_qty)
            allocated = 0
            for b in normal_bins:
                bin_avail = max(0, int(b.goods_qty or 0) - int(b.pick_qty or 0))
                if bin_avail <= 0:
                    continue
                take = min(target_pick - allocated, bin_avail)
                if take <= 0:
                    break
                b.pick_qty = int(b.pick_qty or 0) + take
                if not b.t_code:
                    b.t_code = str(b.id)
                b.save(update_fields=["pick_qty", "t_code", "update_datetime"])

                picking_list.append(
                    PickingList(
                        dn_code=dn_obj.dn_code,
                        bin_name=b.bin_name,
                        goods_code=b.goods_code,
                        goods_desc=detail.goods_desc or b.goods_desc or "",
                        picking_status=0,
                        pick_qty=take,
                        picked_qty=0,
                        creater=creater,
                        t_code=b.t_code,
                        creator=user,
                    )
                )
                allocated += take
                if allocated >= target_pick:
                    break

            if need_qty > allocated:
                back_qty = need_qty - allocated
                detail.goods_qty = allocated
                detail.pick_qty = allocated
                detail.dn_status = 3
                detail.goods_weight = round(unit_weight_kg * allocated, 4)
                detail.goods_volume = round(unit_volume * allocated, 4)
                detail.goods_cost = round(unit_price * allocated, 2)
                detail.save()

                back_order_details.append(
                    DnDetail(
                        dn_code="",  # 稍后统一填充 back_order_dn_code
                        dn_status=2,
                        customer=dn_obj.customer,
                        goods_code=detail.goods_code,
                        goods_desc=detail.goods_desc,
                        goods_image=detail.goods_image,
                        goods_qty=back_qty,
                        goods_weight=round(unit_weight_kg * back_qty, 4),
                        goods_volume=round(unit_volume * back_qty, 4),
                        goods_cost=round(unit_price * back_qty, 2),
                        creater=creater,
                        back_order_label=True,
                        creator=user,
                    )
                )
            else:
                detail.pick_qty = allocated
                detail.dn_status = 3
                detail.save(update_fields=["pick_qty", "dn_status", "update_datetime"])
        else:
            zero_stock_details.append(detail)
            back_order_details.append(
                DnDetail(
                    dn_code="",
                    dn_status=2,
                    customer=dn_obj.customer,
                    goods_code=detail.goods_code,
                    goods_desc=detail.goods_desc,
                    goods_image=detail.goods_image,
                    goods_qty=need_qty,
                    goods_weight=detail.goods_weight,
                    goods_volume=detail.goods_volume,
                    goods_cost=detail.goods_cost,
                    creater=creater,
                    back_order_label=True,
                    creator=user,
                )
            )

    back_order_dn_code = None

    if len(picking_list) > 0:
        for zd in zero_stock_details:
            zd.is_delete = True
            zd.save(update_fields=["is_delete", "update_datetime"])

        PickingList.objects.bulk_create(picking_list)

        active_pick_details = DnDetail.objects.filter(
            dn_code=dn_obj.dn_code, dn_status=3, is_delete=False
        )
        dn_obj.total_weight = round(sum(float(d.goods_weight or 0) for d in active_pick_details), 4)
        dn_obj.total_volume = round(sum(float(d.goods_volume or 0) for d in active_pick_details), 4)
        dn_obj.total_cost = round(sum(float(d.goods_cost or 0) for d in active_pick_details), 2)
        dn_obj.dn_status = 3
        dn_obj.save()

        if len(back_order_details) > 0:
            back_order_dn_code = _generate_dn_code()
            bo_weight = round(sum(float(d.goods_weight or 0) for d in back_order_details), 4)
            bo_volume = round(sum(float(d.goods_volume or 0) for d in back_order_details), 4)
            bo_cost = round(sum(float(d.goods_cost or 0) for d in back_order_details), 2)
            for bd in back_order_details:
                bd.dn_code = back_order_dn_code
            DnList.objects.create(
                dn_code=back_order_dn_code,
                dn_status=2,
                total_weight=bo_weight,
                total_volume=bo_volume,
                total_cost=bo_cost,
                customer=dn_obj.customer,
                creater=creater,
                bar_code=generate_bar_code(back_order_dn_code),
                back_order_label=True,
                transportation_fee=dn_obj.transportation_fee or {},
                creator=user,
            )
            DnDetail.objects.bulk_create(back_order_details)
    else:
        # 整单无可用库存：若原本不是欠货单，则按 GreaterWMS 转为欠货订单
        if not dn_obj.back_order_label and len(back_order_details) > 0:
            for zd in zero_stock_details:
                zd.is_delete = True
                zd.save(update_fields=["is_delete", "update_datetime"])

            back_order_dn_code = _generate_dn_code()
            for bd in back_order_details:
                bd.dn_code = back_order_dn_code
            DnList.objects.create(
                dn_code=back_order_dn_code,
                dn_status=2,
                total_weight=dn_obj.total_weight,
                total_volume=dn_obj.total_volume,
                total_cost=dn_obj.total_cost,
                customer=dn_obj.customer,
                creater=creater,
                bar_code=generate_bar_code(back_order_dn_code),
                back_order_label=True,
                transportation_fee=dn_obj.transportation_fee or {},
                creator=user,
            )
            DnDetail.objects.bulk_create(back_order_details)
            dn_obj.is_delete = True
            dn_obj.dn_status = 3
            dn_obj.save(update_fields=["is_delete", "dn_status", "update_datetime"])

    return {
        "released": len(picking_list) > 0,
        "picked_count": len(picking_list),
        "back_order_dn_code": back_order_dn_code,
        "affected_codes": goods_codes,
    }


class DnListViewSet(CustomModelViewSet):
    """
    发货单主表接口（继承 apps.custom_model_viewset.CustomModelViewSet）
    list: 查询发货单列表
    create: 新增发货单（支持多产品明细）
    update: 编辑发货单（仅预发货单状态可编辑）
    destroy: 删除发货单（仅预发货单状态可删除，支持批量删除）
    view_print: 查看发货单详情与打印数据
    neworder: 确认订单 (1 -> 2)
    orderrelease_all: 全部生成拣货单 (所有状态2订单 -> 3 / 欠货单)
    orderrelease_detail: 单笔生成拣货单 (2 -> 3 / 欠货单)
    pickinglist: 获取拣货单打印及待拣货明细
    picked: 确认拣货完成 (3 -> 4)
    dispatch: 装车发货 (4 -> 5)
    pod: 签收回单 (5 -> 6)
    """
    queryset = DnList.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime", "-id")
    serializer_class = DnListSerializer
    create_serializer_class = DnListSerializer
    update_serializer_class = DnListSerializer
    filterset_class = DnListFilterSet
    search_fields = ["dn_code", "customer", "creater", "bar_code"]
    export_field_dict = {
        "dn_code": "发货单号",
        "dn_status_label": "发货单状态",
        "total_weight": "总重量(kg)",
        "total_volume": "总体积(m³)",
        "total_cost": "总金额",
        "customer": "客户",
        "back_order_label_text": "是否欠货单",
        "creater": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }

    def create(self, request, *args, **kwargs):
        data = request.data
        customer_name = str(data.get("customer") or "").strip()
        if not customer_name:
            return ErrorResponse(msg="请选择客户")

        custom_dn = str(data.get("dn_code") or "").strip()
        dn_code = custom_dn or _generate_dn_code()
        if DnList.objects.filter(dn_code=dn_code, is_delete=False).exists():
            return ErrorResponse(msg=f"发货单号已存在：{dn_code}")

        creater = _get_operator_name(request)
        auth_user = _get_auth_user(request)
        try:
            detail_objs, total_weight, total_volume, total_cost = _parse_and_build_dn_items(
                data.get("items"), dn_code, customer_name, creater
            )
        except ValueError as exc:
            return ErrorResponse(msg=str(exc))

        with transaction.atomic():
            _ensure_customer_exists(customer_name, creater=creater, user=auth_user)
            dn_obj = DnList.objects.create(
                dn_code=dn_code,
                dn_status=1,
                total_weight=total_weight,
                total_volume=total_volume,
                total_cost=total_cost,
                customer=customer_name,
                creater=creater,
                bar_code=generate_bar_code(dn_code),
                back_order_label=False,
                creator=auth_user,
            )
            for detail in detail_objs:
                detail.creator = auth_user
            DnDetail.objects.bulk_create(detail_objs)
            sync_multiple_goods_stock(
                [d.goods_code for d in detail_objs],
                creater=creater,
                user=request.user,
            )

        serializer = self.get_serializer(dn_obj)
        return DetailResponse(data=serializer.data, msg="新增成功")

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.dn_status != 1:
            return ErrorResponse(msg="仅预发货单状态的发货单允许编辑")

        data = request.data
        customer_name = str(data.get("customer") or instance.customer).strip()
        if not customer_name:
            return ErrorResponse(msg="请选择客户")

        creater = _get_operator_name(request)
        auth_user = _get_auth_user(request)
        try:
            detail_objs, total_weight, total_volume, total_cost = _parse_and_build_dn_items(
                data.get("items"), instance.dn_code, customer_name, creater
            )
        except ValueError as exc:
            return ErrorResponse(msg=str(exc))

        with transaction.atomic():
            _ensure_customer_exists(customer_name, creater=creater, user=auth_user)
            old_codes = list(
                DnDetail.objects.filter(dn_code=instance.dn_code, is_delete=False).values_list("goods_code", flat=True)
            )
            DnDetail.objects.filter(dn_code=instance.dn_code, is_delete=False).update(is_delete=True)
            for detail in detail_objs:
                detail.creator = auth_user
            DnDetail.objects.bulk_create(detail_objs)

            instance.customer = customer_name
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
        if instance_qs.exclude(dn_status=1).exists():
            return ErrorResponse(msg="仅预发货单状态的发货单允许删除")
        dn_codes = list(instance_qs.values_list("dn_code", flat=True))
        affected_codes = list(
            DnDetail.objects.filter(dn_code__in=dn_codes, is_delete=False).values_list("goods_code", flat=True)
        )
        with transaction.atomic():
            instance_qs.update(is_delete=True)
            DnDetail.objects.filter(dn_code__in=dn_codes, is_delete=False).update(is_delete=True)
            sync_multiple_goods_stock(
                affected_codes,
                creater=_get_operator_name(request),
                user=request.user,
            )
        return DetailResponse(data=[], msg="删除成功")

    @action(detail=True, methods=["get"])
    def view_print(self, request, pk=None):
        """查看发货单详情与打印数据"""
        instance = self.get_object()
        details = DnDetail.objects.filter(dn_code=instance.dn_code, is_delete=False).order_by("create_datetime", "id")
        customer_obj = Customer.objects.filter(customer_name=instance.customer, is_delete=False).first()
        warehouse_obj = Warehouse.objects.filter(is_delete=False).order_by("-is_published", "-create_datetime").first()
        dispatch_obj = DispatchList.objects.filter(dn_code=instance.dn_code, is_delete=False).order_by("-create_datetime").first()
        picking_qs = PickingList.objects.filter(dn_code=instance.dn_code, is_delete=False).order_by("bin_name", "goods_code", "id")

        return DetailResponse(
            data={
                "dn": DnListSerializer(instance).data,
                "dn_detail": DnDetailSerializer(details, many=True).data,
                "picking_list": PickingListSerializer(picking_qs, many=True).data,
                "customer_detail": {
                    "customer_name": customer_obj.customer_name if customer_obj else instance.customer,
                    "customer_city": customer_obj.customer_city if customer_obj else "",
                    "customer_address": customer_obj.customer_address if customer_obj else "",
                    "customer_contact": customer_obj.customer_contact if customer_obj else "",
                    "customer_manager": customer_obj.customer_manager if customer_obj else "",
                },
                "warehouse_detail": {
                    "warehouse_name": warehouse_obj.warehouse_name if warehouse_obj else "",
                    "warehouse_city": warehouse_obj.warehouse_city if warehouse_obj else "",
                    "warehouse_address": warehouse_obj.warehouse_address if warehouse_obj else "",
                    "warehouse_contact": warehouse_obj.warehouse_contact if warehouse_obj else "",
                },
                "dispatch_detail": {
                    "driver_name": dispatch_obj.driver_name if dispatch_obj else "",
                    "contact": dispatch_obj.contact if dispatch_obj else "",
                    "create_datetime": dispatch_obj.create_datetime.strftime("%Y-%m-%d %H:%M:%S")
                    if dispatch_obj and dispatch_obj.create_datetime
                    else "",
                },
            },
            msg="获取成功",
        )

    @action(detail=True, methods=["post"])
    def neworder(self, request, pk=None):
        """确认订单（1 -> 2）"""
        instance = self.get_object()
        if instance.dn_status != 1:
            return ErrorResponse(msg="当前发货单状态不是预发货单")
        detail_qs = DnDetail.objects.filter(dn_code=instance.dn_code, dn_status=1, is_delete=False)
        if not detail_qs.exists():
            return ErrorResponse(msg="请先录入发货单商品明细")
        affected_codes = list(detail_qs.values_list("goods_code", flat=True))
        with transaction.atomic():
            instance.dn_status = 2
            instance.save(update_fields=["dn_status", "update_datetime"])
            detail_qs.update(dn_status=2)
            sync_multiple_goods_stock(
                affected_codes,
                creater=_get_operator_name(request),
                user=request.user,
            )
        return DetailResponse(data=self.get_serializer(instance).data, msg="确认订单成功")

    @action(detail=False, methods=["post"], url_path="orderrelease", url_name="orderrelease-all")
    def orderrelease_all(self, request):
        """全部生成拣货单（批量释放所有 dn_status=2 的新发货单）"""
        creater = _get_operator_name(request)
        auth_user = _get_auth_user(request)
        with transaction.atomic():
            pending_dns = list(
                DnList.objects.select_for_update()
                .filter(dn_status=2, is_delete=False)
                .order_by("create_datetime", "id")
            )
            if not pending_dns:
                return ErrorResponse(msg="当前没有待释放的新发货单")

            all_affected_codes = []
            released_count = 0
            backorder_codes = []
            for dn_obj in pending_dns:
                res = _release_single_dn(dn_obj, creater=creater, user=auth_user)
                all_affected_codes.extend(res["affected_codes"])
                if res["released"]:
                    released_count += 1
                if res["back_order_dn_code"]:
                    backorder_codes.append(res["back_order_dn_code"])

            sync_multiple_goods_stock(
                all_affected_codes,
                creater=creater,
                user=request.user,
            )

        msg = f"批量匹配订单完成：成功生成拣货单 {released_count} 单"
        if backorder_codes:
            msg += f"，生成欠货订单 {len(backorder_codes)} 单（{', '.join(backorder_codes)}）"
        return DetailResponse(
            data={
                "released_count": released_count,
                "back_order_codes": backorder_codes,
            },
            msg=msg,
        )

    @action(detail=True, methods=["post", "put"], url_path="orderrelease", url_name="orderrelease-detail")
    def orderrelease_detail(self, request, pk=None):
        """单笔发货单生成拣货单（2 -> 3 / 欠货订单）"""
        instance = self.get_object()
        if instance.dn_status != 2:
            return ErrorResponse(msg="当前发货单状态不是新发货单，无法生成拣货单")

        creater = _get_operator_name(request)
        auth_user = _get_auth_user(request)
        with transaction.atomic():
            locked_dn = DnList.objects.select_for_update().get(id=instance.id)
            res = _release_single_dn(locked_dn, creater=creater, user=auth_user)
            sync_multiple_goods_stock(
                res["affected_codes"],
                creater=creater,
                user=request.user,
            )

        locked_dn.refresh_from_db()
        if res["released"] and res["back_order_dn_code"]:
            msg = f"生成拣货单成功，不足部分已拆分为欠货订单 {res['back_order_dn_code']}"
        elif res["released"]:
            msg = "生成拣货单成功"
        elif res["back_order_dn_code"]:
            msg = f"当前无可用库位库存，已转为欠货订单 {res['back_order_dn_code']}"
        else:
            msg = "当前无可用库位库存，仍处于欠货待配状态"

        return DetailResponse(
            data={
                "dn": self.get_serializer(locked_dn).data,
                "released": res["released"],
                "back_order_dn_code": res["back_order_dn_code"],
            },
            msg=msg,
        )

    @action(detail=True, methods=["get"])
    def pickinglist(self, request, pk=None):
        """获取指定发货单的拣货单明细（用于打印拣货单及确认拣货弹窗）"""
        instance = self.get_object()
        if instance.dn_status < 3:
            return ErrorResponse(msg="当前发货单尚未生成拣货单")
        picking_qs = PickingList.objects.filter(dn_code=instance.dn_code, is_delete=False).order_by("bin_name", "goods_code", "id")
        return DetailResponse(
            data={
                "dn": DnListSerializer(instance).data,
                "picking_list": PickingListSerializer(picking_qs, many=True).data,
            },
            msg="获取成功",
        )

    @action(detail=True, methods=["post", "put"])
    def picked(self, request, pk=None):
        """确认拣货完成（3 -> 4）"""
        instance = self.get_object()
        if instance.dn_status != 3:
            return ErrorResponse(msg="当前发货单状态不是待拣货")

        raw_goods_data = request.data.get("goodsData")
        creater = _get_operator_name(request)
        auth_user = _get_auth_user(request)

        with transaction.atomic():
            pending_picks = list(
                PickingList.objects.select_for_update()
                .filter(dn_code=instance.dn_code, picking_status=0, is_delete=False)
                .order_by("id")
            )
            if not pending_picks:
                return ErrorResponse(msg="未找到待拣货的拣货单明细")

            input_by_id = {}
            input_by_key = {}
            if isinstance(raw_goods_data, list):
                for row in raw_goods_data:
                    if not isinstance(row, dict):
                        continue
                    raw_val = row.get("picked_qty") if row.get("picked_qty") is not None else row.get("pick_qty")
                    if raw_val is None:
                        continue
                    try:
                        qty_val = int(raw_val)
                    except (TypeError, ValueError):
                        return ErrorResponse(msg="拣货数量必须为整数")
                    row_id = str(row.get("id") or "").strip()
                    if row_id:
                        input_by_id[row_id] = qty_val
                    key = (
                        str(row.get("t_code") or "").strip(),
                        str(row.get("bin_name") or "").strip(),
                        str(row.get("goods_code") or "").strip(),
                    )
                    input_by_key[key] = qty_val
                    input_by_key[("", str(row.get("bin_name") or "").strip(), str(row.get("goods_code") or "").strip())] = qty_val

            picked_by_goods: dict[str, int] = defaultdict(int)
            affected_codes = set()

            for p_item in pending_picks:
                actual_picked = input_by_id.get(str(p_item.id))
                if actual_picked is None:
                    actual_picked = input_by_key.get((p_item.t_code or "", p_item.bin_name, p_item.goods_code))
                if actual_picked is None:
                    actual_picked = input_by_key.get(("", p_item.bin_name, p_item.goods_code))
                if actual_picked is None:
                    actual_picked = int(p_item.pick_qty or 0)

                if actual_picked < 0:
                    return ErrorResponse(msg=f"商品 {p_item.goods_code} 的拣货数量不能小于 0")
                if actual_picked > int(p_item.pick_qty or 0):
                    return ErrorResponse(
                        msg=f"库位 {p_item.bin_name} 商品 {p_item.goods_code} 的拣货数量不能超过待拣货数量({p_item.pick_qty})"
                    )

                bin_qs = StockBin.objects.select_for_update().filter(is_delete=False)
                stock_bin = None
                if p_item.t_code:
                    stock_bin = bin_qs.filter(
                        t_code=p_item.t_code,
                        bin_name=p_item.bin_name,
                        goods_code=p_item.goods_code,
                    ).first()
                    if not stock_bin:
                        stock_bin = bin_qs.filter(id=p_item.t_code).first()
                if not stock_bin:
                    stock_bin = bin_qs.filter(
                        bin_name=p_item.bin_name,
                        goods_code=p_item.goods_code,
                    ).first()

                if stock_bin:
                    stock_bin.goods_qty = max(0, int(stock_bin.goods_qty or 0) - actual_picked)
                    stock_bin.pick_qty = max(0, int(stock_bin.pick_qty or 0) - int(p_item.pick_qty or 0))
                    stock_bin.picked_qty = int(stock_bin.picked_qty or 0) + actual_picked
                    stock_bin.save()

                    QtyRecorder.objects.create(
                        bin_name=stock_bin.bin_name,
                        goods_code=stock_bin.goods_code,
                        goods_desc=stock_bin.goods_desc or p_item.goods_desc or "",
                        goods_qty=-actual_picked,
                        store_code=instance.dn_code,
                        mode_code="PICK",
                        creater=creater,
                        creator=auth_user,
                    )
                    upsert_daily_cyclecount(
                        bin_name=stock_bin.bin_name,
                        goods_code=stock_bin.goods_code,
                        goods_qty=stock_bin.goods_qty,
                        creater=creater,
                        user=request.user,
                    )

                p_item.picked_qty = actual_picked
                p_item.picking_status = 1
                p_item.save(update_fields=["picked_qty", "picking_status", "update_datetime"])

                picked_by_goods[p_item.goods_code] += actual_picked
                affected_codes.add(p_item.goods_code)

            dn_details = list(
                DnDetail.objects.select_for_update().filter(dn_code=instance.dn_code, is_delete=False)
            )
            for detail in dn_details:
                affected_codes.add(detail.goods_code)
                if detail.goods_code in picked_by_goods:
                    detail.picked_qty = int(detail.picked_qty or 0) + picked_by_goods[detail.goods_code]
                detail.pick_qty = 0
                detail.dn_status = 4
                detail.save(update_fields=["picked_qty", "pick_qty", "dn_status", "update_datetime"])

            instance.dn_status = 4
            instance.save(update_fields=["dn_status", "update_datetime"])

            if instance.wave_code:
                _sync_wave_status_if_needed(instance.wave_code)

            sync_multiple_goods_stock(
                affected_codes,
                creater=creater,
                user=request.user,
            )

        return DetailResponse(data=self.get_serializer(instance).data, msg="确认拣货完成")

    @action(detail=True, methods=["post"], url_path="dispatch", url_name="dispatch")
    def dispatch_dn(self, request, pk=None):
        """装车发货（4 -> 5）"""
        instance = self.get_object()
        if instance.dn_status != 4:
            return ErrorResponse(msg="当前发货单状态不是已拣货，无法装车发货")

        driver_name = str(request.data.get("driver") or request.data.get("driver_name") or "").strip()
        if not driver_name:
            return ErrorResponse(msg="请选择或输入派送司机")

        creater = _get_operator_name(request)
        auth_user = _get_auth_user(request)

        with transaction.atomic():
            driver_obj = _ensure_driver_exists(driver_name, creater=creater, user=auth_user)
            dn_details = list(
                DnDetail.objects.select_for_update().filter(
                    dn_code=instance.dn_code, dn_status=4, is_delete=False
                )
            )
            affected_codes = set()
            for detail in dn_details:
                detail.intransit_qty = int(detail.picked_qty or 0)
                detail.dn_status = 5
                detail.save(update_fields=["intransit_qty", "dn_status", "update_datetime"])
                affected_codes.add(detail.goods_code)

            picking_items = list(
                PickingList.objects.select_for_update().filter(dn_code=instance.dn_code, is_delete=False)
            )
            affected_bins = set()
            for p_item in picking_items:
                affected_codes.add(p_item.goods_code)
                affected_bins.add(p_item.bin_name)
                bin_qs = StockBin.objects.select_for_update().filter(is_delete=False)
                stock_bin = None
                if p_item.t_code:
                    stock_bin = bin_qs.filter(
                        t_code=p_item.t_code,
                        bin_name=p_item.bin_name,
                        goods_code=p_item.goods_code,
                    ).first()
                    if not stock_bin:
                        stock_bin = bin_qs.filter(id=p_item.t_code).first()
                if not stock_bin:
                    stock_bin = bin_qs.filter(
                        bin_name=p_item.bin_name,
                        goods_code=p_item.goods_code,
                    ).first()

                if stock_bin:
                    stock_bin.picked_qty = max(
                        0, int(stock_bin.picked_qty or 0) - int(p_item.picked_qty or 0)
                    )
                    if (
                        int(stock_bin.goods_qty or 0) <= 0
                        and int(stock_bin.pick_qty or 0) <= 0
                        and int(stock_bin.picked_qty or 0) <= 0
                    ):
                        stock_bin.is_delete = True
                    stock_bin.save()

            for b_name in affected_bins:
                refresh_bin_empty_label(b_name)

            DispatchList.objects.create(
                driver_name=driver_obj.driver_name,
                dn_code=instance.dn_code,
                contact=driver_obj.contact or "",
                creater=creater,
                creator=auth_user,
            )

            instance.dn_status = 5
            instance.save(update_fields=["dn_status", "update_datetime"])

            sync_multiple_goods_stock(
                affected_codes,
                creater=creater,
                user=request.user,
            )

        return DetailResponse(data=self.get_serializer(instance).data, msg="装车发货成功")

    @action(detail=True, methods=["post"])
    def pod(self, request, pk=None):
        """签收回单（5 -> 6）"""
        instance = self.get_object()
        if instance.dn_status != 5:
            return ErrorResponse(msg="当前发货单状态不是已发货，无法签收回单")

        raw_goods_data = request.data.get("goodsData")
        if not isinstance(raw_goods_data, list) or len(raw_goods_data) == 0:
            return ErrorResponse(msg="请提交签收回单商品明细")

        pod_map = {}
        for row in raw_goods_data:
            if not isinstance(row, dict):
                continue
            code = str(row.get("goods_code") or "").strip()
            if not code:
                return ErrorResponse(msg="商品编码不能为空")
            raw_actual = (
                row.get("delivery_actual_qty")
                if row.get("delivery_actual_qty") is not None
                else row.get("intransit_qty")
            )
            raw_damage = row.get("delivery_damage_qty", 0)
            try:
                actual_qty = int(raw_actual if raw_actual is not None else 0)
                damage_qty = int(raw_damage if raw_damage is not None else 0)
            except (TypeError, ValueError):
                return ErrorResponse(msg=f"商品 {code} 的实到数量和破损数量必须为整数")
            if actual_qty < 0:
                return ErrorResponse(msg=f"商品 {code} 的实际到货数量不能小于 0")
            if damage_qty < 0:
                return ErrorResponse(msg=f"商品 {code} 的到货破损数量不能小于 0")
            if damage_qty > actual_qty:
                return ErrorResponse(msg=f"商品 {code} 的破损数量不能大于实际到货数量")
            pod_map[code] = (actual_qty, damage_qty)

        with transaction.atomic():
            details = list(
                DnDetail.objects.select_for_update().filter(
                    dn_code=instance.dn_code, dn_status=5, is_delete=False
                )
            )
            if not details:
                return ErrorResponse(msg="未找到待签收的发货单商品明细")

            affected_codes = []
            for detail in details:
                affected_codes.append(detail.goods_code)
                actual_qty, damage_qty = pod_map.get(
                    detail.goods_code, (int(detail.intransit_qty or 0), 0)
                )
                shipped_qty = int(detail.intransit_qty or 0)
                detail.delivery_actual_qty = actual_qty
                detail.delivery_damage_qty = damage_qty
                if actual_qty > shipped_qty:
                    detail.delivery_more_qty = actual_qty - shipped_qty
                    detail.delivery_shortage_qty = 0
                elif actual_qty < shipped_qty:
                    detail.delivery_shortage_qty = shipped_qty - actual_qty
                    detail.delivery_more_qty = 0
                else:
                    detail.delivery_shortage_qty = 0
                    detail.delivery_more_qty = 0
                detail.intransit_qty = 0
                detail.dn_status = 6
                detail.save()

            instance.dn_status = 6
            instance.save(update_fields=["dn_status", "update_datetime"])

            sync_multiple_goods_stock(
                affected_codes,
                creater=_get_operator_name(request),
                user=request.user,
            )

        return DetailResponse(data=self.get_serializer(instance).data, msg="签收回单成功")


class DnDetailViewSet(CustomModelViewSet):
    """
    发货单明细接口（继承 apps.custom_model_viewset.CustomModelViewSet）
    用于预发货单、新发货单、欠货订单、待拣货、已拣货、已发货、签收回单查询/导出及欠货订单删除
    """
    queryset = DnDetail.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime", "-id")
    serializer_class = DnDetailSerializer
    create_serializer_class = DnDetailSerializer
    update_serializer_class = DnDetailSerializer
    filterset_class = DnDetailFilterSet
    search_fields = ["dn_code", "goods_code", "goods_desc", "customer", "creater"]
    export_field_dict = {
        "dn_code": "发货单号",
        "dn_status_label": "发货单状态",
        "goods_code": "商品编码",
        "goods_desc": "商品描述",
        "goods_image": "商品主图",
        "goods_qty": "订单数量",
        "pick_qty": "待拣货数量",
        "picked_qty": "已拣货数量",
        "intransit_qty": "已发货数量",
        "delivery_actual_qty": "实际到货数量",
        "delivery_shortage_qty": "到货短少",
        "delivery_more_qty": "多到货",
        "delivery_damage_qty": "到货破损",
        "goods_weight": "商品重量(kg)",
        "goods_volume": "商品体积(m³)",
        "goods_cost": "商品金额",
        "customer": "客户",
        "back_order_label_text": "是否欠货单",
        "creater": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }

    def destroy(self, request, *args, **kwargs):
        """删除欠货订单明细（参考 GreaterWMS DnDetailViewSet.destroy）"""
        instance_qs = self.get_object_list()
        if instance_qs.exclude(dn_status=2, back_order_label=True).exists():
            return ErrorResponse(msg="仅状态为新发货单的欠货订单明细允许删除")

        dn_codes = set(instance_qs.values_list("dn_code", flat=True))
        affected_codes = list(instance_qs.values_list("goods_code", flat=True))

        with transaction.atomic():
            instance_qs.update(is_delete=True)
            for code in dn_codes:
                remaining_details = list(
                    DnDetail.objects.filter(dn_code=code, is_delete=False)
                )
                if not remaining_details:
                    DnList.objects.filter(dn_code=code, is_delete=False).update(is_delete=True)
                else:
                    DnList.objects.filter(dn_code=code, is_delete=False).update(
                        total_weight=round(sum(float(d.goods_weight or 0) for d in remaining_details), 4),
                        total_volume=round(sum(float(d.goods_volume or 0) for d in remaining_details), 4),
                        total_cost=round(sum(float(d.goods_cost or 0) for d in remaining_details), 2),
                    )
            sync_multiple_goods_stock(
                affected_codes,
                creater=_get_operator_name(request),
                user=request.user,
            )

        return DetailResponse(data=[], msg="删除欠货订单成功")


class PickingListViewSet(CustomModelViewSet):
    """
    拣货单明细接口（继承 apps.custom_model_viewset.CustomModelViewSet）
    用于拣货单明细页面查询与导出
    """
    queryset = PickingList.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime", "-id")
    serializer_class = PickingListSerializer
    create_serializer_class = PickingListSerializer
    update_serializer_class = PickingListSerializer
    filterset_class = PickingListFilterSet
    search_fields = ["dn_code", "wave_code", "bin_name", "goods_code", "goods_desc", "creater"]
    export_field_dict = {
        "dn_code": "发货单号",
        "wave_code": "波次单号",
        "bin_name": "库位名称",
        "goods_code": "商品编码",
        "goods_desc": "商品描述",
        "picking_status_label": "拣货状态",
        "pick_qty": "待拣货数量",
        "picked_qty": "已拣货数量",
        "creater": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }


def _create_wave_from_dns(
    target_dns: list[DnList],
    remark: str,
    creater: str,
    auth_user,
    request_user,
) -> tuple[WavePick, list[str]]:
    """
    将选中的发货单（状态 2=新发货单 或 3=待拣货）组建为一个波次拣货单。
    若发货单处于状态 2，先自动调用 _release_single_dn 分配库位库存生成 PickingList。
    """
    if not target_dns:
        raise ValueError("请选择至少一张待组波的发货单")

    already_waved = [d.dn_code for d in target_dns if d.wave_code]
    if already_waved:
        raise ValueError(f"发货单 {', '.join(already_waved)} 已加入波次，请勿重复组波")

    invalid_status = [d.dn_code for d in target_dns if d.dn_status not in (2, 3)]
    if invalid_status:
        raise ValueError(f"发货单 {', '.join(invalid_status)} 状态不是新发货单或待拣货，无法加入波次")

    all_affected_codes: list[str] = []
    backorder_codes: list[str] = []
    ready_dns: list[DnList] = []

    for dn_obj in target_dns:
        if dn_obj.dn_status == 2:
            res = _release_single_dn(dn_obj, creater=creater, user=auth_user)
            all_affected_codes.extend(res["affected_codes"])
            if res["back_order_dn_code"]:
                backorder_codes.append(res["back_order_dn_code"])
            dn_obj.refresh_from_db()
        if not dn_obj.is_delete and dn_obj.dn_status == 3:
            has_pending_picks = PickingList.objects.filter(
                dn_code=dn_obj.dn_code, picking_status=0, is_delete=False
            ).exists()
            if has_pending_picks:
                ready_dns.append(dn_obj)

    if all_affected_codes:
        sync_multiple_goods_stock(
            all_affected_codes,
            creater=creater,
            user=request_user,
        )

    if not ready_dns:
        raise ValueError("所选发货单当前均无可用库位库存可分配，无法组建波次拣货单")

    wave_code = _generate_wave_code()
    ready_dn_codes = [d.dn_code for d in ready_dns]
    ready_dn_ids = [d.id for d in ready_dns]

    DnList.objects.filter(id__in=ready_dn_ids).update(
        wave_code=wave_code,
        update_datetime=timezone.now(),
    )
    PickingList.objects.filter(dn_code__in=ready_dn_codes, is_delete=False).update(
        wave_code=wave_code,
        update_datetime=timezone.now(),
    )

    wave_picks = list(
        PickingList.objects.filter(wave_code=wave_code, is_delete=False)
    )
    total_pick_qty = sum(int(p.pick_qty or 0) for p in wave_picks)
    total_picked_qty = sum(int(p.picked_qty or 0) for p in wave_picks)
    sku_count = len({p.goods_code for p in wave_picks if p.goods_code})
    customers = []
    for d in ready_dns:
        if d.customer and d.customer not in customers:
            customers.append(d.customer)

    wave_obj = WavePick.objects.create(
        wave_code=wave_code,
        wave_status=1,
        dn_count=len(ready_dns),
        sku_count=sku_count,
        total_pick_qty=total_pick_qty,
        total_picked_qty=total_picked_qty,
        customer_summary="、".join(customers)[:500],
        dn_codes_summary=",".join(ready_dn_codes)[:1000],
        remark=remark[:255],
        creater=creater,
        creator=auth_user,
    )
    return wave_obj, backorder_codes


class WavePickViewSet(CustomModelViewSet):
    """
    波次拣货接口（继承 apps.custom_model_viewset.CustomModelViewSet）
    list: 查询波次拣货列表
    create: 手动勾选发货单创建波次拣货单
    auto_create: 按策略智能组建波次拣货单
    candidates: 查询可加入波次的候选发货单（状态 2=新发货单 / 3=待拣货，未入波次）
    view_detail: 获取波次详情（库位汇总总拣视图 + 订单播种分货视图）
    confirm_pick: 一步式波次确认拣货（汇总总拣 + 自动分播，关联发货单直接推进至 4=已拣货）
    cancel: 解散/取消波次（释放关联发货单）
    destroy: 删除已取消或待拣货波次
    """
    queryset = WavePick.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime", "-id")
    serializer_class = WavePickSerializer
    create_serializer_class = WavePickSerializer
    update_serializer_class = WavePickSerializer
    filterset_class = WavePickFilterSet
    search_fields = ["wave_code", "dn_codes_summary", "customer_summary", "remark", "creater"]
    export_field_dict = {
        "wave_code": "波次单号",
        "wave_status_label": "波次状态",
        "dn_count": "发货单数",
        "sku_count": "商品种类数",
        "total_pick_qty": "总待拣数量",
        "total_picked_qty": "总已拣数量",
        "dn_codes_summary": "关联发货单号",
        "customer_summary": "关联客户",
        "remark": "备注",
        "creater": "创建人",
        "create_datetime": "创建时间",
        "update_datetime": "更新时间",
    }

    def create(self, request, *args, **kwargs):
        """手动勾选发货单生成波次"""
        dn_ids = request.data.get("dn_ids") or []
        dn_codes = request.data.get("dn_codes") or []
        remark = str(request.data.get("remark") or "").strip()

        if not dn_ids and not dn_codes:
            return ErrorResponse(msg="请选择需要加入波次的发货单")

        creater = _get_operator_name(request)
        auth_user = _get_auth_user(request)

        with transaction.atomic():
            qs = DnList.objects.select_for_update().filter(is_delete=False)
            if dn_ids:
                qs = qs.filter(id__in=dn_ids)
            else:
                qs = qs.filter(dn_code__in=dn_codes)
            target_dns = list(qs.order_by("create_datetime", "id"))
            try:
                wave_obj, backorder_codes = _create_wave_from_dns(
                    target_dns=target_dns,
                    remark=remark,
                    creater=creater,
                    auth_user=auth_user,
                    request_user=request.user,
                )
            except ValueError as exc:
                return ErrorResponse(msg=str(exc))

        msg = f"波次拣货单 {wave_obj.wave_code} 创建成功（共 {wave_obj.dn_count} 单，待拣 {wave_obj.total_pick_qty} 件）"
        if backorder_codes:
            msg += f"，库存不足部分已自动拆分欠货单：{', '.join(backorder_codes)}"
        return DetailResponse(data=self.get_serializer(wave_obj).data, msg=msg)

    @action(detail=False, methods=["post"])
    def auto_create(self, request):
        """按策略智能组建波次"""
        try:
            max_orders = int(request.data.get("max_orders") or 10)
        except (TypeError, ValueError):
            max_orders = 10
        max_orders = max(1, min(max_orders, 100))

        customer_filter = str(request.data.get("customer") or "").strip()
        order_type = str(request.data.get("order_type") or "all").strip()  # all / single_sku / multi_sku
        raw_inc_new = request.data.get("include_new_orders", True)
        include_new_orders = (
            raw_inc_new
            if isinstance(raw_inc_new, bool)
            else str(raw_inc_new).strip().lower() not in ("false", "0", "no")
        )
        remark = str(request.data.get("remark") or "").strip()

        creater = _get_operator_name(request)
        auth_user = _get_auth_user(request)

        with transaction.atomic():
            allowed_statuses = [2, 3] if include_new_orders else [3]
            qs = (
                DnList.objects.select_for_update()
                .filter(is_delete=False, wave_code="", dn_status__in=allowed_statuses)
                .order_by("create_datetime", "id")
            )
            if customer_filter:
                qs = qs.filter(customer__icontains=customer_filter)

            candidate_dns = list(qs)
            if not candidate_dns:
                return ErrorResponse(msg="当前没有符合组波条件的待处理发货单")

            if order_type in ("single_sku", "multi_sku"):
                dn_codes = [d.dn_code for d in candidate_dns]
                sku_map: dict[str, set[str]] = defaultdict(set)
                for row in DnDetail.objects.filter(dn_code__in=dn_codes, is_delete=False).values("dn_code", "goods_code"):
                    sku_map[row["dn_code"]].add(row["goods_code"])
                if order_type == "single_sku":
                    candidate_dns = [d for d in candidate_dns if len(sku_map.get(d.dn_code, set())) == 1]
                else:
                    candidate_dns = [d for d in candidate_dns if len(sku_map.get(d.dn_code, set())) > 1]

            target_dns = candidate_dns[:max_orders]
            if not target_dns:
                return ErrorResponse(msg="当前没有符合所选订单结构类型的候选发货单")

            if not remark:
                type_label = {"all": "综合组波", "single_sku": "一单一品组波", "multi_sku": "一单多品组波"}.get(order_type, "智能组波")
                remark = f"智能组波（{type_label}）"

            try:
                wave_obj, backorder_codes = _create_wave_from_dns(
                    target_dns=target_dns,
                    remark=remark,
                    creater=creater,
                    auth_user=auth_user,
                    request_user=request.user,
                )
            except ValueError as exc:
                return ErrorResponse(msg=str(exc))

        msg = f"智能组波成功：已生成波次 {wave_obj.wave_code}（包含 {wave_obj.dn_count} 单，共 {wave_obj.total_pick_qty} 件）"
        if backorder_codes:
            msg += f"，库存不足部分已拆分欠货单：{', '.join(backorder_codes)}"
        return DetailResponse(data=self.get_serializer(wave_obj).data, msg=msg)

    @action(detail=False, methods=["get"])
    def candidates(self, request):
        """获取可加入波次的候选发货单列表（状态 2=新发货单 或 3=待拣货 且未绑定波次）"""
        dn_status = request.query_params.get("dn_status")
        customer = str(request.query_params.get("customer") or "").strip()
        keyword = str(request.query_params.get("keyword") or "").strip()

        qs = DnList.objects.filter(is_delete=False, wave_code="", dn_status__in=[2, 3]).order_by("-create_datetime", "-id")
        if dn_status in ("2", "3", 2, 3):
            qs = qs.filter(dn_status=int(dn_status))
        if customer:
            qs = qs.filter(customer__icontains=customer)
        if keyword:
            qs = qs.filter(dn_code__icontains=keyword)

        dns = list(qs[:100])
        dn_codes = [d.dn_code for d in dns]
        sku_map: dict[str, set[str]] = defaultdict(set)
        qty_map: dict[str, int] = defaultdict(int)
        for row in DnDetail.objects.filter(dn_code__in=dn_codes, is_delete=False).values("dn_code", "goods_code", "goods_qty"):
            sku_map[row["dn_code"]].add(row["goods_code"])
            qty_map[row["dn_code"]] += int(row["goods_qty"] or 0)

        data = []
        for d in dns:
            item = DnListSerializer(d).data
            item["sku_count"] = len(sku_map.get(d.dn_code, set()))
            item["total_goods_qty"] = qty_map.get(d.dn_code, 0)
            data.append(item)
        return DetailResponse(data=data, msg="获取成功")

    @action(detail=True, methods=["get"])
    def view_detail(self, request, pk=None):
        """查看波次详情（包含库位汇总总拣视图 + 订单播种分货视图）"""
        instance = self.get_object()
        dns = list(
            DnList.objects.filter(wave_code=instance.wave_code, is_delete=False).order_by("dn_code")
        )
        dn_customer_map = {d.dn_code: d.customer for d in dns}
        dn_status_map = {d.dn_code: d.dn_status for d in dns}

        picks = list(
            PickingList.objects.filter(wave_code=instance.wave_code, is_delete=False).order_by("bin_name", "goods_code", "dn_code", "id")
        )
        goods_codes = list({p.goods_code for p in picks if p.goods_code})
        goods_meta_map = {}
        if goods_codes:
            for g in Goods.objects.filter(goods_code__in=goods_codes, is_delete=False):
                img = str(g.goods_image or "").strip()
                if not img and isinstance(g.goods_images, list) and g.goods_images:
                    img = str(g.goods_images[0] or "").strip()
                goods_meta_map[g.goods_code] = {
                    "goods_desc": g.goods_desc or "",
                    "goods_image": img,
                }

        # 1. 按 (bin_name, goods_code) 聚合的库位总拣清单
        summary_groups: dict[tuple[str, str], dict] = {}
        for p in picks:
            key = (p.bin_name, p.goods_code)
            meta = goods_meta_map.get(p.goods_code, {})
            if key not in summary_groups:
                summary_groups[key] = {
                    "bin_name": p.bin_name,
                    "goods_code": p.goods_code,
                    "goods_desc": p.goods_desc or meta.get("goods_desc", ""),
                    "goods_image": meta.get("goods_image", ""),
                    "total_pick_qty": 0,
                    "total_picked_qty": 0,
                    "all_picked": True,
                    "allocations": [],
                }
            grp = summary_groups[key]
            grp["total_pick_qty"] += int(p.pick_qty or 0)
            grp["total_picked_qty"] += int(p.picked_qty or 0)
            if p.picking_status == 0:
                grp["all_picked"] = False
            grp["allocations"].append(
                {
                    "id": p.id,
                    "dn_code": p.dn_code,
                    "customer": dn_customer_map.get(p.dn_code, ""),
                    "pick_qty": int(p.pick_qty or 0),
                    "picked_qty": int(p.picked_qty or 0),
                    "picking_status": p.picking_status,
                    "t_code": p.t_code or "",
                }
            )

        summary_list = []
        for key in sorted(summary_groups.keys()):
            grp = summary_groups[key]
            grp["picking_status"] = 1 if grp.pop("all_picked") else 0
            summary_list.append(grp)

        # 2. 按发货单分组的订单播种分货清单
        seeding_groups: dict[str, dict] = {}
        for d in dns:
            seeding_groups[d.dn_code] = {
                "dn_id": d.id,
                "dn_code": d.dn_code,
                "customer": d.customer,
                "dn_status": d.dn_status,
                "total_pick_qty": 0,
                "total_picked_qty": 0,
                "items": [],
            }
        for p in picks:
            meta = goods_meta_map.get(p.goods_code, {})
            if p.dn_code not in seeding_groups:
                seeding_groups[p.dn_code] = {
                    "dn_id": "",
                    "dn_code": p.dn_code,
                    "customer": dn_customer_map.get(p.dn_code, ""),
                    "dn_status": dn_status_map.get(p.dn_code, 3),
                    "total_pick_qty": 0,
                    "total_picked_qty": 0,
                    "items": [],
                }
            s_grp = seeding_groups[p.dn_code]
            s_grp["total_pick_qty"] += int(p.pick_qty or 0)
            s_grp["total_picked_qty"] += int(p.picked_qty or 0)
            s_grp["items"].append(
                {
                    "id": p.id,
                    "bin_name": p.bin_name,
                    "goods_code": p.goods_code,
                    "goods_desc": p.goods_desc or meta.get("goods_desc", ""),
                    "goods_image": meta.get("goods_image", ""),
                    "pick_qty": int(p.pick_qty or 0),
                    "picked_qty": int(p.picked_qty or 0),
                    "picking_status": p.picking_status,
                }
            )

        warehouse_obj = Warehouse.objects.filter(is_delete=False).order_by("-is_published", "-create_datetime").first()
        return DetailResponse(
            data={
                "wave": WavePickSerializer(instance).data,
                "dn_list": DnListSerializer(dns, many=True).data,
                "summary_list": summary_list,
                "seeding_list": list(seeding_groups.values()),
                "picking_list": PickingListSerializer(picks, many=True).data,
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
    def confirm_pick(self, request, pk=None):
        """
        一步式确认波次拣货完成（方案 A：汇总总拣 + 自动分播）
        支持按 pickingData（逐笔分配明细）或 summaryData（按库位+商品汇总实拣数自动按单分摊）提交。
        完成后所有关联发货单直接推进至 4=已拣货，波次推进至 2=已完成。
        """
        instance = self.get_object()
        if instance.wave_status != 1:
            return ErrorResponse(msg="当前波次不是待拣货状态")

        raw_picking_data = request.data.get("pickingData")
        raw_summary_data = request.data.get("summaryData")
        creater = _get_operator_name(request)
        auth_user = _get_auth_user(request)

        with transaction.atomic():
            locked_wave = WavePick.objects.select_for_update().get(id=instance.id)
            if locked_wave.wave_status != 1:
                return ErrorResponse(msg="当前波次不是待拣货状态")

            pending_picks = list(
                PickingList.objects.select_for_update()
                .filter(wave_code=locked_wave.wave_code, picking_status=0, is_delete=False)
                .order_by("bin_name", "goods_code", "dn_code", "id")
            )
            if not pending_picks:
                return ErrorResponse(msg="当前波次没有待拣货的明细记录")

            # 解析每个 PickingList.id 对应的实拣数量
            allocated_by_pick_id: dict[str, int] = {}

            if isinstance(raw_picking_data, list) and len(raw_picking_data) > 0:
                for row in raw_picking_data:
                    if not isinstance(row, dict) or not row.get("id"):
                        continue
                    try:
                        allocated_by_pick_id[str(row["id"])] = int(row.get("picked_qty") or 0)
                    except (TypeError, ValueError):
                        return ErrorResponse(msg="拣货数量必须为整数")

            if isinstance(raw_summary_data, list) and len(raw_summary_data) > 0:
                summary_qty_map: dict[tuple[str, str], int] = {}
                for row in raw_summary_data:
                    if not isinstance(row, dict):
                        continue
                    b_name = str(row.get("bin_name") or "").strip()
                    g_code = str(row.get("goods_code") or "").strip()
                    if not b_name or not g_code:
                        continue
                    try:
                        summary_qty_map[(b_name, g_code)] = int(row.get("picked_qty") or 0)
                    except (TypeError, ValueError):
                        return ErrorResponse(msg="汇总拣货数量必须为整数")

                grouped_picks: dict[tuple[str, str], list[PickingList]] = defaultdict(list)
                for p in pending_picks:
                    grouped_picks[(p.bin_name, p.goods_code)].append(p)

                for key, grp_picks in grouped_picks.items():
                    if key not in summary_qty_map:
                        continue
                    group_max = sum(int(p.pick_qty or 0) for p in grp_picks)
                    group_input = summary_qty_map[key]
                    if group_input < 0 or group_input > group_max:
                        return ErrorResponse(
                            msg=f"库位 {key[0]} 商品 {key[1]} 的汇总实拣数量需在 0 ~ {group_max} 之间"
                        )
                    # 若前端未单独指定该组内每条 pickingData，或者汇总值与明细之和不一致，则按订单顺序自动分摊
                    explicit_sum = sum(
                        allocated_by_pick_id.get(str(p.id), int(p.pick_qty or 0)) for p in grp_picks
                    )
                    if not all(str(p.id) in allocated_by_pick_id for p in grp_picks) or explicit_sum != group_input:
                        rem = group_input
                        for p in grp_picks:
                            take = min(rem, int(p.pick_qty or 0))
                            allocated_by_pick_id[str(p.id)] = take
                            rem -= take

            picked_by_dn_goods: dict[tuple[str, str], int] = defaultdict(int)
            affected_codes = set()
            affected_dn_codes = set()

            for p_item in pending_picks:
                actual_picked = allocated_by_pick_id.get(str(p_item.id), int(p_item.pick_qty or 0))
                if actual_picked < 0:
                    return ErrorResponse(msg=f"商品 {p_item.goods_code} 的拣货数量不能小于 0")
                if actual_picked > int(p_item.pick_qty or 0):
                    return ErrorResponse(
                        msg=f"发货单 {p_item.dn_code} 库位 {p_item.bin_name} 商品 {p_item.goods_code} 实拣数不能超过待拣数({p_item.pick_qty})"
                    )

                bin_qs = StockBin.objects.select_for_update().filter(is_delete=False)
                stock_bin = None
                if p_item.t_code:
                    stock_bin = bin_qs.filter(
                        t_code=p_item.t_code,
                        bin_name=p_item.bin_name,
                        goods_code=p_item.goods_code,
                    ).first()
                    if not stock_bin:
                        stock_bin = bin_qs.filter(id=p_item.t_code).first()
                if not stock_bin:
                    stock_bin = bin_qs.filter(
                        bin_name=p_item.bin_name,
                        goods_code=p_item.goods_code,
                    ).first()

                if stock_bin:
                    stock_bin.goods_qty = max(0, int(stock_bin.goods_qty or 0) - actual_picked)
                    stock_bin.pick_qty = max(0, int(stock_bin.pick_qty or 0) - int(p_item.pick_qty or 0))
                    stock_bin.picked_qty = int(stock_bin.picked_qty or 0) + actual_picked
                    stock_bin.save()

                    QtyRecorder.objects.create(
                        bin_name=stock_bin.bin_name,
                        goods_code=stock_bin.goods_code,
                        goods_desc=stock_bin.goods_desc or p_item.goods_desc or "",
                        goods_qty=-actual_picked,
                        store_code=f"{locked_wave.wave_code}/{p_item.dn_code}",
                        mode_code="WAVE_PICK",
                        creater=creater,
                        creator=auth_user,
                    )
                    upsert_daily_cyclecount(
                        bin_name=stock_bin.bin_name,
                        goods_code=stock_bin.goods_code,
                        goods_qty=stock_bin.goods_qty,
                        creater=creater,
                        user=request.user,
                    )

                p_item.picked_qty = actual_picked
                p_item.picking_status = 1
                p_item.save(update_fields=["picked_qty", "picking_status", "update_datetime"])

                picked_by_dn_goods[(p_item.dn_code, p_item.goods_code)] += actual_picked
                affected_codes.add(p_item.goods_code)
                affected_dn_codes.add(p_item.dn_code)

            wave_dns = list(
                DnList.objects.select_for_update().filter(wave_code=locked_wave.wave_code, is_delete=False)
            )
            for dn_obj in wave_dns:
                affected_dn_codes.add(dn_obj.dn_code)
                if dn_obj.dn_status == 3:
                    dn_obj.dn_status = 4
                    dn_obj.save(update_fields=["dn_status", "update_datetime"])

            dn_details = list(
                DnDetail.objects.select_for_update().filter(
                    dn_code__in=affected_dn_codes, is_delete=False
                )
            )
            for detail in dn_details:
                affected_codes.add(detail.goods_code)
                add_qty = picked_by_dn_goods.get((detail.dn_code, detail.goods_code), 0)
                if add_qty > 0:
                    detail.picked_qty = int(detail.picked_qty or 0) + add_qty
                detail.pick_qty = 0
                if detail.dn_status == 3:
                    detail.dn_status = 4
                detail.save(update_fields=["picked_qty", "pick_qty", "dn_status", "update_datetime"])

            all_wave_picks = PickingList.objects.filter(wave_code=locked_wave.wave_code, is_delete=False)
            locked_wave.total_picked_qty = sum(int(p.picked_qty or 0) for p in all_wave_picks)
            locked_wave.wave_status = 2
            locked_wave.save(update_fields=["total_picked_qty", "wave_status", "update_datetime"])

            sync_multiple_goods_stock(
                affected_codes,
                creater=creater,
                user=request.user,
            )

        return DetailResponse(
            data=self.get_serializer(locked_wave).data,
            msg=f"波次 {locked_wave.wave_code} 确认拣货完成，关联的 {locked_wave.dn_count} 张发货单已全部更新为已拣货",
        )

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """解散/取消波次（释放关联发货单回独立待拣货状态）"""
        instance = self.get_object()
        if instance.wave_status != 1:
            return ErrorResponse(msg="仅待拣货状态的波次允许解散")

        with transaction.atomic():
            DnList.objects.filter(wave_code=instance.wave_code, is_delete=False).update(
                wave_code="",
                update_datetime=timezone.now(),
            )
            PickingList.objects.filter(wave_code=instance.wave_code, is_delete=False).update(
                wave_code="",
                update_datetime=timezone.now(),
            )
            instance.wave_status = 3
            instance.save(update_fields=["wave_status", "update_datetime"])

        return DetailResponse(data=self.get_serializer(instance).data, msg="波次已解散，关联发货单已释放")

    def destroy(self, request, *args, **kwargs):
        instance_qs = self.get_object_list()
        if instance_qs.filter(wave_status=2).exists():
            return ErrorResponse(msg="已完成的波次拣货单不允许删除")

        wave_codes = list(instance_qs.values_list("wave_code", flat=True))
        with transaction.atomic():
            DnList.objects.filter(wave_code__in=wave_codes, is_delete=False).update(
                wave_code="",
                update_datetime=timezone.now(),
            )
            PickingList.objects.filter(wave_code__in=wave_codes, is_delete=False).update(
                wave_code="",
                update_datetime=timezone.now(),
            )
            instance_qs.update(is_delete=True, wave_status=3)
        return DetailResponse(data=[], msg="删除波次成功")


class CustomerViewSet(CustomModelViewSet):
    """客户接口（继承 apps.custom_model_viewset.CustomModelViewSet）"""
    queryset = Customer.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime")
    serializer_class = CustomerSerializer
    create_serializer_class = CustomerSerializer
    update_serializer_class = CustomerSerializer
    search_fields = ["customer_name", "customer_city", "customer_contact", "customer_manager"]


class DriverViewSet(CustomModelViewSet):
    """司机接口（继承 apps.custom_model_viewset.CustomModelViewSet）"""
    queryset = Driver.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime")
    serializer_class = DriverSerializer
    create_serializer_class = DriverSerializer
    update_serializer_class = DriverSerializer
    search_fields = ["driver_name", "license_plate", "contact"]


class DispatchListViewSet(CustomModelViewSet):
    """派车记录接口（继承 apps.custom_model_viewset.CustomModelViewSet）"""
    queryset = DispatchList.objects.filter(is_delete=False).select_related("creator").order_by("-create_datetime")
    serializer_class = DispatchListSerializer
    create_serializer_class = DispatchListSerializer
    update_serializer_class = DispatchListSerializer
    search_fields = ["dn_code", "driver_name", "contact"]
