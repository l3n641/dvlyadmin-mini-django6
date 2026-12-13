from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.goods.models import Goods, Supplier
from apps.inbound.models import AsnDetail, AsnList, AsnPutawayRecord
from apps.warehouse.models import BinProperty, BinSet, BinSize, Warehouse


class InboundAsnWorkflowTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_superuser(
            username="inbound_admin",
            email="inbound@example.com",
            password="password123",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

        self.supplier = Supplier.objects.create(
            supplier_name="收货测试供应商",
            supplier_city="深圳市",
            supplier_address="南山区",
            supplier_contact="13800000001",
            supplier_manager="王五",
        )
        self.goods1 = Goods.objects.create(
            goods_code="SKU-ASN-001",
            goods_desc="测试商品A",
            goods_supplier="收货测试供应商",
            goods_weight=500,
            unit_volume=0.01,
            goods_unit="件",
            goods_class="数码",
            goods_brand="品牌A",
            goods_specs="标准",
            goods_origin="深圳",
            goods_cost=10.0,
            goods_price=20.0,
            goods_image="/media/goods/a.png",
        )
        self.goods2 = Goods.objects.create(
            goods_code="SKU-ASN-002",
            goods_desc="测试商品B",
            goods_supplier="收货测试供应商",
            goods_weight=1000,
            unit_volume=0.02,
            goods_unit="件",
            goods_class="数码",
            goods_brand="品牌A",
            goods_specs="标准",
            goods_origin="深圳",
            goods_cost=25.0,
            goods_price=50.0,
            goods_images=["/media/goods/b.png"],
        )
        self.warehouse = Warehouse.objects.create(
            warehouse_name="一号主仓",
            warehouse_city="深圳市",
            warehouse_address="宝安区",
            warehouse_contact="13900000001",
            warehouse_manager="赵六",
            is_published=True,
        )
        BinSize.objects.create(bin_size="标准库位", bin_size_w=1000, bin_size_d=1000, bin_size_h=1000)
        BinProperty.objects.create(bin_property="Normal", bin_property_code="normal")
        self.bin = BinSet.objects.create(
            warehouse=self.warehouse,
            bin_name="A-01-01",
            bin_size="标准库位",
            bin_property="Normal",
            empty_label=True,
        )

    def test_full_inbound_lifecycle_and_multi_products(self):
        # 1. 创建到货通知书（包含重复商品自动合并 + 多个产品 + 主图保存）
        create_resp = self.client.post(
            "/api/inbound/asnlist/",
            data={
                "supplier": "收货测试供应商",
                "items": [
                    {"goods_code": "SKU-ASN-001", "goods_qty": 4, "goods_image": "/media/goods/a.png"},
                    {"goods_code": "SKU-ASN-001", "goods_qty": 6, "goods_image": "/media/goods/a.png"},
                    {"goods_code": "SKU-ASN-002", "goods_qty": 5},
                ],
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, 200)
        body = create_resp.json()
        self.assertEqual(body["code"], 2000)
        asn_id = body["data"]["id"]
        asn_code = body["data"]["asn_code"]
        self.assertEqual(body["data"]["asn_status"], 1)
        self.assertEqual(len(body["data"]["details"]), 2)
        qty_map = {d["goods_code"]: d["goods_qty"] for d in body["data"]["details"]}
        img_map = {d["goods_code"]: d["goods_image"] for d in body["data"]["details"]}
        self.assertEqual(qty_map["SKU-ASN-001"], 10)
        self.assertEqual(qty_map["SKU-ASN-002"], 5)
        self.assertEqual(img_map["SKU-ASN-001"], "/media/goods/a.png")
        self.assertEqual(img_map["SKU-ASN-002"], "/media/goods/b.png")

        # 2. 编辑到货通知书（状态1允许编辑，修改数量并保存主图）
        edit_resp = self.client.put(
            f"/api/inbound/asnlist/{asn_id}/",
            data={
                "supplier": "收货测试供应商",
                "items": [
                    {"goods_code": "SKU-ASN-001", "goods_qty": 10, "goods_image": "/media/goods/a.png"},
                    {"goods_code": "SKU-ASN-002", "goods_qty": 8, "goods_image": "/media/goods/b.png"},
                ],
            },
            format="json",
        )
        self.assertEqual(edit_resp.status_code, 200)
        self.assertEqual(edit_resp.json()["code"], 2000)
        edit_img_map = {d["goods_code"]: d["goods_image"] for d in edit_resp.json()["data"]["details"]}
        self.assertEqual(edit_img_map["SKU-ASN-001"], "/media/goods/a.png")
        self.assertEqual(edit_img_map["SKU-ASN-002"], "/media/goods/b.png")

        # 3. 查看到货通知书详情与打印数据
        print_resp = self.client.get(f"/api/inbound/asnlist/{asn_id}/view_print/")
        self.assertEqual(print_resp.status_code, 200)
        self.assertEqual(print_resp.json()["code"], 2000)
        self.assertEqual(print_resp.json()["data"]["warehouse_detail"]["warehouse_name"], "一号主仓")

        # 4. 确认到货 (1 -> 2)
        preload_resp = self.client.post(f"/api/inbound/asnlist/{asn_id}/preload/")
        self.assertEqual(preload_resp.status_code, 200)
        self.assertEqual(preload_resp.json()["data"]["asn_status"], 2)

        # 5. 确认卸货完成 (2 -> 3)
        presort_resp = self.client.post(f"/api/inbound/asnlist/{asn_id}/presort/")
        self.assertEqual(presort_resp.status_code, 200)
        self.assertEqual(presort_resp.json()["data"]["asn_status"], 3)

        # 6. 确认分拣完成 (3 -> 4): SKU-ASN-001 短少2个(实到8), SKU-ASN-002 多到货3个(实到11)
        sorted_resp = self.client.post(
            f"/api/inbound/asnlist/{asn_id}/sorted/",
            data={
                "goodsData": [
                    {"goods_code": "SKU-ASN-001", "goods_actual_qty": 8},
                    {"goods_code": "SKU-ASN-002", "goods_actual_qty": 11},
                ]
            },
            format="json",
        )
        self.assertEqual(sorted_resp.status_code, 200)
        self.assertEqual(sorted_resp.json()["data"]["asn_status"], 4)

        # 检查短少与多到货过滤接口
        shortage_resp = self.client.get("/api/inbound/asndetail/", {"shortage_only": "true"})
        self.assertEqual(shortage_resp.status_code, 200)
        shortage_rows = shortage_resp.json()["data"]["data"]
        self.assertEqual(len(shortage_rows), 1)
        self.assertEqual(shortage_rows[0]["goods_shortage_qty"], 2)

        more_resp = self.client.get("/api/inbound/asndetail/", {"more_only": "true"})
        self.assertEqual(more_resp.status_code, 200)
        more_rows = more_resp.json()["data"]["data"]
        self.assertEqual(len(more_rows), 1)
        self.assertEqual(more_rows[0]["goods_more_qty"], 3)

        # 7. 已分拣商品上架移入库位 (4 -> 5)
        detail1 = AsnDetail.objects.get(asn_code=asn_code, goods_code="SKU-ASN-001", is_delete=False)
        detail2 = AsnDetail.objects.get(asn_code=asn_code, goods_code="SKU-ASN-002", is_delete=False)

        # 分两次上架同一商品到空库位 A-01-01，同编码无需并入确认
        move1_part1 = self.client.post(
            f"/api/inbound/asndetail/{detail1.id}/movetobin/",
            data={"bin_name": "A-01-01", "qty": 4},
            format="json",
        )
        self.assertEqual(move1_part1.status_code, 200)
        self.assertEqual(move1_part1.json()["code"], 2000)
        self.assertEqual(move1_part1.json()["data"]["asn_status"], 4)

        move1_part2 = self.client.post(
            f"/api/inbound/asndetail/{detail1.id}/movetobin/",
            data={"bin_name": "A-01-01", "qty": 4},
            format="json",
        )
        self.assertEqual(move1_part2.status_code, 200)
        self.assertEqual(move1_part2.json()["code"], 2000)
        self.assertEqual(move1_part2.json()["data"]["asn_status"], 5)

        # 验证库位下拉项已返回库位内当前存放商品汇总
        opt_before_merge = self.client.get("/api/inbound/inbound_options/").json()
        bin_map = {b["bin_name"]: b for b in opt_before_merge["data"]["bin_list"]}
        self.assertEqual(bin_map["A-01-01"]["stored_goods"][0]["goods_code"], "SKU-ASN-001")
        self.assertEqual(bin_map["A-01-01"]["stored_goods"][0]["total_qty"], 8)

        # 将不同商品编码 SKU-ASN-002 移入已存在 SKU-ASN-001 的库位 A-01-01，未确认并入时应返回提示确认码 4009
        move2_blocked = self.client.post(
            f"/api/inbound/asndetail/{detail2.id}/movetobin/",
            data={"bin_name": "A-01-01", "qty": 11},
            format="json",
        )
        self.assertEqual(move2_blocked.status_code, 200)
        blocked_body = move2_blocked.json()
        self.assertEqual(blocked_body["code"], 4009)
        self.assertTrue(blocked_body["data"]["require_confirm"])
        self.assertEqual(blocked_body["data"]["existing_goods"][0]["goods_code"], "SKU-ASN-001")
        detail2.refresh_from_db()
        self.assertEqual(detail2.asn_status, 4)

        # 用户确认并入后，允许上架到该库位
        move2 = self.client.post(
            f"/api/inbound/asndetail/{detail2.id}/movetobin/",
            data={"bin_name": "A-01-01", "qty": 11, "confirm_merge": True},
            format="json",
        )
        self.assertEqual(move2.status_code, 200)
        self.assertEqual(move2.json()["code"], 2000)
        self.assertEqual(move2.json()["data"]["asn_status"], 5)

        # 验证主单状态变为 5 (收货完成)、库位空标识变为 False、上架记录已生成
        self.assertEqual(AsnList.objects.get(id=asn_id).asn_status, 5)
        self.bin.refresh_from_db()
        self.assertFalse(self.bin.empty_label)
        self.assertEqual(AsnPutawayRecord.objects.filter(asn_code=asn_code).count(), 3)

        # 8. 下拉选项接口 & 收货明细主图返回
        opt_resp = self.client.get("/api/inbound/inbound_options/")
        self.assertEqual(opt_resp.status_code, 200)
        self.assertEqual(opt_resp.json()["code"], 2000)
        self.assertTrue(len(opt_resp.json()["data"]["bin_list"]) >= 1)
        opt_goods = {g["goods_code"]: g["goods_image"] for g in opt_resp.json()["data"]["goods_list"]}
        self.assertEqual(opt_goods["SKU-ASN-001"], "/media/goods/a.png")
        self.assertEqual(opt_goods["SKU-ASN-002"], "/media/goods/b.png")

        finish_resp = self.client.get("/api/inbound/asndetail/", {"asn_status": 5})
        self.assertEqual(finish_resp.status_code, 200)
        finish_imgs = {d["goods_code"]: d["goods_image"] for d in finish_resp.json()["data"]["data"]}
        self.assertEqual(finish_imgs["SKU-ASN-001"], "/media/goods/a.png")
        self.assertEqual(finish_imgs["SKU-ASN-002"], "/media/goods/b.png")

        # 9. 商品动态搜索接口 & 按需加载公共选项测试
        search_kw_resp = self.client.get("/api/inbound/goods_search/", {"keyword": "ASN-002", "limit": 10})
        self.assertEqual(search_kw_resp.status_code, 200)
        self.assertEqual(search_kw_resp.json()["code"], 2000)
        search_kw_data = search_kw_resp.json()["data"]
        self.assertEqual(len(search_kw_data), 1)
        self.assertEqual(search_kw_data[0]["goods_code"], "SKU-ASN-002")
        self.assertEqual(search_kw_data[0]["goods_image"], "/media/goods/b.png")

        search_codes_resp = self.client.get("/api/inbound/goods_search/", {"goods_codes": "SKU-ASN-001,SKU-ASN-002"})
        self.assertEqual(search_codes_resp.status_code, 200)
        self.assertEqual(len(search_codes_resp.json()["data"]), 2)

        sup_only_resp = self.client.get("/api/inbound/inbound_options/", {"include_goods": 0, "include_bins": 0})
        self.assertEqual(sup_only_resp.status_code, 200)
        sup_only_data = sup_only_resp.json()["data"]
        self.assertTrue(len(sup_only_data["supplier_list"]) >= 1)
        self.assertEqual(sup_only_data["goods_list"], [])
        self.assertEqual(sup_only_data["bin_list"], [])

    def test_asn_purchase_price_create_edit_and_sorted(self):
        # 1. 创建时 SKU-ASN-001 传自定义进货价 12.5，SKU-ASN-002 不传则默认取 Goods.goods_cost(25.0)
        create_resp = self.client.post(
            "/api/inbound/asnlist/",
            data={
                "supplier": "收货测试供应商",
                "items": [
                    {"goods_code": "SKU-ASN-001", "goods_qty": 4, "purchase_price": 12.5},
                    {"goods_code": "SKU-ASN-002", "goods_qty": 2},
                ],
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, 200)
        body = create_resp.json()
        self.assertEqual(body["code"], 2000)
        asn_id = body["data"]["id"]
        self.assertEqual(body["data"]["total_cost"], 100.0)  # 4 * 12.5 + 2 * 25.0
        detail_map = {d["goods_code"]: d for d in body["data"]["details"]}
        self.assertEqual(detail_map["SKU-ASN-001"]["purchase_price"], 12.5)
        self.assertEqual(detail_map["SKU-ASN-001"]["goods_cost"], 50.0)
        self.assertEqual(detail_map["SKU-ASN-002"]["purchase_price"], 25.0)
        self.assertEqual(detail_map["SKU-ASN-002"]["goods_cost"], 50.0)

        # 2. 编辑时修改进货价格（包含 0 元赠品场景）
        edit_resp = self.client.put(
            f"/api/inbound/asnlist/{asn_id}/",
            data={
                "supplier": "收货测试供应商",
                "items": [
                    {"goods_code": "SKU-ASN-001", "goods_qty": 5, "purchase_price": 15.2},
                    {"goods_code": "SKU-ASN-002", "goods_qty": 3, "purchase_price": 0},
                ],
            },
            format="json",
        )
        self.assertEqual(edit_resp.status_code, 200)
        edit_body = edit_resp.json()
        self.assertEqual(edit_body["code"], 2000)
        self.assertEqual(edit_body["data"]["total_cost"], 76.0)  # 5 * 15.2 + 3 * 0
        edit_map = {d["goods_code"]: d for d in edit_body["data"]["details"]}
        self.assertEqual(edit_map["SKU-ASN-001"]["purchase_price"], 15.2)
        self.assertEqual(edit_map["SKU-ASN-001"]["goods_cost"], 76.0)
        self.assertEqual(edit_map["SKU-ASN-002"]["purchase_price"], 0.0)
        self.assertEqual(edit_map["SKU-ASN-002"]["goods_cost"], 0.0)

        # 3. 修改商品表成本后确认分拣，仍应按该到货单的进货价格核算成本
        self.goods1.goods_cost = 99.0
        self.goods1.save(update_fields=["goods_cost"])
        self.goods2.goods_cost = 88.0
        self.goods2.save(update_fields=["goods_cost"])

        self.assertEqual(self.client.post(f"/api/inbound/asnlist/{asn_id}/preload/").json()["code"], 2000)
        self.assertEqual(self.client.post(f"/api/inbound/asnlist/{asn_id}/presort/").json()["code"], 2000)
        sorted_resp = self.client.post(
            f"/api/inbound/asnlist/{asn_id}/sorted/",
            data={
                "goodsData": [
                    {"goods_code": "SKU-ASN-001", "goods_actual_qty": 4},
                    {"goods_code": "SKU-ASN-002", "goods_actual_qty": 3},
                ]
            },
            format="json",
        )
        self.assertEqual(sorted_resp.status_code, 200)
        sorted_body = sorted_resp.json()
        self.assertEqual(sorted_body["code"], 2000)
        self.assertEqual(sorted_body["data"]["total_cost"], 60.8)  # 4 * 15.2 + 3 * 0
        sorted_map = {d["goods_code"]: d for d in sorted_body["data"]["details"]}
        self.assertEqual(sorted_map["SKU-ASN-001"]["purchase_price"], 15.2)
        self.assertEqual(sorted_map["SKU-ASN-001"]["goods_cost"], 60.8)
        self.assertEqual(sorted_map["SKU-ASN-002"]["purchase_price"], 0.0)
        self.assertEqual(sorted_map["SKU-ASN-002"]["goods_cost"], 0.0)

        # 4. 负数进货价格应被拒绝
        bad_resp = self.client.post(
            "/api/inbound/asnlist/",
            data={
                "supplier": "收货测试供应商",
                "items": [
                    {"goods_code": "SKU-ASN-001", "goods_qty": 1, "purchase_price": -1},
                ],
            },
            format="json",
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertNotEqual(bad_resp.json()["code"], 2000)
