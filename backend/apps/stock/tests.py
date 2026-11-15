# -*- coding: utf-8 -*-

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.custom_api_view import CustomAPIView
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import Goods, Supplier
from apps.inbound.models import AsnDetail, AsnList, AsnPutawayRecord
from apps.stock.models import (
    CyclecountModeDay,
    ManualCyclecountMode,
    QtyRecorder,
    StockBin,
    StockList,
)
from apps.stock.services import backfill_stock_from_inbound
from apps.stock.views import (
    CyclecountModeDayViewSet,
    CyclecountRecorderViewSet,
    EmptyBinViewSet,
    ManualCyclecountModeViewSet,
    ManualCyclecountRecorderViewSet,
    OccupiedBinViewSet,
    StockBinViewSet,
    StockGoodsSearchView,
    StockListViewSet,
    StockTargetBinOptionsView,
)
from apps.warehouse.models import BinProperty, BinSet, BinSize, Warehouse

User = get_user_model()


class StockModuleTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(
            username="stock_tester",
            password="Password123!",
            email="stock_tester@example.com",
            name="库存测试员",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

        self.warehouse = Warehouse.objects.create(
            warehouse_name="一号仓",
            warehouse_city="上海",
            warehouse_address="浦东新区1号",
            warehouse_contact="13800000000",
            warehouse_manager="管理员",
        )
        self.bin_size = BinSize.objects.create(bin_size="标准位", bin_size_w=100, bin_size_d=100, bin_size_h=100)
        self.prop_normal = BinProperty.objects.create(bin_property="正常库位")
        self.prop_damage = BinProperty.objects.create(bin_property="破损")
        self.prop_inspect = BinProperty.objects.create(bin_property="质检")

        self.bin_a = BinSet.objects.create(
            bin_name="A-01-01",
            bin_size="标准位",
            bin_property="正常库位",
            empty_label=True,
        )
        self.bin_b = BinSet.objects.create(
            bin_name="B-01-01",
            bin_size="标准位",
            bin_property="破损",
            empty_label=True,
        )
        self.bin_c = BinSet.objects.create(
            bin_name="C-01-01",
            bin_size="标准位",
            bin_property="质检",
            empty_label=True,
        )

        self.supplier = Supplier.objects.create(
            supplier_name="测试供应商",
            supplier_city="上海",
            supplier_address="张江路",
            supplier_contact="13900000000",
            supplier_manager="李四",
        )
        self.goods = Goods.objects.create(
            goods_code="SKU-1001",
            goods_desc="测试货品A",
            goods_supplier="测试供应商",
            goods_weight=1.5,
            goods_w=10,
            goods_d=10,
            goods_h=10,
            unit_volume=0.001,
            goods_unit="件",
            goods_class="电子产品",
            goods_brand="品牌A",
            goods_color="黑色",
            goods_shape="方形",
            goods_specs="标准",
            goods_origin="上海",
            goods_cost=10.0,
            goods_price=20.0,
        )

    def _create_and_putaway_asn(self, asn_qty: int = 20, putaway_qty: int = 20):
        create_resp = self.client.post(
            "/api/inbound/asnlist/",
            data={
                "supplier": "测试供应商",
                "items": [{"goods_code": "SKU-1001", "goods_qty": asn_qty}],
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, 200)
        self.assertEqual(create_resp.json()["code"], 2000)
        asn_id = create_resp.json()["data"]["id"]
        asn_code = create_resp.json()["data"]["asn_code"]

        stock = StockList.objects.get(goods_code="SKU-1001")
        self.assertEqual(stock.asn_stock, asn_qty)
        self.assertEqual(stock.goods_qty, asn_qty)

        resp = self.client.post(f"/api/inbound/asnlist/{asn_id}/preload/", data={}, format="json")
        self.assertEqual(resp.json()["code"], 2000)
        stock.refresh_from_db()
        self.assertEqual(stock.asn_stock, 0)
        self.assertEqual(stock.pre_load_stock, asn_qty)

        resp = self.client.post(f"/api/inbound/asnlist/{asn_id}/presort/", data={}, format="json")
        self.assertEqual(resp.json()["code"], 2000)
        stock.refresh_from_db()
        self.assertEqual(stock.pre_load_stock, 0)
        self.assertEqual(stock.pre_sort_stock, asn_qty)

        resp = self.client.post(
            f"/api/inbound/asnlist/{asn_id}/sorted/",
            data={"goodsData": [{"goods_code": "SKU-1001", "goods_actual_qty": asn_qty}]},
            format="json",
        )
        self.assertEqual(resp.json()["code"], 2000)
        stock.refresh_from_db()
        self.assertEqual(stock.pre_sort_stock, 0)
        self.assertEqual(stock.sorted_stock, asn_qty)

        detail = AsnDetail.objects.get(asn_code=asn_code, goods_code="SKU-1001")
        move_resp = self.client.post(
            f"/api/inbound/asndetail/{detail.id}/movetobin/",
            data={"bin_name": "A-01-01", "qty": putaway_qty},
            format="json",
        )
        self.assertEqual(move_resp.json()["code"], 2000)
        return asn_id, asn_code

    def test_views_inherit_custom_base_classes(self):
        for viewset_cls in (
            StockListViewSet,
            StockBinViewSet,
            EmptyBinViewSet,
            OccupiedBinViewSet,
            CyclecountModeDayViewSet,
            CyclecountRecorderViewSet,
            ManualCyclecountModeViewSet,
            ManualCyclecountRecorderViewSet,
        ):
            self.assertTrue(issubclass(viewset_cls, CustomModelViewSet))

        for apiview_cls in (StockGoodsSearchView, StockTargetBinOptionsView):
            self.assertTrue(issubclass(apiview_cls, CustomAPIView))

    def test_inbound_sync_and_stock_list_bin_views(self):
        self._create_and_putaway_asn(asn_qty=20, putaway_qty=20)

        stock = StockList.objects.get(goods_code="SKU-1001")
        self.assertEqual(stock.goods_qty, 20)
        self.assertEqual(stock.on_hand_stock, 20)
        self.assertEqual(stock.can_order_stock, 20)
        self.assertEqual(stock.sorted_stock, 0)

        sb = StockBin.objects.get(bin_name="A-01-01", goods_code="SKU-1001", is_delete=False)
        self.assertEqual(sb.goods_qty, 20)
        self.assertTrue(QtyRecorder.objects.filter(bin_name="A-01-01", goods_code="SKU-1001", mode_code="PUTAWAY").exists())

        # 验证 stocklist, stockbinlist, emptybin, occupiedbin 查询
        list_resp = self.client.get("/api/stock/stocklist/?goods_code=SKU-1001").json()
        self.assertEqual(list_resp["code"], 2000)
        self.assertEqual(list_resp["data"]["total"], 1)

        bin_resp = self.client.get("/api/stock/stockbinlist/?bin_name=A-01-01").json()
        self.assertEqual(bin_resp["code"], 2000)
        self.assertEqual(bin_resp["data"]["total"], 1)

        empty_resp = self.client.get("/api/stock/emptybin/").json()
        self.assertEqual(empty_resp["code"], 2000)
        empty_names = {item["bin_name"] for item in empty_resp["data"]["data"]}
        self.assertNotIn("A-01-01", empty_names)
        self.assertIn("B-01-01", empty_names)

        occ_resp = self.client.get("/api/stock/occupiedbin/").json()
        self.assertEqual(occ_resp["code"], 2000)
        occ_items = {item["bin_name"]: item for item in occ_resp["data"]["data"]}
        self.assertIn("A-01-01", occ_items)
        self.assertEqual(occ_items["A-01-01"]["total_goods_qty"], 20)

        # 验证导出
        export_resp = self.client.post("/api/stock/stocklist/export_data/", data={}, format="json")
        self.assertEqual(export_resp.status_code, 200)

    def test_stockbin_movetobin_updates_buckets_and_empty_labels(self):
        self._create_and_putaway_asn(asn_qty=10, putaway_qty=10)
        sb = StockBin.objects.get(bin_name="A-01-01", goods_code="SKU-1001", is_delete=False)

        # 同库位或超量应拦截
        same_resp = self.client.post(
            f"/api/stock/stockbinlist/{sb.id}/movetobin/",
            data={"bin_name": "A-01-01", "move_qty": 2},
            format="json",
        ).json()
        self.assertEqual(same_resp["code"], 400)

        over_resp = self.client.post(
            f"/api/stock/stockbinlist/{sb.id}/movetobin/",
            data={"bin_name": "B-01-01", "move_qty": 99},
            format="json",
        ).json()
        self.assertEqual(over_resp["code"], 400)

        # 部分移库到破损库位 B-01-01
        move_part = self.client.post(
            f"/api/stock/stockbinlist/{sb.id}/movetobin/",
            data={"bin_name": "B-01-01", "move_qty": 4},
            format="json",
        ).json()
        self.assertEqual(move_part["code"], 2000)

        stock = StockList.objects.get(goods_code="SKU-1001")
        self.assertEqual(stock.on_hand_stock, 10)
        self.assertEqual(stock.can_order_stock, 6)
        self.assertEqual(stock.damage_stock, 4)

        # 全部剩余移库到质检库位 C-01-01，原库位应成为空库位
        move_rest = self.client.post(
            f"/api/stock/stockbinlist/{sb.id}/movetobin/",
            data={"bin_name": "C-01-01", "move_qty": 6},
            format="json",
        ).json()
        self.assertEqual(move_rest["code"], 2000)

        self.bin_a.refresh_from_db()
        self.bin_b.refresh_from_db()
        self.bin_c.refresh_from_db()
        self.assertTrue(self.bin_a.empty_label)
        self.assertFalse(self.bin_b.empty_label)
        self.assertFalse(self.bin_c.empty_label)

        stock.refresh_from_db()
        self.assertEqual(stock.can_order_stock, 0)
        self.assertEqual(stock.damage_stock, 4)
        self.assertEqual(stock.inspect_stock, 6)

    def test_cyclecount_and_recorder_flow(self):
        self._create_and_putaway_asn(asn_qty=15, putaway_qty=15)

        gen_resp = self.client.post("/api/stock/cyclecount/generate/", data={}, format="json").json()
        self.assertEqual(gen_resp["code"], 2000)
        self.assertTrue(len(gen_resp["data"]) >= 1)

        list_resp = self.client.get("/api/stock/cyclecount/").json()
        self.assertEqual(list_resp["code"], 2000)
        rows = list_resp["data"]["data"]
        self.assertEqual(len(rows), 1)
        row_id = rows[0]["id"]

        reset_resp = self.client.post(f"/api/stock/cyclecount/{row_id}/reset/", data={}, format="json").json()
        self.assertEqual(reset_resp["code"], 2000)
        self.assertEqual(reset_resp["data"]["physical_inventory"], 0)

        confirm_resp = self.client.post(
            "/api/stock/cyclecount/confirm/",
            data={"items": [{"id": row_id, "physical_inventory": 13}]},
            format="json",
        ).json()
        self.assertEqual(confirm_resp["code"], 2000)
        self.assertEqual(confirm_resp["data"][0]["difference"], -2)

        # 待盘点列表应清空，盘点记录应可查到
        pending_after = self.client.get("/api/stock/cyclecount/").json()
        self.assertEqual(pending_after["data"]["total"], 0)

        rec_resp = self.client.get("/api/stock/cyclecountrecorder/").json()
        self.assertEqual(rec_resp["code"], 2000)
        self.assertEqual(rec_resp["data"]["total"], 1)
        self.assertEqual(rec_resp["data"]["data"][0]["difference"], -2)

    def test_handcount_and_recorder_flow(self):
        self._create_and_putaway_asn(asn_qty=12, putaway_qty=12)

        goods_opt = self.client.get("/api/stock/goods_search/?q=SKU-1001").json()
        self.assertEqual(goods_opt["code"], 2000)
        self.assertEqual(len(goods_opt["data"]), 1)
        self.assertEqual(goods_opt["data"][0]["total_qty"], 12)

        gen_resp = self.client.post(
            "/api/stock/handcount/generate/",
            data={"goods_code": "SKU-1001"},
            format="json",
        ).json()
        self.assertEqual(gen_resp["code"], 2000)
        row_id = gen_resp["data"][0]["id"]

        confirm_resp = self.client.post(
            "/api/stock/handcount/confirm/",
            data={"items": [{"id": row_id, "physical_inventory": 14}]},
            format="json",
        ).json()
        self.assertEqual(confirm_resp["code"], 2000)
        self.assertEqual(confirm_resp["data"][0]["difference"], 2)

        pending_after = self.client.get("/api/stock/handcount/").json()
        self.assertEqual(pending_after["data"]["total"], 0)

        rec_resp = self.client.get("/api/stock/handcountrecorder/").json()
        self.assertEqual(rec_resp["code"], 2000)
        self.assertEqual(rec_resp["data"]["total"], 1)
        self.assertEqual(rec_resp["data"]["data"][0]["difference"], 2)

    def test_backfill_from_inbound_is_idempotent(self):
        AsnList.objects.create(asn_code="ASN-BF-001", asn_status=5, supplier="测试供应商")
        AsnDetail.objects.create(
            asn_code="ASN-BF-001",
            asn_status=5,
            supplier="测试供应商",
            goods_code="SKU-1001",
            goods_desc="测试货品A",
            goods_qty=8,
            goods_actual_qty=8,
            sorted_qty=8,
        )
        AsnPutawayRecord.objects.create(
            asn_code="ASN-BF-001",
            asn_detail_id="1",
            goods_code="SKU-1001",
            goods_desc="测试货品A",
            bin_name="A-01-01",
            bin_size="标准位",
            bin_property="正常库位",
            qty=8,
        )
        res1 = backfill_stock_from_inbound()
        self.assertEqual(res1["created_bins"], 1)
        res2 = backfill_stock_from_inbound()
        self.assertEqual(res2["created_bins"], 0)
        self.assertEqual(StockBin.objects.filter(bin_name="A-01-01", goods_code="SKU-1001", is_delete=False).count(), 1)
        self.assertEqual(StockList.objects.get(goods_code="SKU-1001").on_hand_stock, 8)
