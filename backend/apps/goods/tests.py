from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.goods.models import (
    Goods,
    GoodsBrand,
    GoodsClass,
    GoodsOrigin,
    GoodsSpecs,
    GoodsUnit,
    Supplier,
)
from apps.goods.views.filters import GoodsFilterSet
from apps.goods.views.serializers import GoodsSerializer


class GoodsBarcodeAndImageTests(TestCase):
    def setUp(self):
        Supplier.objects.create(
            supplier_name="测试供应商",
            supplier_city="深圳",
            supplier_address="南山区",
            supplier_contact="13800000000",
            supplier_manager="张三",
        )
        GoodsUnit.objects.create(goods_unit="件")
        GoodsClass.objects.create(goods_class="数码")
        GoodsBrand.objects.create(goods_brand="测试品牌")
        GoodsSpecs.objects.create(goods_specs="标准版")
        GoodsOrigin.objects.create(goods_origin="中国")

    def _base_payload(self, code="SKU-TEST-001"):
        return {
            "goods_code": code,
            "spu": "SPU-TEST",
            "goods_desc": "测试商品",
            "goods_supplier": "测试供应商",
            "goods_weight": 100,
            "goods_w": 10,
            "goods_d": 10,
            "goods_h": 10,
            "goods_unit": "件",
            "goods_class": "数码",
            "goods_brand": "测试品牌",
            "goods_specs": "标准版",
            "goods_origin": "中国",
            "goods_cost": 10,
            "goods_price": 20,
        }

    def test_barcode_and_default_first_main_image(self):
        payload = self._base_payload("SKU-IMG-001")
        payload["goods_barcode"] = " 6901234567890 "
        payload["goods_images"] = [
            "http://127.0.0.1:8000/media/platform/1.png",
            "http://127.0.0.1:8000/media/platform/2.png",
        ]
        serializer = GoodsSerializer(data=payload)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        goods = serializer.save()

        self.assertEqual(goods.goods_barcode, "6901234567890")
        self.assertEqual(goods.goods_images, payload["goods_images"])
        self.assertEqual(goods.goods_image, payload["goods_images"][0])

    def test_manual_main_image_override_and_fallback(self):
        payload = self._base_payload("SKU-IMG-002")
        img1 = "http://127.0.0.1:8000/media/platform/1.png"
        img2 = "http://127.0.0.1:8000/media/platform/2.png"
        payload["goods_images"] = [img1, img2]
        payload["goods_image"] = img2

        serializer = GoodsSerializer(data=payload)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        goods = serializer.save()
        self.assertEqual(goods.goods_image, img2)

        # Updating goods_images without old main image falls back to new first image
        img3 = "http://127.0.0.1:8000/media/platform/3.png"
        update_serializer = GoodsSerializer(
            instance=goods,
            data={"goods_images": [img1, img3], "goods_image": img2},
            partial=True,
        )
        self.assertTrue(update_serializer.is_valid(), update_serializer.errors)
        updated = update_serializer.save()
        self.assertEqual(updated.goods_image, img1)
        self.assertEqual(Goods.objects.get(id=goods.id).goods_image, img1)

    def test_image_gallery_endpoint(self):
        user_model = get_user_model()
        user = user_model.objects.create_user(username="gallery_tester", password="password123")
        Goods.objects.create(
            **self._base_payload("SKU-GAL-001"),
            goods_image="http://127.0.0.1:8000/media/platform/demo_gallery.png",
            goods_images=["http://127.0.0.1:8000/media/platform/demo_gallery.png"],
        )

        client = APIClient()
        client.force_authenticate(user=user)
        resp = client.get("/api/goods/image_gallery/", {"keyword": "demo_gallery"})
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["code"], 2000)
        urls = [item["url"] for item in body["data"]["list"]]
        self.assertTrue(any(u.endswith("/media/platform/demo_gallery.png") for u in urls))

    def test_multi_suppliers_create_update_and_filter(self):
        Supplier.objects.create(
            supplier_name="华南二号供应商",
            supplier_city="广州",
            supplier_address="天河区",
            supplier_contact="13900000000",
            supplier_manager="李四",
        )
        payload = self._base_payload("SKU-SUP-001")
        payload.pop("goods_supplier")
        payload["goods_suppliers"] = ["测试供应商", "华南二号供应商", "测试供应商"]

        serializer = GoodsSerializer(data=payload)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        goods = serializer.save()

        self.assertEqual(goods.goods_suppliers, ["测试供应商", "华南二号供应商"])
        self.assertEqual(goods.goods_supplier, "测试供应商, 华南二号供应商")

        # 编辑更新供应商
        update_serializer = GoodsSerializer(
            instance=goods,
            data={"goods_suppliers": ["华南二号供应商"]},
            partial=True,
        )
        self.assertTrue(update_serializer.is_valid(), update_serializer.errors)
        updated = update_serializer.save()
        self.assertEqual(updated.goods_suppliers, ["华南二号供应商"])
        self.assertEqual(updated.goods_supplier, "华南二号供应商")

        # 还原多供应商后测试过滤器
        Goods.objects.filter(id=goods.id).update(
            goods_suppliers=["测试供应商", "华南二号供应商"],
            goods_supplier="测试供应商, 华南二号供应商",
        )
        filtered = GoodsFilterSet(
            data={"goods_supplier": "华南二号供应商"},
            queryset=Goods.objects.filter(is_delete=False),
        ).qs
        self.assertTrue(filtered.filter(id=goods.id).exists())
