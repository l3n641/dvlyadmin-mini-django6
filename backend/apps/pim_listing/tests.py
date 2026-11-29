# -*- coding: utf-8 -*-

"""
@Remark: pim_listing 适配器与一键发布服务单元测试
"""
from datetime import timedelta
from decimal import Decimal
import sys
import types
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.goods.models import Goods
from apps.pim_listing.models import (
    ChannelAttributeMapping,
    ChannelCategorySchema,
    ChannelListing,
    ChannelListingVariant,
    ChannelShopConfig,
    ListingStatusChoices,
    MasterProductProfile,
    PlatformChoices,
    TargetTypeChoices,
)
from apps.stock.models import StockList
from apps.pim_listing.services import (
    AmazonAdapter,
    ListingValidationError,
    MeliAdapter,
    PlatformAPIError,
    PlatformAdapterFactory,
    PlatformNotImplementedError,
    PublishService,
    ShopeeAdapter,
)


def _mock_response(status_code=200, json_data=None):
    resp = MagicMock()
    resp.status_code = status_code
    resp.ok = 200 <= status_code < 300
    resp.json.return_value = json_data if json_data is not None else {}
    resp.text = str(json_data)
    return resp


class MeliAdapterTestCase(TestCase):
    def setUp(self):
        self.shop = ChannelShopConfig.objects.create(
            platform=PlatformChoices.MERCADO,
            shop_id="MLB_SHOP_001",
            shop_name="MeLi BR 主店",
            credentials={"access_token": "TEST_MELI_TOKEN"},
            is_active=True,
        )
        self.session = MagicMock()
        self.adapter = MeliAdapter(shop=self.shop, session=self.session)

    def test_predict_category(self):
        self.session.request.return_value = _mock_response(
            200,
            [
                {
                    "domain_id": "MLB-HAIR_DRYERS",
                    "domain_name": "Secadores de cabelo",
                    "category_id": "MLB1055",
                    "category_name": "Secadores de Cabelo",
                    "attributes": [],
                }
            ],
        )
        result = self.adapter.predict_category("Secador de cabelo profissional 110v")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["category_id"], "MLB1055")
        self.assertEqual(result[0]["domain_id"], "MLB-HAIR_DRYERS")
        args, kwargs = self.session.request.call_args
        self.assertIn("/sites/MLB/domain_discovery/search", kwargs["url"])
        self.assertEqual(kwargs["params"]["q"], "Secador de cabelo profissional 110v")

    def test_fetch_and_normalize_schema_filters_readonly_and_hidden(self):
        raw_attrs = [
            {
                "id": "BRAND",
                "name": "Marca",
                "value_type": "string",
                "tags": {"required": True},
                "values": [],
            },
            {
                "id": "VOLTAGE",
                "name": "Voltagem",
                "value_type": "list",
                "tags": {"allow_variations": True},
                "values": [
                    {"id": "198818", "name": "110V"},
                    {"id": "198819", "name": "220V"},
                ],
            },
            {
                "id": "POWER",
                "name": "Potência",
                "value_type": "number_unit",
                "tags": {},
                "allowed_units": [{"id": "W", "name": "W"}],
            },
            {
                "id": "IS_FOLDABLE",
                "name": "É dobrável",
                "value_type": "boolean",
                "tags": {},
            },
            {
                "id": "INTERNAL_ID",
                "name": "Internal",
                "value_type": "string",
                "tags": {"read_only": True},
            },
            {
                "id": "HIDDEN_META",
                "name": "Hidden",
                "value_type": "string",
                "tags": {"hidden": True},
            },
        ]
        self.session.request.return_value = _mock_response(200, raw_attrs)

        schema = self.adapter.fetch_and_normalize_schema("MLB1055")
        self.assertEqual(schema["platform"], "MERCADO")
        self.assertEqual(schema["category_id"], "MLB1055")

        req_ids = [f["id"] for f in schema["required_fields"]]
        var_ids = [f["id"] for f in schema["variation_fields"]]
        opt_ids = [f["id"] for f in schema["optional_fields"]]

        self.assertEqual(req_ids, ["BRAND"])
        self.assertEqual(schema["required_fields"][0]["type"], "text")
        self.assertTrue(schema["required_fields"][0]["is_required"])

        self.assertEqual(var_ids, ["VOLTAGE"])
        self.assertEqual(schema["variation_fields"][0]["type"], "select")
        self.assertEqual(len(schema["variation_fields"][0]["options"]), 2)

        self.assertEqual(opt_ids, ["POWER", "IS_FOLDABLE"])
        self.assertEqual(schema["optional_fields"][0]["type"], "number_unit")
        self.assertEqual(schema["optional_fields"][0]["units"], [{"id": "W", "name": "W"}])
        self.assertEqual(schema["optional_fields"][1]["type"], "boolean")

    def test_validate_before_publish_blocks_different_variant_prices(self):
        listing = ChannelListing.objects.create(
            shop=self.shop,
            platform=PlatformChoices.MERCADO,
            category_id="MLB1055",
            title="Secador de Cabelo Profissional",
            has_variations=True,
        )
        ChannelListingVariant.objects.create(
            listing=listing,
            target_type=TargetTypeChoices.SINGLE,
            target_sku="SKU-110V",
            seller_sku="SKU-110V",
            variant_attributes=[{"id": "VOLTAGE", "value_name": "110V"}],
            price=Decimal("129.90"),
            available_quantity=10,
        )
        ChannelListingVariant.objects.create(
            listing=listing,
            target_type=TargetTypeChoices.BUNDLE,
            target_sku="KIT-110V-ESCOVA",
            seller_sku="KIT-110V-ESCOVA",
            variant_attributes=[{"id": "VOLTAGE", "value_name": "Kit 110V"}],
            price=Decimal("179.90"),
            available_quantity=5,
        )

        with self.assertRaises(ListingValidationError) as ctx:
            self.adapter.validate_before_publish(listing)
        self.assertEqual(
            str(ctx.exception),
            "美客多传统变体不支持不同价格，请拆分为独立链接发布",
        )

    def test_publish_item_submits_item_and_plain_text_description(self):
        listing = ChannelListing.objects.create(
            shop=self.shop,
            platform=PlatformChoices.MERCADO,
            category_id="MLB1055",
            title="Secador de Cabelo Profissional 2000W",
            description="Secador potente ideal para uso diário.",
            pictures=["https://cdn.example.com/1.jpg"],
            has_variations=True,
            spu_attributes=[
                {"id": "BRAND", "value_name": "Generic"},
                {"id": "EMPTY_GTIN_REASON", "value_id": "17055160"},
            ],
            extra_config={"listing_type_id": "gold_pro"},
        )
        v1 = ChannelListingVariant.objects.create(
            listing=listing,
            target_type=TargetTypeChoices.SINGLE,
            target_sku="SKU-110V",
            seller_sku="SKU-110V",
            variant_attributes=[{"id": "VOLTAGE", "value_name": "110V"}],
            price=Decimal("149.90"),
            available_quantity=20,
            picture_url="https://cdn.example.com/v1.jpg",
        )
        v2 = ChannelListingVariant.objects.create(
            listing=listing,
            target_type=TargetTypeChoices.SINGLE,
            target_sku="SKU-220V",
            seller_sku="SKU-220V",
            variant_attributes=[{"id": "VOLTAGE", "value_name": "220V"}],
            price=Decimal("149.90"),
            available_quantity=15,
            picture_url="https://cdn.example.com/v2.jpg",
        )

        self.session.request.side_effect = [
            _mock_response(
                201,
                {
                    "id": "MLB99887766",
                    "variations": [
                        {"id": 111111, "seller_custom_field": "SKU-110V"},
                        {"id": 222222, "seller_custom_field": "SKU-220V"},
                    ],
                },
            ),
            _mock_response(201, {"plain_text": "Secador potente ideal para uso diário."}),
        ]

        self.adapter.validate_before_publish(listing)
        result = self.adapter.publish_item(listing)

        self.assertEqual(result["platform_item_id"], "MLB99887766")
        self.assertEqual(result["variant_ids"][str(v1.id)], "111111")
        self.assertEqual(result["variant_ids"][str(v2.id)], "222222")
        self.assertEqual(self.session.request.call_count, 2)

        first_call = self.session.request.call_args_list[0].kwargs
        second_call = self.session.request.call_args_list[1].kwargs
        self.assertTrue(first_call["url"].endswith("/items"))
        self.assertEqual(first_call["json"]["listing_type_id"], "gold_pro")
        self.assertEqual(len(first_call["json"]["variations"]), 2)
        self.assertTrue(second_call["url"].endswith("/items/MLB99887766/description"))
        self.assertEqual(
            second_call["json"],
            {"plain_text": "Secador potente ideal para uso diário."},
        )


class ShopeeAdapterTestCase(TestCase):
    def setUp(self):
        self.shop = ChannelShopConfig.objects.create(
            platform=PlatformChoices.SHOPEE,
            shop_id="88990011",
            shop_name="Shopee BR 旗舰店",
            credentials={
                "partner_id": 2001234,
                "partner_key": "secret_partner_key",
                "access_token": "shopee_access_token",
                "shop_id": 88990011,
            },
            is_active=True,
        )
        self.session = MagicMock()
        self.adapter = ShopeeAdapter(shop=self.shop, session=self.session)

    def test_fetch_and_normalize_attribute_tree(self):
        raw_tree = {
            "error": "",
            "message": "",
            "response": {
                "list": [
                    {
                        "category_id": 100630,
                        "attribute_tree": [
                            {
                                "attribute_id": 100234,
                                "mandatory": True,
                                "input_type": "DROP_DOWN",
                                "multi_lang": [
                                    {"language": "pt-BR", "value": "Voltagem"},
                                    {"language": "en", "value": "Voltage"},
                                ],
                                "attribute_value_list": [
                                    {
                                        "value_id": 501,
                                        "multi_lang": [{"language": "pt-BR", "value": "110V"}],
                                    },
                                    {
                                        "value_id": 502,
                                        "multi_lang": [{"language": "pt-BR", "value": "220V"}],
                                    },
                                ],
                            },
                            {
                                "attribute_id": 100999,
                                "mandatory": False,
                                "input_type": "TEXT_FILED",
                                "attribute_unit": ["W", "kW"],
                                "display_attribute_name": "Potência",
                                "attribute_value_list": [],
                            },
                        ],
                    }
                ]
            },
        }
        self.session.request.return_value = _mock_response(200, raw_tree)
        schema = self.adapter.fetch_and_normalize_schema("100630")

        self.assertEqual(schema["platform"], "SHOPEE")
        self.assertEqual(schema["category_id"], "100630")
        self.assertEqual(len(schema["required_fields"]), 1)
        self.assertEqual(schema["required_fields"][0]["id"], "100234")
        self.assertEqual(schema["required_fields"][0]["name"], "Voltagem")
        self.assertEqual(schema["required_fields"][0]["type"], "select")
        self.assertEqual(len(schema["optional_fields"]), 1)
        self.assertEqual(schema["optional_fields"][0]["type"], "number_unit")
        self.assertEqual(
            schema["optional_fields"][0]["units"],
            [{"id": "W", "name": "W"}, {"id": "kW", "name": "kW"}],
        )

    def test_publish_multi_variation_with_mixed_prices_and_bundles(self):
        profile = MasterProductProfile.objects.create(
            target_type=TargetTypeChoices.SINGLE,
            target_sku="DRYER-01",
            standard_title="Secador Profissional",
            weight_g=650,
            length_cm=Decimal("25.00"),
            width_cm=Decimal("18.00"),
            height_cm=Decimal("10.00"),
        )
        listing = ChannelListing.objects.create(
            shop=self.shop,
            platform=PlatformChoices.SHOPEE,
            category_id="100630",
            title="Secador de Cabelo Profissional + Opção Kit Escova",
            description="Descrição completa na Shopee BR",
            pictures=["https://cdn.example.com/main.jpg"],
            has_variations=True,
            extra_config={"days_to_ship": 3, "logistic_id": 90001},
        )
        v1 = ChannelListingVariant.objects.create(
            listing=listing,
            master_profile=profile,
            target_type=TargetTypeChoices.SINGLE,
            target_sku="DRYER-01",
            seller_sku="DRYER-01",
            variant_attributes=[{"id": "Opção", "value_name": "1x Secador"}],
            price=Decimal("119.90"),
            available_quantity=30,
            picture_url="https://cdn.example.com/single.jpg",
        )
        v2 = ChannelListingVariant.objects.create(
            listing=listing,
            target_type=TargetTypeChoices.BUNDLE,
            target_sku="KIT-DRYER-BRUSH",
            seller_sku="KIT-DRYER-BRUSH",
            variant_attributes=[{"id": "Opção", "value_name": "1x Secador + Escova"}],
            price=Decimal("159.90"),
            available_quantity=12,
            picture_url="https://cdn.example.com/kit.jpg",
        )

        self.session.request.side_effect = [
            _mock_response(200, {"error": "", "response": {"item_id": 77889900}}),
            _mock_response(
                200,
                {
                    "error": "",
                    "response": {
                        "item_id": 77889900,
                        "model": [
                            {"model_id": 30001, "model_sku": "DRYER-01"},
                            {"model_id": 30002, "model_sku": "KIT-DRYER-BRUSH"},
                        ],
                    },
                },
            ),
        ]

        self.adapter.validate_before_publish(listing)
        result = self.adapter.publish_item(listing)

        self.assertEqual(result["platform_item_id"], "77889900")
        self.assertEqual(result["variant_ids"][str(v1.id)], "30001")
        self.assertEqual(result["variant_ids"][str(v2.id)], "30002")

        tier_call = self.session.request.call_args_list[1].kwargs["json"]
        self.assertEqual(tier_call["item_id"], 77889900)
        self.assertEqual(len(tier_call["tier_variation"]), 1)
        self.assertEqual(tier_call["tier_variation"][0]["name"], "Opção")
        self.assertEqual(len(tier_call["model"]), 2)
        self.assertEqual(tier_call["model"][0]["original_price"], 119.9)
        self.assertEqual(tier_call["model"][1]["original_price"], 159.9)


class AmazonAdapterStubTestCase(TestCase):
    def test_stub_methods_raise_not_implemented(self):
        adapter = PlatformAdapterFactory.get_adapter(PlatformChoices.AMAZON)
        self.assertIsInstance(adapter, AmazonAdapter)
        with self.assertRaises(PlatformNotImplementedError):
            adapter.predict_category("Secador")
        with self.assertRaises(PlatformNotImplementedError):
            adapter.fetch_and_normalize_schema("HAIR_DRYER")


class PublishServiceTestCase(TestCase):
    def setUp(self):
        self.shop = ChannelShopConfig.objects.create(
            platform=PlatformChoices.SHOPEE,
            shop_id="SHP-BR-01",
            shop_name="Shopee BR Store",
            credentials={
                "partner_id": 1001,
                "partner_key": "key",
                "access_token": "tok",
                "shop_id": 123456,
            },
            is_active=True,
        )
        self.listing = ChannelListing.objects.create(
            shop=self.shop,
            platform=PlatformChoices.SHOPEE,
            category_id="100630",
            title="Kit Secador + Escova",
            has_variations=True,
        )
        self.v_single = ChannelListingVariant.objects.create(
            listing=self.listing,
            target_type=TargetTypeChoices.SINGLE,
            target_sku="WMS-SKU-01",
            seller_sku="SELL-SKU-01",
            variant_attributes=[{"id": "Opção", "value_name": "Unitário"}],
            price=Decimal("99.90"),
            available_quantity=50,
        )
        self.v_bundle = ChannelListingVariant.objects.create(
            listing=self.listing,
            target_type=TargetTypeChoices.BUNDLE,
            target_sku="BOM-KIT-01",
            seller_sku="SELL-KIT-01",
            variant_attributes=[{"id": "Opção", "value_name": "Kit 2un"}],
            price=Decimal("169.90"),
            available_quantity=20,
        )

    def test_publish_success_updates_db_and_writes_oms_platform_sku_mapping(self):
        fake_adapter = MagicMock()
        fake_adapter.validate_before_publish.return_value = None
        fake_adapter.publish_item.return_value = {
            "platform_item_id": "SHP-ITEM-9001",
            "variant_ids": {
                str(self.v_single.id): "MOD-101",
                str(self.v_bundle.id): "MOD-102",
            },
            "variant_ids_by_sku": {
                "SELL-SKU-01": "MOD-101",
                "SELL-KIT-01": "MOD-102",
            },
        }

        # 模拟 oms_analytics.models.PlatformSkuMapping 模块存在时的自动闭环写入
        fake_mapping_model = MagicMock()
        fake_oms_pkg = types.ModuleType("oms_analytics")
        fake_oms_models = types.ModuleType("oms_analytics.models")
        fake_oms_models.PlatformSkuMapping = fake_mapping_model

        with patch.dict(
            sys.modules,
            {"oms_analytics": fake_oms_pkg, "oms_analytics.models": fake_oms_models},
        ):
            result = PublishService.publish(self.listing, adapter=fake_adapter)

        self.listing.refresh_from_db()
        self.v_single.refresh_from_db()
        self.v_bundle.refresh_from_db()

        self.assertEqual(self.listing.status, ListingStatusChoices.PUBLISHED)
        self.assertEqual(self.listing.platform_item_id, "SHP-ITEM-9001")
        self.assertEqual(self.listing.error_message, "")
        self.assertEqual(self.v_single.platform_variation_id, "MOD-101")
        self.assertEqual(self.v_bundle.platform_variation_id, "MOD-102")
        self.assertEqual(result["sku_mappings_synced"], 2)

        self.assertEqual(fake_mapping_model.objects.update_or_create.call_count, 2)
        calls = fake_mapping_model.objects.update_or_create.call_args_list
        self.assertEqual(
            calls[0].kwargs,
            {
                "platform": PlatformChoices.SHOPEE,
                "shop_id": "SHP-BR-01",
                "platform_sku": "SELL-SKU-01",
                "defaults": {"target_type": TargetTypeChoices.SINGLE, "target_sku": "WMS-SKU-01"},
            },
        )
        self.assertEqual(
            calls[1].kwargs,
            {
                "platform": PlatformChoices.SHOPEE,
                "shop_id": "SHP-BR-01",
                "platform_sku": "SELL-KIT-01",
                "defaults": {"target_type": TargetTypeChoices.BUNDLE, "target_sku": "BOM-KIT-01"},
            },
        )

    def test_publish_api_failure_marks_listing_failed_and_records_error(self):
        fake_adapter = MagicMock()
        fake_adapter.validate_before_publish.return_value = None
        fake_adapter.publish_item.side_effect = PlatformAPIError("Shopee rate limit exceeded")

        with self.assertRaises(PlatformAPIError):
            PublishService.publish(self.listing, adapter=fake_adapter)

        self.listing.refresh_from_db()
        self.assertEqual(self.listing.status, ListingStatusChoices.FAILED)
        self.assertIn("Shopee rate limit exceeded", self.listing.error_message)


class PimListingAPITestCase(TestCase):
    """
    验证 pim.md 第四章全部 6 组核心 DRF 接口
    """

    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create(
            username="pim_admin",
            is_superuser=True,
            is_staff=True,
            is_active=True,
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

        self.meli_shop = ChannelShopConfig.objects.create(
            platform=PlatformChoices.MERCADO,
            shop_id="MLB-SHOP-99",
            shop_name="MeLi BR 官方店",
            credentials={"access_token": "MELI_TOKEN"},
            is_active=True,
        )

    def test_profiles_crud_and_bundle_bom_auto_calculation(self):
        # 准备仓库商品克重与库存（木桶效应：子件A库存25/2=12套，子件B库存8/1=8套 -> 最大8套；克重=300*2+150*1=750g）
        Goods.objects.create(
            goods_code="CHILD-A",
            goods_desc="Secador",
            goods_supplier="SUP",
            goods_weight=300,
            goods_unit="PCS",
            goods_class="ELEC",
            goods_brand="BR",
            goods_specs="STD",
            goods_origin="CN",
        )
        Goods.objects.create(
            goods_code="CHILD-B",
            goods_desc="Escova",
            goods_supplier="SUP",
            goods_weight=150,
            goods_unit="PCS",
            goods_class="ELEC",
            goods_brand="BR",
            goods_specs="STD",
            goods_origin="CN",
        )
        StockList.objects.create(goods_code="CHILD-A", can_order_stock=25, on_hand_stock=25)
        StockList.objects.create(goods_code="CHILD-B", can_order_stock=8, on_hand_stock=8)

        fake_bom_model = MagicMock()
        fake_bom_model.objects.filter.return_value = [
            types.SimpleNamespace(bundle_sku="KIT-DRYER-01", child_sku="CHILD-A", quantity=2),
            types.SimpleNamespace(bundle_sku="KIT-DRYER-01", child_sku="CHILD-B", quantity=1),
        ]
        fake_oms_pkg = types.ModuleType("oms_analytics")
        fake_oms_models = types.ModuleType("oms_analytics.models")
        fake_oms_models.ProductBundleBOM = fake_bom_model

        with patch.dict(
            sys.modules,
            {"oms_analytics": fake_oms_pkg, "oms_analytics.models": fake_oms_models},
        ):
            resp = self.client.post(
                "/api/pim/profiles/",
                data={
                    "target_type": TargetTypeChoices.BUNDLE,
                    "target_sku": "KIT-DRYER-01",
                    "standard_title": "Kit 2x Secador + 1x Escova",
                    "brand_name": "Philco",
                    "common_attributes": {"color": "Preto", "voltage": "110V"},
                },
                format="json",
            )
            self.assertEqual(resp.status_code, 200)
            body = resp.json()
            self.assertEqual(body["code"], 2000)
            self.assertEqual(body["data"]["weight_g"], 750)
            self.assertEqual(body["data"]["bom_calculated_weight_g"], 750)
            self.assertEqual(body["data"]["max_sellable_qty"], 8)

            profile_id = body["data"]["id"]
            put_resp = self.client.put(
                f"/api/pim/profiles/{profile_id}/",
                data={
                    "target_type": TargetTypeChoices.BUNDLE,
                    "target_sku": "KIT-DRYER-01",
                    "standard_title": "Kit Secador Atualizado",
                    "brand_name": "Philco",
                    "weight_g": 780,
                },
                format="json",
            )
            self.assertEqual(put_resp.status_code, 200)
            self.assertEqual(put_resp.json()["data"]["standard_title"], "Kit Secador Atualizado")
            self.assertEqual(put_resp.json()["data"]["weight_g"], 780)

    def test_category_predict_endpoint(self):
        fake_adapter = MagicMock()
        fake_adapter.predict_category.return_value = [
            {"category_id": "MLB1055", "category_name": "Secadores de Cabelo"}
        ]
        with patch("apps.pim_listing.views.category.PlatformAdapterFactory.get_adapter", return_value=fake_adapter):
            resp = self.client.get(
                "/api/pim/categories/predict/",
                {"platform": "MERCADO", "q": "Secador de cabelo"},
            )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["code"], 2000)
        self.assertEqual(body["data"]["categories"][0]["category_id"], "MLB1055")

    def test_category_schema_7day_cache_and_attribute_mapping_prefill(self):
        profile = MasterProductProfile.objects.create(
            target_type=TargetTypeChoices.SINGLE,
            target_sku="SKU-PREFILL-01",
            standard_title="Secador Preto 110V",
            brand_name="Mondial",
            common_attributes={"color": "Preto", "voltage": "110V"},
        )
        ChannelAttributeMapping.objects.create(
            platform=PlatformChoices.MERCADO,
            category_id="MLB1055",
            local_field_key="brand_name",
            platform_attr_id="BRAND",
        )
        ChannelAttributeMapping.objects.create(
            platform=PlatformChoices.MERCADO,
            category_id="MLB1055",
            local_field_key="common_attributes.color",
            platform_attr_id="COLOR",
            value_mapping={"Preto": "52049"},
        )
        ChannelAttributeMapping.objects.create(
            platform=PlatformChoices.MERCADO,
            category_id="MLB1055",
            local_field_key="",
            platform_attr_id="WARRANTY_TYPE",
            default_value="Garantia do vendedor",
        )

        mock_normalized = {
            "platform": "MERCADO",
            "category_id": "MLB1055",
            "required_fields": [
                {"id": "BRAND", "name": "Marca", "type": "text", "options": [], "units": [], "is_required": True}
            ],
            "variation_fields": [],
            "optional_fields": [],
        }
        fake_adapter = MagicMock()
        fake_adapter.fetch_schema_with_raw.return_value = ([{"id": "BRAND"}], mock_normalized)

        with patch("apps.pim_listing.services.schema_service.PlatformAdapterFactory.get_adapter", return_value=fake_adapter):
            # 1) 首次调用：穿透至适配器并落库缓存
            resp1 = self.client.get(
                "/api/pim/categories/schema/",
                {"platform": "MERCADO", "category_id": "MLB1055", "profile_id": str(profile.id)},
            )
            self.assertEqual(resp1.status_code, 200)
            data1 = resp1.json()["data"]
            self.assertFalse(data1["from_cache"])
            self.assertEqual(data1["normalized_schema"], mock_normalized)
            self.assertEqual(
                data1["prefilled_values"],
                {
                    "BRAND": "Mondial",
                    "COLOR": "52049",
                    "WARRANTY_TYPE": "Garantia do vendedor",
                },
            )
            self.assertEqual(fake_adapter.fetch_schema_with_raw.call_count, 1)

            # 2) 7 天内再次调用：命中缓存，不再请求平台接口
            resp2 = self.client.get(
                "/api/pim/categories/schema/",
                {"platform": "MERCADO", "category_id": "MLB1055", "profile_id": str(profile.id)},
            )
            self.assertTrue(resp2.json()["data"]["from_cache"])
            self.assertEqual(fake_adapter.fetch_schema_with_raw.call_count, 1)

            # 3) 缓存超过 7 天：自动触发刷新
            ChannelCategorySchema.objects.filter(
                platform=PlatformChoices.MERCADO,
                category_id="MLB1055",
            ).update(synced_at=timezone.now() - timedelta(days=8))

            resp3 = self.client.get(
                "/api/pim/categories/schema/",
                {"platform": "MERCADO", "category_id": "MLB1055"},
            )
            self.assertFalse(resp3.json()["data"]["from_cache"])
            self.assertEqual(resp3.json()["data"]["prefilled_values"], {})
            self.assertEqual(fake_adapter.fetch_schema_with_raw.call_count, 2)

    def test_listings_nested_crud_publish_and_split_to_singles(self):
        # 1) 创建含 2 个不同价格变体的美客多草稿
        create_resp = self.client.post(
            "/api/pim/listings/",
            data={
                "shop": str(self.meli_shop.id),
                "platform": PlatformChoices.MERCADO,
                "category_id": "MLB1055",
                "title": "Secador Profissional 2000W",
                "description": "Descrição do produto",
                "pictures": ["https://cdn.example.com/main.jpg"],
                "has_variations": True,
                "spu_attributes": [{"id": "BRAND", "value_name": "Mondial"}],
                "extra_config": {"listing_type_id": "gold_special"},
                "variants": [
                    {
                        "target_type": TargetTypeChoices.SINGLE,
                        "target_sku": "DRYER-110V",
                        "variant_attributes": [{"id": "VOLTAGE", "value_name": "110V"}],
                        "price": "129.90",
                        "available_quantity": 20,
                        "picture_url": "https://cdn.example.com/110v.jpg",
                    },
                    {
                        "target_type": TargetTypeChoices.BUNDLE,
                        "target_sku": "KIT-DRYER-220V",
                        "seller_sku": "KIT-220V",
                        "variant_attributes": [{"id": "VOLTAGE", "value_name": "Kit 220V"}],
                        "price": "179.90",
                        "available_quantity": 10,
                        "picture_url": "https://cdn.example.com/kit.jpg",
                    },
                ],
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, 200)
        created = create_resp.json()["data"]
        listing_id = created["id"]
        self.assertEqual(len(created["variants"]), 2)
        # seller_sku 未传时自动默认等于 target_sku
        self.assertEqual(created["variants"][0]["seller_sku"], "DRYER-110V")

        # 2) 直接调用发布接口 -> 触发美客多不同价变体拦截
        blocked_resp = self.client.post(f"/api/pim/listings/{listing_id}/publish/")
        self.assertEqual(blocked_resp.status_code, 200)
        self.assertEqual(blocked_resp.json()["code"], 400)
        self.assertEqual(
            blocked_resp.json()["msg"],
            "美客多传统变体不支持不同价格，请拆分为独立链接发布",
        )

        # 3) 调用 split-to-singles 一键裂变为 2 条独立单品/组合装草稿
        split_resp = self.client.post(f"/api/pim/listings/{listing_id}/split-to-singles/", data={}, format="json")
        self.assertEqual(split_resp.status_code, 200)
        split_body = split_resp.json()
        self.assertEqual(split_body["code"], 2000)
        self.assertEqual(split_body["data"]["created_count"], 2)
        split_listings = split_body["data"]["listings"]
        self.assertFalse(split_listings[0]["has_variations"])
        self.assertFalse(split_listings[1]["has_variations"])
        self.assertEqual(len(split_listings[0]["variants"]), 1)
        self.assertEqual(len(split_listings[1]["variants"]), 1)
        self.assertEqual(split_listings[0]["pictures"][0], "https://cdn.example.com/110v.jpg")
        self.assertEqual(split_listings[1]["variants"][0]["target_type"], TargetTypeChoices.BUNDLE)
        # 变体属性已合并到单品草稿的 spu_attributes 中
        split0_attr_ids = [a["id"] for a in split_listings[0]["spu_attributes"]]
        self.assertIn("BRAND", split0_attr_ids)
        self.assertIn("VOLTAGE", split0_attr_ids)

        # 4) 嵌套更新原草稿（保留第 1 个变体改价并移除第 2 个变体）
        v1_id = created["variants"][0]["id"]
        update_resp = self.client.put(
            f"/api/pim/listings/{listing_id}/",
            data={
                "shop": str(self.meli_shop.id),
                "platform": PlatformChoices.MERCADO,
                "category_id": "MLB1055",
                "title": "Secador Profissional 2000W Atualizado",
                "has_variations": False,
                "variants": [
                    {
                        "id": v1_id,
                        "target_type": TargetTypeChoices.SINGLE,
                        "target_sku": "DRYER-110V",
                        "seller_sku": "DRYER-110V",
                        "price": "139.90",
                        "available_quantity": 25,
                    }
                ],
            },
            format="json",
        )
        self.assertEqual(update_resp.status_code, 200)
        updated = update_resp.json()["data"]
        self.assertEqual(len(updated["variants"]), 1)
        self.assertEqual(updated["variants"][0]["id"], v1_id)
        self.assertEqual(updated["variants"][0]["price"], "139.90")

        # 5) 模拟发布成功接口返回
        with patch(
            "apps.pim_listing.views.listing.PublishService.publish",
            return_value={
                "listing_id": listing_id,
                "platform": PlatformChoices.MERCADO,
                "platform_item_id": "MLB12345678",
                "status": ListingStatusChoices.PUBLISHED,
                "variant_ids": {},
                "sku_mappings_synced": 1,
            },
        ):
            pub_resp = self.client.post(f"/api/pim/listings/{listing_id}/publish/")
        self.assertEqual(pub_resp.status_code, 200)
        self.assertEqual(pub_resp.json()["code"], 2000)
        self.assertEqual(pub_resp.json()["data"]["platform_item_id"], "MLB12345678")

    def test_shop_management_crud_meta_sync_and_reauthorize(self):
        # 1) 模仿 UpSeller 添加店铺：仅传 shop_type(1/2/3)、site、shop_name、sync_platform_warehouse_order
        resp_meli = self.client.post(
            "/api/pim/shops/",
            data={
                "shop_type": 1,
                "site": "MLA",
                "shop_name": "test",
                "sync_platform_warehouse_order": True,
            },
            format="json",
        )
        self.assertEqual(resp_meli.status_code, 200)
        body_meli = resp_meli.json()
        self.assertEqual(body_meli["code"], 2000)
        shop_meli = body_meli["data"]
        self.assertEqual(shop_meli["shop_type"], 1)
        self.assertEqual(shop_meli["platform"], PlatformChoices.MERCADO)
        self.assertEqual(shop_meli["site"], "MLA")
        self.assertEqual(shop_meli["site_name"], "阿根廷")
        self.assertTrue(shop_meli["shop_id"].startswith("MLA_"))
        self.assertTrue(shop_meli["sync_platform_warehouse_order"])

        # 2) 新增 Shopee (2) 与 Amazon (3) 店铺
        resp_shopee = self.client.post(
            "/api/pim/shops/",
            data={
                "shop_type": 2,
                "site": "BR",
                "shop_name": "Shopee BR 巴西测试店",
                "sync_platform_warehouse_order": False,
            },
            format="json",
        )
        self.assertEqual(resp_shopee.json()["code"], 2000)
        self.assertEqual(resp_shopee.json()["data"]["platform"], PlatformChoices.SHOPEE)
        self.assertEqual(resp_shopee.json()["data"]["shop_type"], 2)

        resp_amazon = self.client.post(
            "/api/pim/shops/",
            data={
                "shop_type": 3,
                "site": "US",
                "shop_name": "Amazon US 主店",
            },
            format="json",
        )
        self.assertEqual(resp_amazon.json()["code"], 2000)
        self.assertEqual(resp_amazon.json()["data"]["platform"], PlatformChoices.AMAZON)
        self.assertEqual(resp_amazon.json()["data"]["shop_type"], 3)

        # 3) 店铺类型与平台不一致时应拦截
        bad_resp = self.client.post(
            "/api/pim/shops/",
            data={
                "shop_type": 2,
                "platform": PlatformChoices.AMAZON,
                "site": "BR",
                "shop_name": "冲突店铺",
            },
            format="json",
        )
        self.assertEqual(bad_resp.json()["code"], 4000)

        # 4) 按 shop_type 筛选列表
        list_resp = self.client.get("/api/pim/shops/", {"shop_type": 2})
        self.assertEqual(list_resp.json()["code"], 2000)
        self.assertEqual(list_resp.json()["data"]["total"], 1)
        self.assertEqual(list_resp.json()["data"]["data"][0]["shop_name"], "Shopee BR 巴西测试店")

        # 5) meta 统计接口
        meta_resp = self.client.get("/api/pim/shops/meta/")
        self.assertEqual(meta_resp.json()["code"], 2000)
        meta_data = meta_resp.json()["data"]
        self.assertEqual(meta_data["total"], 4)  # setUp 中 1 个 + 新增 3 个
        counts = {item["value"]: item["count"] for item in meta_data["shop_types"]}
        self.assertEqual(counts, {1: 2, 2: 1, 3: 1})

        # 6) 切换平台仓订单同步开关 & 重新授权
        shop_id = shop_meli["id"]
        toggle_resp = self.client.post(
            f"/api/pim/shops/{shop_id}/toggle-sync/",
            data={"sync_platform_warehouse_order": False},
            format="json",
        )
        self.assertEqual(toggle_resp.json()["code"], 2000)
        self.assertFalse(toggle_resp.json()["data"]["sync_platform_warehouse_order"])

        reauth_resp = self.client.post(f"/api/pim/shops/{shop_id}/reauthorize/")
        self.assertEqual(reauth_resp.json()["code"], 2000)
        self.assertEqual(reauth_resp.json()["data"]["auth_status"], "AUTHORIZED")
        self.assertIsNotNone(reauth_resp.json()["data"]["auth_expires_at"])

    def test_meli_oauth_full_flow_callback_exchange_and_token_refresh(self):
        # 1) 未配置 OAuth 应用时发起授权，应返回 oauth_not_configured
        unconf_resp = self.client.post(
            "/api/pim/oauth/mercado/authorize-url/",
            data={"site": "MLA", "shop_name": "MeLi AR 主店"},
            format="json",
        )
        self.assertEqual(unconf_resp.json()["code"], 400)
        self.assertEqual(unconf_resp.json()["data"]["error_code"], "oauth_not_configured")

        # 2) 保存美客多 OAuth 应用配置并校验密钥脱敏
        save_cfg = self.client.put(
            "/api/pim/oauth/mercado/config/",
            data={
                "app_id": "1234567890",
                "client_secret": "meli_secret_abcdef",
                "redirect_uri": "https://erp.example.com/api/pim/oauth/mercado/callback/",
                "use_pkce": True,
            },
            format="json",
        )
        self.assertEqual(save_cfg.json()["code"], 2000)
        cfg_data = save_cfg.json()["data"]
        self.assertTrue(cfg_data["is_configured"])
        self.assertEqual(cfg_data["app_id"], "1234567890")
        self.assertNotIn("client_secret", cfg_data)
        self.assertTrue(cfg_data["client_secret_masked"].endswith("cdef"))

        # 3) 生成阿根廷站 MLA OAuth 授权链接（校验站点域名与 PKCE 参数）
        auth_resp = self.client.post(
            "/api/pim/oauth/mercado/authorize-url/",
            data={
                "site": "MLA",
                "shop_name": "阿根廷官方主店",
                "sync_platform_warehouse_order": True,
                "frontend_origin": "https://erp.example.com",
            },
            format="json",
        )
        self.assertEqual(auth_resp.json()["code"], 2000)
        auth_data = auth_resp.json()["data"]
        self.assertIn("https://auth.mercadolibre.com.ar/authorization?", auth_data["authorize_url"])
        self.assertIn("client_id=1234567890", auth_data["authorize_url"])
        self.assertIn("code_challenge=", auth_data["authorize_url"])
        self.assertIn("code_challenge_method=S256", auth_data["authorize_url"])
        self.assertEqual(auth_data["shop"]["auth_status"], "PENDING")
        state = auth_data["state"]
        shop_pk = auth_data["shop"]["id"]

        # 4) 模拟 Mercado Libre 浏览器无认证回调（GET /callback/?code=...&state=...）
        anon_client = APIClient()
        mock_http = MagicMock()
        mock_http.post.return_value = _mock_response(
            200,
            {
                "access_token": "APP_USR-TOKEN-001",
                "token_type": "Bearer",
                "expires_in": 21600,
                "scope": "offline_access read write",
                "user_id": 99887766,
                "refresh_token": "TG-REFRESH-001",
            },
        )
        mock_http.get.return_value = _mock_response(
            200,
            {
                "id": 99887766,
                "nickname": "TIENDA_AR_OFICIAL",
                "site_id": "MLA",
                "permalink": "https://perfil.mercadolibre.com.ar/TIENDA_AR_OFICIAL",
            },
        )

        with patch("apps.pim_listing.services.meli_oauth.requests.Session", return_value=mock_http):
            cb_resp = anon_client.get(
                "/api/pim/oauth/mercado/callback/",
                {"code": "TG-AUTH-CODE-123", "state": state},
            )
        self.assertEqual(cb_resp.status_code, 200)
        html_body = cb_resp.content.decode("utf-8")
        self.assertIn("PIM_MELI_OAUTH_RESULT", html_body)
        self.assertIn("TIENDA_AR_OFICIAL", html_body)

        # 验证 PKCE code_verifier 已随 token 请求发送
        token_post_data = mock_http.post.call_args.kwargs["data"]
        self.assertEqual(token_post_data["grant_type"], "authorization_code")
        self.assertEqual(token_post_data["code"], "TG-AUTH-CODE-123")
        self.assertTrue(bool(token_post_data.get("code_verifier")))

        # 验证数据库店铺记录已更新为已授权且同步真实卖家 ID
        shop_obj = ChannelShopConfig.objects.get(id=shop_pk)
        self.assertEqual(shop_obj.auth_status, "AUTHORIZED")
        self.assertEqual(shop_obj.shop_id, "99887766")
        self.assertEqual(shop_obj.credentials["access_token"], "APP_USR-TOKEN-001")
        self.assertEqual(shop_obj.credentials["refresh_token"], "TG-REFRESH-001")
        self.assertEqual(shop_obj.credentials["nickname"], "TIENDA_AR_OFICIAL")

        # 一次性 state 已被消费，重放回调应失败
        replay_resp = anon_client.get(
            "/api/pim/oauth/mercado/callback/",
            {"code": "TG-AUTH-CODE-123", "state": state},
        )
        self.assertIn("授权失败", replay_resp.content.decode("utf-8"))

        # 5) 刷新令牌（Token Rotation）：新 refresh_token 必须覆盖旧值
        mock_refresh_http = MagicMock()
        mock_refresh_http.post.return_value = _mock_response(
            200,
            {
                "access_token": "APP_USR-TOKEN-002",
                "token_type": "Bearer",
                "expires_in": 21600,
                "user_id": 99887766,
                "refresh_token": "TG-REFRESH-002",
            },
        )
        with patch("apps.pim_listing.services.meli_oauth.requests.Session", return_value=mock_refresh_http):
            ref_resp = self.client.post(f"/api/pim/shops/{shop_pk}/refresh-token/")
        self.assertEqual(ref_resp.json()["code"], 2000)
        shop_obj.refresh_from_db()
        self.assertEqual(shop_obj.credentials["access_token"], "APP_USR-TOKEN-002")
        self.assertEqual(shop_obj.credentials["refresh_token"], "TG-REFRESH-002")

        # 6) 模拟已有店铺重新授权 + 手动粘贴完整回调 URL 换取令牌
        reauth_url_resp = self.client.post(
            "/api/pim/oauth/mercado/authorize-url/",
            data={"shop_pk": shop_pk, "site": "MLB"},
            format="json",
        )
        self.assertEqual(reauth_url_resp.json()["code"], 2000)
        self.assertIn("https://auth.mercadolivre.com.br/authorization?", reauth_url_resp.json()["data"]["authorize_url"])
        state2 = reauth_url_resp.json()["data"]["state"]

        mock_http2 = MagicMock()
        mock_http2.post.return_value = _mock_response(
            200,
            {
                "access_token": "APP_USR-TOKEN-003",
                "token_type": "Bearer",
                "expires_in": 21600,
                "user_id": 99887766,
                "refresh_token": "TG-REFRESH-003",
            },
        )
        mock_http2.get.return_value = _mock_response(200, {"id": 99887766, "nickname": "LOJA_BR", "site_id": "MLB"})
        with patch("apps.pim_listing.services.meli_oauth.requests.Session", return_value=mock_http2):
            ex_resp = self.client.post(
                "/api/pim/oauth/mercado/exchange/",
                data={"code": f"https://erp.example.com/api/pim/oauth/mercado/callback/?code=TG-MANUAL-999&state={state2}"},
                format="json",
            )
        self.assertEqual(ex_resp.json()["code"], 2000)
        self.assertEqual(ex_resp.json()["data"]["nickname"], "LOJA_BR")
        shop_obj.refresh_from_db()
        self.assertEqual(shop_obj.credentials["access_token"], "APP_USR-TOKEN-003")
        self.assertEqual(shop_obj.site, "MLB")

    def test_profile_goods_search_and_bom_items_single_vs_bundle(self):
        Goods.objects.create(
            goods_code="SKU-A01",
            spu="SPU-DRYER",
            goods_desc="吹风机单品黑色",
            goods_supplier="SUP",
            goods_weight=400,
            goods_cost=22.5,
            goods_unit="PCS",
            goods_class="ELEC",
            goods_brand="Mondial",
            goods_specs="STD",
            goods_origin="CN",
            goods_image="https://cdn.example.com/a1.jpg",
            goods_images=["https://cdn.example.com/a1.jpg", "https://cdn.example.com/a2.jpg"],
        )
        Goods.objects.create(
            goods_code="SKU-B02",
            spu="SPU-BRUSH",
            goods_desc="造型梳子配件",
            goods_supplier="SUP",
            goods_weight=120,
            goods_cost=8.0,
            goods_unit="PCS",
            goods_class="ELEC",
            goods_brand="Mondial",
            goods_specs="STD",
            goods_origin="CN",
            goods_image="https://cdn.example.com/b1.jpg",
        )
        StockList.objects.create(goods_code="SKU-A01", can_order_stock=30, on_hand_stock=30)
        StockList.objects.create(goods_code="SKU-B02", can_order_stock=15, on_hand_stock=15)

        # 1) 按 SKU / SPU / 标题搜索 goods
        by_sku = self.client.get("/api/pim/profiles/goods-search/", {"search_field": "sku", "keyword": "SKU-A01"})
        self.assertEqual(by_sku.json()["code"], 2000)
        self.assertEqual(by_sku.json()["data"]["total"], 1)
        g_item = by_sku.json()["data"]["data"][0]
        self.assertEqual(g_item["available_stock"], 30)
        self.assertEqual(
            g_item["goods_images"],
            ["https://cdn.example.com/a1.jpg", "https://cdn.example.com/a2.jpg"],
        )

        by_spu = self.client.get("/api/pim/profiles/goods-search/", {"search_field": "spu", "keyword": "SPU-BRUSH"})
        self.assertEqual(by_spu.json()["data"]["total"], 1)
        self.assertEqual(by_spu.json()["data"]["data"][0]["goods_code"], "SKU-B02")

        by_title = self.client.get("/api/pim/profiles/goods-search/", {"search_field": "title", "keyword": "吹风机"})
        self.assertEqual(by_title.json()["data"]["total"], 1)

        # 2) 单品关联超过 1 个商品必须被拦截
        bad_single = self.client.post(
            "/api/pim/profiles/",
            data={
                "target_type": TargetTypeChoices.SINGLE,
                "target_sku": "SINGLE-BAD-01",
                "standard_title": "单品多选测试",
                "bom_items": [
                    {"goods_code": "SKU-A01", "quantity": 1},
                    {"goods_code": "SKU-B02", "quantity": 1},
                ],
            },
            format="json",
        )
        self.assertEqual(bad_single.json()["code"], 4000)

        # 3) 单品关联 1 个商品并设置数量=2（未手动传 purchase_cost 时自动按 22.5 * 2 = 45.00 计算）
        ok_single = self.client.post(
            "/api/pim/profiles/",
            data={
                "target_type": TargetTypeChoices.SINGLE,
                "target_sku": "SKU-A01-2PACK",
                "standard_title": "Secador Preto",
                "retail_price": "199.90",
                "images": ["https://cdn.example.com/a1.jpg", "https://cdn.example.com/a2.jpg"],
                "bom_items": [{"goods_code": "SKU-A01", "quantity": 2}],
            },
            format="json",
        )
        self.assertEqual(ok_single.json()["code"], 2000)
        single_data = ok_single.json()["data"]
        self.assertEqual(len(single_data["bom_items"]), 1)
        self.assertEqual(single_data["bom_items"][0]["quantity"], 2)
        self.assertEqual(single_data["weight_g"], 800)  # 400 * 2
        self.assertEqual(single_data["max_sellable_qty"], 15)  # 30 // 2
        self.assertEqual(single_data["retail_price"], "199.90")
        self.assertEqual(single_data["purchase_cost"], "45.00")

        # 4) 组合装关联多个商品并设置数量 + 图册同步 + 允许手动调整采购成本
        ok_bundle = self.client.post(
            "/api/pim/profiles/",
            data={
                "target_type": TargetTypeChoices.BUNDLE,
                "target_sku": "BUNDLE-DRYER-KIT",
                "standard_title": "Kit Secador + Escova",
                "retail_price": "249.90",
                "purchase_cost": "50.00",
                "images": [
                    "https://cdn.example.com/a1.jpg",
                    "https://cdn.example.com/a2.jpg",
                    "https://cdn.example.com/b1.jpg",
                ],
                "bom_items": [
                    {"goods_code": "SKU-A01", "quantity": 1},
                    {"goods_code": "SKU-B02", "quantity": 3},
                ],
            },
            format="json",
        )
        self.assertEqual(ok_bundle.json()["code"], 2000)
        bundle_data = ok_bundle.json()["data"]
        self.assertEqual(len(bundle_data["bom_items"]), 2)
        self.assertEqual(bundle_data["weight_g"], 760)  # 400*1 + 120*3
        self.assertEqual(bundle_data["max_sellable_qty"], 5)  # min(30//1, 15//3)
        self.assertEqual(bundle_data["retail_price"], "249.90")
        self.assertEqual(bundle_data["purchase_cost"], "50.00")  # 手动调整值保留
        self.assertEqual(bundle_data["bom_calculated_cost"], 46.5)  # 22.5*1 + 8.0*3
        self.assertEqual(len(bundle_data["images"]), 3)
