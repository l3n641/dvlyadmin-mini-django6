# -*- coding: utf-8 -*-

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.custom_api_view import CustomAPIView
from apps.custom_model_viewset import CustomModelViewSet
from apps.goods.models import Goods, Supplier
from apps.outbound.models import Customer, DispatchList, DnDetail, DnList, Driver, PickingList, WavePick
from apps.outbound.views.dn import (
    CustomerViewSet,
    DispatchListViewSet,
    DnDetailViewSet,
    DnListViewSet,
    DriverViewSet,
    PickingListViewSet,
    WavePickViewSet,
)
from apps.outbound.views.options import OutboundGoodsSearchAPIView, OutboundOptionsAPIView
from apps.stock.models import QtyRecorder, StockBin, StockList
from apps.stock.services import record_putaway_to_stock
from apps.warehouse.models import BinProperty, BinSet, BinSize, Warehouse


class OutboundDnWorkflowTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_superuser(
            username="outbound_admin",
            email="outbound@example.com",
            password="password123",
            name="发货测试员",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

        self.supplier = Supplier.objects.create(
            supplier_name="发货测试供应商",
            supplier_city="深圳市",
            supplier_address="南山区",
            supplier_contact="13800000001",
            supplier_manager="王五",
        )
        self.customer = Customer.objects.create(
            customer_name="测试收货客户",
            customer_city="广州市",
            customer_address="天河区100号",
            customer_contact="13900000088",
            customer_manager="陈经理",
            customer_level=1,
        )
        self.driver = Driver.objects.create(
            driver_name="张师傅",
            license_plate="粤B·12345",
            contact="13600000066",
        )
        self.goods1 = Goods.objects.create(
            goods_code="SKU-DN-001",
            goods_desc="发货测试商品A",
            goods_supplier="发货测试供应商",
            goods_weight=500,
            unit_volume=0.01,
            goods_unit="件",
            goods_class="数码",
            goods_brand="品牌A",
            goods_specs="标准",
            goods_origin="深圳",
            goods_cost=10.0,
            goods_price=25.0,
            goods_image="/media/goods/dn_a.png",
        )
        self.goods2 = Goods.objects.create(
            goods_code="SKU-DN-002",
            goods_desc="发货测试商品B",
            goods_supplier="发货测试供应商",
            goods_weight=1000,
            unit_volume=0.02,
            goods_unit="件",
            goods_class="数码",
            goods_brand="品牌A",
            goods_specs="标准",
            goods_origin="深圳",
            goods_cost=20.0,
            goods_price=50.0,
            goods_images=["/media/goods/dn_b.png"],
        )
        self.warehouse = Warehouse.objects.create(
            warehouse_name="一号发货主仓",
            warehouse_city="深圳市",
            warehouse_address="宝安区",
            warehouse_contact="13900000001",
            warehouse_manager="赵六",
            is_published=True,
        )
        BinSize.objects.create(bin_size="标准库位", bin_size_w=1000, bin_size_d=1000, bin_size_h=1000)
        BinProperty.objects.create(bin_property="正常库位", bin_property_code="Normal")
        self.bin1 = BinSet.objects.create(
            warehouse=self.warehouse,
            bin_name="A-01-01",
            bin_size="标准库位",
            bin_property="正常库位",
            empty_label=True,
        )
        self.bin2 = BinSet.objects.create(
            warehouse=self.warehouse,
            bin_name="A-01-02",
            bin_size="标准库位",
            bin_property="正常库位",
            empty_label=True,
        )

    def test_views_inherit_custom_base_classes(self):
        for viewset_cls in (
            DnListViewSet,
            DnDetailViewSet,
            PickingListViewSet,
            WavePickViewSet,
            CustomerViewSet,
            DriverViewSet,
            DispatchListViewSet,
        ):
            self.assertTrue(issubclass(viewset_cls, CustomModelViewSet))

        for apiview_cls in (OutboundOptionsAPIView, OutboundGoodsSearchAPIView):
            self.assertTrue(issubclass(apiview_cls, CustomAPIView))

    def test_full_outbound_lifecycle_with_backorder_and_pod(self):
        # 先上架库存：SKU-DN-001 上架 10 件（分布在两个库位 6 + 4），SKU-DN-002 上架 3 件
        record_putaway_to_stock(
            asn_code="ASN202611181",
            goods_code="SKU-DN-001",
            goods_desc="发货测试商品A",
            bin_obj=self.bin1,
            qty=6,
            creater="发货测试员",
            user=self.user,
        )
        record_putaway_to_stock(
            asn_code="ASN202611181",
            goods_code="SKU-DN-001",
            goods_desc="发货测试商品A",
            bin_obj=self.bin2,
            qty=4,
            creater="发货测试员",
            user=self.user,
        )
        record_putaway_to_stock(
            asn_code="ASN202611181",
            goods_code="SKU-DN-002",
            goods_desc="发货测试商品B",
            bin_obj=self.bin1,
            qty=3,
            creater="发货测试员",
            user=self.user,
        )

        # 1. 新增发货单（包含重复商品自动合并 + 多产品）
        create_resp = self.client.post(
            "/api/outbound/dnlist/",
            data={
                "customer": "测试收货客户",
                "items": [
                    {"goods_code": "SKU-DN-001", "goods_qty": 3},
                    {"goods_code": "SKU-DN-001", "goods_qty": 5},
                    {"goods_code": "SKU-DN-002", "goods_qty": 4},
                ],
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, 200)
        body = create_resp.json()
        self.assertEqual(body["code"], 2000)
        dn_id = body["data"]["id"]
        dn_code = body["data"]["dn_code"]
        self.assertEqual(body["data"]["dn_status"], 1)
        self.assertEqual(len(body["data"]["details"]), 2)

        stock1 = StockList.objects.get(goods_code="SKU-DN-001")
        self.assertEqual(stock1.dn_stock, 8)
        self.assertEqual(stock1.can_order_stock, 10)

        # 2. 编辑发货单（状态 1 允许编辑：SKU-DN-001 订 8 件，SKU-DN-002 订 5 件（超出现有库存 3 件，测试拆分欠货单））
        edit_resp = self.client.put(
            f"/api/outbound/dnlist/{dn_id}/",
            data={
                "customer": "测试收货客户",
                "items": [
                    {"goods_code": "SKU-DN-001", "goods_qty": 8},
                    {"goods_code": "SKU-DN-002", "goods_qty": 5},
                ],
            },
            format="json",
        )
        self.assertEqual(edit_resp.status_code, 200)
        self.assertEqual(edit_resp.json()["code"], 2000)
        stock2 = StockList.objects.get(goods_code="SKU-DN-002")
        self.assertEqual(stock2.dn_stock, 5)

        # 3. 确认订单 (1 -> 2, neworder)
        neworder_resp = self.client.post(f"/api/outbound/dnlist/{dn_id}/neworder/")
        self.assertEqual(neworder_resp.status_code, 200)
        self.assertEqual(neworder_resp.json()["data"]["dn_status"], 2)

        stock1.refresh_from_db()
        stock2.refresh_from_db()
        self.assertEqual(stock1.dn_stock, 0)
        self.assertEqual(stock1.ordered_stock, 8)
        self.assertEqual(stock1.can_order_stock, 2)
        self.assertEqual(stock2.ordered_stock, 5)
        self.assertEqual(stock2.can_order_stock, 0)

        # 4. 生成拣货单 (2 -> 3, orderrelease)：
        # SKU-DN-001(8件) 应从 A-01-01(6件) + A-01-02(2件) 分配；
        # SKU-DN-002(5件) 应从 A-01-01 分配 3件，剩余 2件自动拆分为欠货订单
        release_resp = self.client.post(f"/api/outbound/dnlist/{dn_id}/orderrelease/")
        self.assertEqual(release_resp.status_code, 200)
        rel_data = release_resp.json()["data"]
        self.assertTrue(rel_data["released"])
        back_order_code = rel_data["back_order_dn_code"]
        self.assertTrue(bool(back_order_code))
        self.assertEqual(rel_data["dn"]["dn_status"], 3)

        # 验证生成的拣货单明细 (应有 3 条：SKU-DN-001 在 A-01-01 拣6、A-01-02 拣2，SKU-DN-002 在 A-01-01 拣3)
        pl_resp = self.client.get(f"/api/outbound/dnlist/{dn_id}/pickinglist/")
        self.assertEqual(pl_resp.status_code, 200)
        pl_items = pl_resp.json()["data"]["picking_list"]
        self.assertEqual(len(pl_items), 3)

        # 验证欠货订单列表查询与删除
        bo_resp = self.client.get("/api/outbound/dndetail/", {"dn_status": 2, "back_order_label": "true"})
        self.assertEqual(bo_resp.status_code, 200)
        bo_rows = bo_resp.json()["data"]["data"]
        self.assertEqual(len(bo_rows), 1)
        self.assertEqual(bo_rows[0]["dn_code"], back_order_code)
        self.assertEqual(bo_rows[0]["goods_code"], "SKU-DN-002")
        self.assertEqual(bo_rows[0]["goods_qty"], 2)

        stock2.refresh_from_db()
        self.assertEqual(stock2.back_order_stock, 2)
        self.assertEqual(stock2.ordered_stock, 2)
        self.assertEqual(stock2.pick_stock, 3)

        # 删除欠货订单明细后，欠货库存应归零，空欠货主单自动标记删除
        del_bo_resp = self.client.delete(f"/api/outbound/dndetail/{bo_rows[0]['id']}/")
        self.assertEqual(del_bo_resp.status_code, 200)
        self.assertEqual(del_bo_resp.json()["code"], 2000)
        stock2.refresh_from_db()
        self.assertEqual(stock2.back_order_stock, 0)
        self.assertEqual(stock2.ordered_stock, 0)
        self.assertTrue(DnList.objects.get(dn_code=back_order_code).is_delete)

        # 5. 确认拣货完成 (3 -> 4, picked)
        picked_payload = [
            {
                "id": item["id"],
                "t_code": item["t_code"],
                "bin_name": item["bin_name"],
                "goods_code": item["goods_code"],
                "picked_qty": item["pick_qty"],
            }
            for item in pl_items
        ]
        picked_resp = self.client.post(
            f"/api/outbound/dnlist/{dn_id}/picked/",
            data={"goodsData": picked_payload},
            format="json",
        )
        self.assertEqual(picked_resp.status_code, 200)
        self.assertEqual(picked_resp.json()["data"]["dn_status"], 4)

        stock1.refresh_from_db()
        stock2.refresh_from_db()
        self.assertEqual(stock1.on_hand_stock, 2)
        self.assertEqual(stock1.pick_stock, 0)
        self.assertEqual(stock1.picked_stock, 8)
        self.assertEqual(stock2.on_hand_stock, 0)
        self.assertEqual(stock2.picked_stock, 3)
        self.assertEqual(QtyRecorder.objects.filter(store_code=dn_code, mode_code="PICK").count(), 3)

        # 6. 装车发货 (4 -> 5, dispatch)
        dispatch_resp = self.client.post(
            f"/api/outbound/dnlist/{dn_id}/dispatch/",
            data={"driver": "张师傅"},
            format="json",
        )
        self.assertEqual(dispatch_resp.status_code, 200)
        self.assertEqual(dispatch_resp.json()["data"]["dn_status"], 5)
        self.assertTrue(DispatchList.objects.filter(dn_code=dn_code, driver_name="张师傅").exists())

        stock1.refresh_from_db()
        stock2.refresh_from_db()
        self.assertEqual(stock1.picked_stock, 0)
        self.assertEqual(stock1.goods_qty, 2)
        self.assertEqual(stock2.picked_stock, 0)
        self.assertEqual(stock2.goods_qty, 0)

        # A-01-01 中的商品已全部拣空并发走，empty_label 应恢复为 True
        self.bin1.refresh_from_db()
        self.bin2.refresh_from_db()
        self.assertTrue(self.bin1.empty_label)
        self.assertFalse(self.bin2.empty_label)

        # 7. 签收回单 (5 -> 6, pod)：SKU-DN-001(已发8) 实收7 破损1 -> 短少1；SKU-DN-002(已发3) 实收3 破损0
        pod_resp = self.client.post(
            f"/api/outbound/dnlist/{dn_id}/pod/",
            data={
                "goodsData": [
                    {"goods_code": "SKU-DN-001", "delivery_actual_qty": 7, "delivery_damage_qty": 1},
                    {"goods_code": "SKU-DN-002", "delivery_actual_qty": 3, "delivery_damage_qty": 0},
                ]
            },
            format="json",
        )
        self.assertEqual(pod_resp.status_code, 200)
        self.assertEqual(pod_resp.json()["data"]["dn_status"], 6)

        d1 = DnDetail.objects.get(dn_code=dn_code, goods_code="SKU-DN-001", is_delete=False)
        self.assertEqual(d1.delivery_actual_qty, 7)
        self.assertEqual(d1.delivery_shortage_qty, 1)
        self.assertEqual(d1.delivery_damage_qty, 1)
        self.assertEqual(d1.dn_status, 6)

        # 8. 查看打印详情、公共选项与动态搜索
        vp_resp = self.client.get(f"/api/outbound/dnlist/{dn_id}/view_print/")
        self.assertEqual(vp_resp.status_code, 200)
        self.assertEqual(vp_resp.json()["data"]["dispatch_detail"]["driver_name"], "张师傅")

        opt_resp = self.client.get("/api/outbound/outbound_options/")
        self.assertEqual(opt_resp.status_code, 200)
        self.assertTrue(len(opt_resp.json()["data"]["customer_list"]) >= 1)
        self.assertTrue(len(opt_resp.json()["data"]["driver_list"]) >= 1)

        search_resp = self.client.get("/api/outbound/goods_search/", {"keyword": "SKU-DN-001"})
        self.assertEqual(search_resp.status_code, 200)
        self.assertEqual(search_resp.json()["data"][0]["can_order_stock"], 2)

    def test_wave_picking_manual_auto_confirm_and_cancel_flow(self):
        # 上架充足库存：SKU-DN-001 上架 20 件到 A-01-01，SKU-DN-002 上架 15 件到 A-01-02
        record_putaway_to_stock(
            asn_code="ASN-WAVE-01",
            goods_code="SKU-DN-001",
            goods_desc="发货测试商品A",
            bin_obj=self.bin1,
            qty=20,
            creater="发货测试员",
            user=self.user,
        )
        record_putaway_to_stock(
            asn_code="ASN-WAVE-01",
            goods_code="SKU-DN-002",
            goods_desc="发货测试商品B",
            bin_obj=self.bin2,
            qty=15,
            creater="发货测试员",
            user=self.user,
        )

        # 创建两张发货单并确认为新发货单 (dn_status=2)
        dn1_id = self.client.post(
            "/api/outbound/dnlist/",
            data={
                "customer": "测试收货客户",
                "items": [
                    {"goods_code": "SKU-DN-001", "goods_qty": 4},
                    {"goods_code": "SKU-DN-002", "goods_qty": 3},
                ],
            },
            format="json",
        ).json()["data"]["id"]
        self.client.post(f"/api/outbound/dnlist/{dn1_id}/neworder/")

        dn2_id = self.client.post(
            "/api/outbound/dnlist/",
            data={
                "customer": "测试收货客户",
                "items": [
                    {"goods_code": "SKU-DN-001", "goods_qty": 6},
                    {"goods_code": "SKU-DN-002", "goods_qty": 2},
                ],
            },
            format="json",
        ).json()["data"]["id"]
        self.client.post(f"/api/outbound/dnlist/{dn2_id}/neworder/")

        # 1. 查询候选发货单应有 2 张
        cand_resp = self.client.get("/api/outbound/wavepick/candidates/").json()
        self.assertEqual(cand_resp["code"], 2000)
        self.assertEqual(len(cand_resp["data"]), 2)

        # 2. 手动勾选这两张状态为 2 的新发货单生成波次（应自动配库生成拣货单并合并入波次）
        wave_resp = self.client.post(
            "/api/outbound/wavepick/",
            data={"dn_ids": [dn1_id, dn2_id], "remark": "第一波手动合波"},
            format="json",
        ).json()
        self.assertEqual(wave_resp["code"], 2000)
        wave1_id = wave_resp["data"]["id"]
        wave1_code = wave_resp["data"]["wave_code"]
        self.assertEqual(wave_resp["data"]["dn_count"], 2)
        self.assertEqual(wave_resp["data"]["sku_count"], 2)
        self.assertEqual(wave_resp["data"]["total_pick_qty"], 15)

        # 3. 测试解散波次 (cancel)：两张发货单应释放 wave_code=""，但保持 dn_status=3 待拣货状态
        cancel_resp = self.client.post(f"/api/outbound/wavepick/{wave1_id}/cancel/").json()
        self.assertEqual(cancel_resp["code"], 2000)
        self.assertEqual(cancel_resp["data"]["wave_status"], 3)
        self.assertEqual(DnList.objects.get(id=dn1_id).wave_code, "")
        self.assertEqual(DnList.objects.get(id=dn1_id).dn_status, 3)

        # 4. 使用智能组波 (auto_create) 重新将这两张待拣货发货单合并为新波次
        auto_resp = self.client.post(
            "/api/outbound/wavepick/auto_create/",
            data={"max_orders": 10, "order_type": "multi_sku", "remark": "智能多品波次"},
            format="json",
        ).json()
        self.assertEqual(auto_resp["code"], 2000)
        wave2_id = auto_resp["data"]["id"]
        wave2_code = auto_resp["data"]["wave_code"]
        self.assertNotEqual(wave1_code, wave2_code)
        self.assertEqual(auto_resp["data"]["dn_count"], 2)
        self.assertEqual(auto_resp["data"]["total_pick_qty"], 15)

        # 5. 查看波次详情 (view_detail)：验证库位汇总总拣视图 (summary_list) 与订单播种视图 (seeding_list)
        detail_resp = self.client.get(f"/api/outbound/wavepick/{wave2_id}/view_detail/").json()
        self.assertEqual(detail_resp["code"], 2000)
        summary_list = detail_resp["data"]["summary_list"]
        seeding_list = detail_resp["data"]["seeding_list"]
        self.assertEqual(len(summary_list), 2)
        self.assertEqual(len(seeding_list), 2)
        sum_by_sku = {s["goods_code"]: s["total_pick_qty"] for s in summary_list}
        self.assertEqual(sum_by_sku["SKU-DN-001"], 10)  # 4 + 6
        self.assertEqual(sum_by_sku["SKU-DN-002"], 5)   # 3 + 2

        # 6. 一步式确认波次拣货 (confirm_pick)：汇总全额拣出 -> 波次状态变 2(已完成)，两张发货单直接变为 4(已拣货)
        confirm_resp = self.client.post(
            f"/api/outbound/wavepick/{wave2_id}/confirm_pick/",
            data={
                "summaryData": [
                    {"bin_name": "A-01-01", "goods_code": "SKU-DN-001", "picked_qty": 10},
                    {"bin_name": "A-01-02", "goods_code": "SKU-DN-002", "picked_qty": 5},
                ]
            },
            format="json",
        ).json()
        self.assertEqual(confirm_resp["code"], 2000)
        self.assertEqual(confirm_resp["data"]["wave_status"], 2)
        self.assertEqual(confirm_resp["data"]["total_picked_qty"], 15)

        self.assertEqual(DnList.objects.get(id=dn1_id).dn_status, 4)
        self.assertEqual(DnList.objects.get(id=dn2_id).dn_status, 4)

        stock1 = StockList.objects.get(goods_code="SKU-DN-001")
        stock2 = StockList.objects.get(goods_code="SKU-DN-002")
        self.assertEqual(stock1.on_hand_stock, 10)
        self.assertEqual(stock1.picked_stock, 10)
        self.assertEqual(stock1.pick_stock, 0)
        self.assertEqual(stock2.on_hand_stock, 10)
        self.assertEqual(stock2.picked_stock, 5)
        self.assertEqual(stock2.pick_stock, 0)
