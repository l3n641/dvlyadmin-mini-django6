import json
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.goods.models import (
    Goods,
    GoodsBrand,
    GoodsClass,
    GoodsColor,
    GoodsOrigin,
    GoodsSpecs,
    GoodsUnit,
    Supplier,
)
from apps.product_crawl.models import CrawlProduct, CrawlProductSku


class ProductCrawlAndExtensionTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(
            username="crawl_admin",
            password="password123",
            is_superuser=True,
            is_staff=True,
        )
        self.client = APIClient()
        self.parent_cls = GoodsClass.objects.create(goods_class="日用百货", sort=1)
        self.child_cls = GoodsClass.objects.create(goods_class="保温杯壶", parent=self.parent_cls, sort=1)

    def test_extension_session_and_categories(self):
        # 1. 测试插件登录校验接口
        login_resp = self.client.post(
            "/api/product_crawl/extension/session/",
            {"name": "crawl_admin", "password": "password123"},
            format="json",
        )
        self.assertEqual(login_resp.status_code, 200)
        login_data = login_resp.json()
        self.assertEqual(login_data["user_id"], str(self.user.id))

        # 2. 测试分类树接口（兼容 /api/product_category_all）
        cat_resp = self.client.get("/api/product_category_all")
        self.assertEqual(cat_resp.status_code, 200)
        cats = cat_resp.json()
        self.assertEqual(len(cats), 1)
        self.assertEqual(cats[0]["name"], "日用百货")
        self.assertEqual(cats[0]["children"][0]["name"], "保温杯壶")

    def test_yiwugo_extension_collect_and_deduplicate(self):
        goods_list = [
            {"color": "粉色", "size": "350ml", "price": 12.5, "img": "https://img1.yiwugou.com/pink.jpg"},
            {"color": "蓝色", "size": "500ml", "price": 14.0, "img": "https://img1.yiwugou.com/blue.jpg"},
        ]
        payload = {
            "user": "crawl_admin",
            "password": "password123",
            "spider_url": "https://www.yiwugo.com/product/detail/987654321.html",
            "spider_name": "yiwugo_cn",
            "supplier_platform": 8,
            "supplier_name": "义乌宏达杯业",
            "supplier_site": "https://www.yiwugo.com/shop/hongda",
            "shop_address": "国际商贸城二区F区10088",
            "shop_contact": "13957908888",
            "title": "316不锈钢车载保温杯便携水杯",
            "category_id": "保温杯壶",
            "collection_type": "2",
            "cost": "12.5",
            "weight": "310",
            "cost_premium": "10",
            "save_image": 1,
            "extra_images": [
                "https://img1.yiwugou.com/main1.jpg",
                "https://img1.yiwugou.com/main2.jpg",
            ],
            "detail_images": ["https://img1.yiwugou.com/detail1.jpg"],
            "goods_list": json.dumps(goods_list, ensure_ascii=False),
            "custom_attributes": [{"name": "材质", "value": "316不锈钢"}],
            "price_ranges": [{"min_qty": 2, "price": 12.5}],
        }

        resp = self.client.post("/api/yiwugo_cn_collection", payload, format="json")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["code"], "SUCCESS")

        # 采集后查询记录是否存在接口应返回 exists=True
        check_resp = self.client.get(
            "/api/product_crawl/extension/check_exists/",
            {"spider_url": payload["spider_url"]},
        )
        self.assertEqual(check_resp.status_code, 200)
        self.assertTrue(check_resp.json()["exists"])

        # 未采集过的链接应返回 exists=False
        check_missing = self.client.get(
            "/api/product_crawl/extension/check_exists/",
            {"spider_url": "https://www.yiwugo.com/product/detail/000000000.html"},
        )
        self.assertEqual(check_missing.status_code, 200)
        self.assertFalse(check_missing.json()["exists"])

        product = CrawlProduct.objects.get(id=body["data"]["id"])
        self.assertEqual(product.spu, "YWG-987654321")
        self.assertEqual(product.goods_class, "保温杯壶")
        self.assertEqual(
            product.spec_definitions,
            [
                {"name": "颜色", "values": ["粉色", "蓝色"]},
                {"name": "规格", "values": ["350ml", "500ml"]},
            ],
        )

        skus = list(product.skus.filter(is_delete=False).order_by("sort"))
        self.assertEqual(len(skus), 2)
        self.assertRegex(skus[0].sku_code, r"^YWG-987654321-\d{5}$")
        self.assertRegex(skus[1].sku_code, r"^YWG-987654321-\d{5}$")
        self.assertNotEqual(skus[0].sku_code, skus[1].sku_code)
        self.assertEqual(skus[0].spec_attrs, {"颜色": "粉色", "规格": "350ml"})
        self.assertEqual(skus[0].sku_images, ["https://img1.yiwugou.com/pink.jpg"])
        self.assertEqual(skus[0].goods_cost, 12.5)
        self.assertEqual(skus[0].goods_price, 22.5)

        # 再次采集同一链接，验证返回已采集提示且不新增/覆盖记录
        payload["title"] = "316不锈钢车载保温杯便携水杯(升级版)"
        resp2 = self.client.post("/api/product_crawl/extension/collect/", payload, format="json")
        self.assertEqual(resp2.status_code, 200)
        body2 = resp2.json()
        self.assertEqual(body2["code"], "ERROR")
        self.assertIn("已经采集", body2["message"])
        self.assertEqual(
            CrawlProduct.objects.filter(source_product_id="987654321", is_delete=False).count(),
            1,
        )
        product.refresh_from_db()
        self.assertEqual(product.title, "316不锈钢车载保温杯便携水杯")

    def test_new_supplier_product_nested_payload_preserves_dynamic_attributes(self):
        # 1. 测试义乌购新版 { supplier, product } 采集上报结构（含非颜色/3维自定义属性）
        yiwugo_payload = {
            "user": "crawl_admin",
            "password": "password123",
            "spider_url": "https://www.yiwugo.com/product/detail/934567890.html",
            "spider_name": "yiwugo_cn",
            "supplier_platform": 8,
            "category_id": "保温杯壶",
            "supplier": {
                "name": "义乌优品百货商行",
                "telephone": "13800138000",
                "shopTags": ["实力商家", "源头工厂"],
                "mainProduct": "保温杯,水壶",
            },
            "product": {
                "title": "多功能车载加热水杯",
                "description": "<p>图文详情描述</p>",
                "picture": "https://img1.yiwugou.com/main_cup.jpg",
                "spuGallery": [
                    "https://img1.yiwugou.com/main_cup.jpg",
                    "https://img1.yiwugou.com/sub_cup.jpg",
                ],
                "skuList": [
                    {
                        "attributes": [
                            {"key": "材质", "value": "304不锈钢", "picture": "https://img1.yiwugou.com/304.jpg"},
                            {"key": "插头规格", "value": "欧规", "picture": ""},
                            {"key": "包装方式", "value": "彩盒装", "picture": ""},
                        ],
                        "price": 15.8,
                    },
                    {
                        "attributes": [
                            {"key": "材质", "value": "316不锈钢", "picture": "https://img1.yiwugou.com/316.jpg"},
                            {"key": "插头规格", "value": "美规", "picture": ""},
                            {"key": "包装方式", "value": "OPP袋", "picture": ""},
                        ],
                        "price": 18.8,
                    },
                ],
            },
        }
        resp_ywg = self.client.post("/api/product_crawl/extension/collect/", yiwugo_payload, format="json")
        self.assertEqual(resp_ywg.status_code, 200)
        ywg_data = resp_ywg.json()
        self.assertEqual(ywg_data["code"], "SUCCESS")
        ywg_prod = CrawlProduct.objects.get(id=ywg_data["data"]["id"])
        self.assertEqual(ywg_prod.spu, "YWG-934567890")
        self.assertEqual(
            ywg_prod.spec_definitions,
            [
                {"name": "材质", "values": ["304不锈钢", "316不锈钢"]},
                {"name": "插头规格", "values": ["欧规", "美规"]},
                {"name": "包装方式", "values": ["彩盒装", "OPP袋"]},
            ],
        )
        ywg_skus = list(ywg_prod.skus.filter(is_delete=False).order_by("sort"))
        self.assertEqual(len(ywg_skus), 2)
        self.assertEqual(
            ywg_skus[0].spec_attrs,
            {"材质": "304不锈钢", "插头规格": "欧规", "包装方式": "彩盒装"},
        )
        self.assertEqual(ywg_skus[0].sku_images, ["https://img1.yiwugou.com/304.jpg"])

        # 2. 测试 1688 单维度属性（不捏造“默认/标准装”）
        alibaba_payload = {
            "user": "crawl_admin",
            "password": "password123",
            "spider_url": "https://detail.1688.com/offer/950914201495.html",
            "spider_name": "1688",
            "supplier_platform": 1,
            "category_id": "日用百货",
            "supplier": {
                "name": "义乌市菌曼珠宝有限公司",
                "site": "https://winport.m.1688.com/page/index.html?memberId=b2b-2207692677336a2aac",
            },
            "product": {
                "title": "超闪！高级感少女粉色锆石戒指",
                "description": "https://itemcdn.tmall.com/1688offer/icoss5666955770393207bd42b108b",
                "picture": "https://cbu01.alicdn.com/img/ibank/main1.jpg",
                "spuGallery": [
                    "https://cbu01.alicdn.com/img/ibank/main1.jpg",
                    "https://cbu01.alicdn.com/img/ibank/main2.jpg",
                ],
                "price": 7.5,
                "spuId": 950914201495,
                "skuList": [
                    {
                        "attributes": [
                            {"key": "款式型号", "value": "J5909", "picture": "https://cbu01.alicdn.com/img/ibank/j5909.jpg"},
                        ],
                        "price": 3.96,
                        "picture": "https://cbu01.alicdn.com/img/ibank/j5909.jpg",
                        "stock": 98,
                    },
                ],
            },
        }
        resp_ali = self.client.post("/api/product_crawl/extension/collect/", alibaba_payload, format="json")
        self.assertEqual(resp_ali.status_code, 200)
        ali_data = resp_ali.json()
        self.assertEqual(ali_data["code"], "SUCCESS")
        ali_prod = CrawlProduct.objects.get(id=ali_data["data"]["id"])
        self.assertEqual(ali_prod.spu, "ALI-950914201495")
        self.assertEqual(ali_prod.spec_definitions, [{"name": "款式型号", "values": ["J5909"]}])
        ali_sku = ali_prod.skus.filter(is_delete=False).first()
        self.assertIsNotNone(ali_sku)
        self.assertEqual(ali_sku.spec_attrs, {"款式型号": "J5909"})
        self.assertEqual(ali_sku.sku_images, ["https://cbu01.alicdn.com/img/ibank/j5909.jpg"])
        self.assertEqual(ali_sku.goods_cost, 3.96)
        self.assertEqual(ali_sku.stock_qty, 98)

    def test_dynamic_variants_edit_and_claim_to_goods(self):
        self.client.force_authenticate(user=self.user)

        create_payload = {
            "spider_name": "yiwugo_cn",
            "spider_url": "https://www.yiwugo.com/product/detail/111222333.html",
            "spu": "YWG-111222333",
            "title": "创意陶瓷马克杯带盖勺礼盒装",
            "supplier_name": "义乌景德陶瓷档口",
            "shop_address": "国际商贸城四区3楼22110",
            "shop_contact": "13700001111",
            "goods_class": "保温杯壶",
            "goods_brand": "瓷韵坊",
            "goods_unit": "套",
            "goods_origin": "中国义乌",
            "goods_shape": "圆柱体",
            "cost": 18.0,
            "default_price": 32.0,
            "extra_images": [
                "https://img1.yiwugou.com/cup_main.jpg",
                "https://img1.yiwugou.com/cup_sub.jpg",
            ],
            "spec_definitions": [
                {"name": "颜色", "values": ["翡翠绿", "宝石蓝"]},
                {"name": "容量", "values": ["400ml"]},
                {"name": "包装", "values": ["礼盒装"]},
            ],
            "skus": [
                {
                    "sku_code": "YWG-111222333-翡翠绿-400ml-礼盒装",
                    "spec_attrs": {"颜色": "翡翠绿", "容量": "400ml", "包装": "礼盒装"},
                    "sku_images": ["https://img1.yiwugou.com/cup_green.jpg"],
                    "goods_cost": 18.0,
                    "goods_price": 32.0,
                    "goods_weight": 450,
                    "goods_w": 120,
                    "goods_d": 100,
                    "goods_h": 150,
                    "safety_stock": 15,
                },
                {
                    "sku_code": "YWG-111222333-宝石蓝-400ml-礼盒装",
                    "spec_attrs": {"颜色": "宝石蓝", "容量": "400ml", "包装": "礼盒装"},
                    "sku_images": ["https://img1.yiwugou.com/cup_blue.jpg"],
                    "goods_cost": 19.0,
                    "goods_price": 35.0,
                    "goods_weight": 450,
                    "goods_w": 120,
                    "goods_d": 100,
                    "goods_h": 150,
                    "safety_stock": 15,
                },
            ],
        }

        create_resp = self.client.post("/api/product_crawl/product/", create_payload, format="json")
        self.assertEqual(create_resp.status_code, 200)
        created_data = create_resp.json()["data"]
        product_id = created_data["id"]
        self.assertEqual(len(created_data["sku_list"]), 2)
        self.assertEqual(
            created_data["sku_list"][0]["spec_attrs"],
            {"颜色": "翡翠绿", "容量": "400ml", "包装": "礼盒装"},
        )

        # 一键认领入库至 Goods 商品管理
        claim_resp = self.client.post(
            "/api/product_crawl/product/claim/",
            {"ids": [product_id]},
            format="json",
        )
        self.assertEqual(claim_resp.status_code, 200)
        claim_body = claim_resp.json()
        self.assertEqual(claim_body["code"], 2000)
        self.assertEqual(claim_body["data"]["created_goods_count"], 2)

        # 验证商品管理字典补齐（颜色与规格属性不写入 goods_color / goods_specs 表）及完整 spec_attrs 透传
        self.assertTrue(Supplier.objects.filter(supplier_name="义乌景德陶瓷档口", is_delete=False).exists())
        self.assertTrue(GoodsBrand.objects.filter(goods_brand="瓷韵坊", is_delete=False).exists())
        self.assertTrue(GoodsUnit.objects.filter(goods_unit="套", is_delete=False).exists())
        self.assertFalse(GoodsColor.objects.filter(goods_color="翡翠绿", is_delete=False).exists())
        self.assertFalse(GoodsSpecs.objects.filter(goods_specs="容量:400ml / 包装:礼盒装", is_delete=False).exists())
        self.assertTrue(GoodsOrigin.objects.filter(goods_origin="中国义乌", is_delete=False).exists())

        goods_green = Goods.objects.get(goods_code="YWG-111222333-翡翠绿-400ml-礼盒装", is_delete=False)
        self.assertEqual(goods_green.spu, "YWG-111222333")
        self.assertEqual(goods_green.goods_color, "翡翠绿")
        self.assertEqual(goods_green.goods_specs, "容量:400ml / 包装:礼盒装")
        self.assertEqual(goods_green.spec_attrs, {"颜色": "翡翠绿", "容量": "400ml", "包装": "礼盒装"})
        self.assertEqual(goods_green.goods_image, "https://img1.yiwugou.com/cup_green.jpg")
        self.assertEqual(goods_green.goods_cost, 18.0)
        self.assertEqual(goods_green.goods_price, 32.0)

        product = CrawlProduct.objects.get(id=product_id)
        self.assertEqual(product.crawl_status, 2)
        self.assertEqual(product.claimed_count, 2)

    def test_extension_upload_image(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        png_bytes = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01"
            b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        uploaded = SimpleUploadedFile("sample.png", png_bytes, content_type="image/png")
        resp = self.client.post(
            "/api/product_crawl/extension/upload_image/",
            {"file": uploaded, "user": "crawl_admin", "password": "password123"},
            format="multipart",
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["code"], "SUCCESS")
        self.assertIn("/media/crawl/", body["url"])
        self.assertTrue(body["url"].endswith(".png"))

    def test_generate_skus_api_and_uniqueness(self):
        self.client.force_authenticate(user=self.user)

        # 1. 手动新增不传 skus 时，默认生成 {SPU}-{5位随机数}
        resp = self.client.post(
            "/api/product_crawl/product/",
            {
                "spider_name": "manual",
                "spu": "TESTSPU",
                "title": "单品默认SKU测试",
                "supplier_name": "测试供应商",
                "goods_class": "日用百货",
                "goods_unit": "件",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        created = resp.json()["data"]
        self.assertEqual(len(created["sku_list"]), 1)
        first_code = created["sku_list"][0]["sku_code"]
        self.assertRegex(first_code, r"^TESTSPU-\d{5}$")

        # 2. 一键生成接口：支持默认 SPU 前缀与自定义修改前缀，且不重复、不与已有记录冲突
        gen_resp = self.client.post(
            "/api/product_crawl/product/generate_skus/",
            {"prefix": "TESTSPU", "count": 20, "exclude_codes": [first_code]},
            format="json",
        )
        self.assertEqual(gen_resp.status_code, 200)
        gen_body = gen_resp.json()
        self.assertEqual(gen_body["code"], 2000)
        codes = gen_body["data"]["sku_codes"]
        self.assertEqual(len(codes), 20)
        self.assertEqual(len(set(codes)), 20)
        self.assertNotIn(first_code, codes)
        for c in codes:
            self.assertRegex(c, r"^TESTSPU-\d{5}$")

        # 自定义修改前缀（含尾部横线自动规范化）
        custom_resp = self.client.post(
            "/api/product_crawl/product/generate_skus/",
            {"prefix": "CUSTOM-PFX-", "count": 5},
            format="json",
        )
        self.assertEqual(custom_resp.status_code, 200)
        custom_body = custom_resp.json()
        self.assertEqual(custom_body["code"], 2000)
        self.assertEqual(custom_body["data"]["prefix"], "CUSTOM-PFX")
        custom_codes = custom_body["data"]["sku_codes"]
        self.assertEqual(len(set(custom_codes)), 5)
        for c in custom_codes:
            self.assertRegex(c, r"^CUSTOM-PFX-\d{5}$")

        # 3. 保存重复 SKU（同商品内重复）应报错拦截
        dup_resp = self.client.post(
            "/api/product_crawl/product/",
            {
                "spider_name": "manual",
                "spu": "DUPTEST",
                "title": "重复SKU校验测试",
                "supplier_name": "测试供应商",
                "skus": [
                    {"sku_code": "DUPTEST-12345", "spec_attrs": {"颜色": "红"}},
                    {"sku_code": "DUPTEST-12345", "spec_attrs": {"颜色": "蓝"}},
                ],
            },
            format="json",
        )
        self.assertEqual(dup_resp.json()["code"], 4000)

        # 4. 保存与已有其他商品冲突的 SKU 编码应报错拦截
        cross_dup_resp = self.client.post(
            "/api/product_crawl/product/",
            {
                "spider_name": "manual",
                "spu": "CROSSDUP",
                "title": "跨商品重复SKU校验",
                "supplier_name": "测试供应商",
                "skus": [
                    {"sku_code": first_code, "spec_attrs": {}},
                ],
            },
            format="json",
        )
        self.assertEqual(cross_dup_resp.json()["code"], 4000)
