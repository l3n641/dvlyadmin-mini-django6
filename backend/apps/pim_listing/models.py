# -*- coding: utf-8 -*-

"""
@Remark: 多平台（MeLi / Shopee / Amazon）PIM 与一键刊登模块核心数据模型
"""
from uuid import uuid4

from django.db import models
from utils.models import CoreModel


class TargetTypeChoices(models.TextChoices):
    SINGLE = "SINGLE", "物理单品"
    BUNDLE = "BUNDLE", "组合装 BOM"


class PlatformChoices(models.TextChoices):
    MERCADO = "MERCADO", "Mercado Libre"
    SHOPEE = "SHOPEE", "Shopee"
    AMAZON = "AMAZON", "Amazon"


class ShopTypeChoices(models.IntegerChoices):
    MERCADO = 1, "Mercado Libre"
    SHOPEE = 2, "Shopee"
    AMAZON = 3, "Amazon"


class ShopAuthStatusChoices(models.TextChoices):
    PENDING = "PENDING", "待授权"
    AUTHORIZED = "AUTHORIZED", "已授权"
    EXPIRED = "EXPIRED", "已过期"


SHOP_TYPE_TO_PLATFORM = {
    ShopTypeChoices.MERCADO: PlatformChoices.MERCADO,
    ShopTypeChoices.SHOPEE: PlatformChoices.SHOPEE,
    ShopTypeChoices.AMAZON: PlatformChoices.AMAZON,
}

PLATFORM_TO_SHOP_TYPE = {v: k for k, v in SHOP_TYPE_TO_PLATFORM.items()}

SHOP_SITES_BY_TYPE = {
    ShopTypeChoices.MERCADO: [
        {"code": "MLB", "name": "巴西"},
        {"code": "MLA", "name": "阿根廷"},
        {"code": "MLM", "name": "墨西哥"},
        {"code": "MLC", "name": "智利"},
        {"code": "MCO", "name": "哥伦比亚"},
        {"code": "MPE", "name": "秘鲁"},
        {"code": "MLU", "name": "乌拉圭"},
    ],
    ShopTypeChoices.SHOPEE: [
        {"code": "BR", "name": "巴西"},
        {"code": "MX", "name": "墨西哥"},
        {"code": "CO", "name": "哥伦比亚"},
        {"code": "CL", "name": "智利"},
        {"code": "SG", "name": "新加坡"},
        {"code": "MY", "name": "马来西亚"},
        {"code": "TH", "name": "泰国"},
        {"code": "VN", "name": "越南"},
        {"code": "PH", "name": "菲律宾"},
        {"code": "TW", "name": "台湾"},
    ],
    ShopTypeChoices.AMAZON: [
        {"code": "BR", "name": "巴西"},
        {"code": "US", "name": "美国"},
        {"code": "MX", "name": "墨西哥"},
        {"code": "CA", "name": "加拿大"},
        {"code": "UK", "name": "英国"},
        {"code": "DE", "name": "德国"},
        {"code": "JP", "name": "日本"},
    ],
}

SITE_CODE_NAME_MAP = {
    (shop_type, item["code"]): item["name"]
    for shop_type, items in SHOP_SITES_BY_TYPE.items()
    for item in items
}


class ListingStatusChoices(models.TextChoices):
    DRAFT = "DRAFT", "草稿"
    PUBLISHED = "PUBLISHED", "已发布"
    FAILED = "FAILED", "发布失败"


class MasterProductProfile(CoreModel):
    """
    标准产品母档案表
    存放与具体平台无关的通用基础资料（单品与组合装均建在此表）
    """
    target_type = models.CharField(
        max_length=16,
        choices=TargetTypeChoices.choices,
        default=TargetTypeChoices.SINGLE,
        verbose_name="目标类型",
        help_text="枚举：SINGLE（物理单品）/ BUNDLE（组合装 BOM）",
    )
    target_sku = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        verbose_name="目标SKU",
        help_text="指向仓库单品 goods_code 或组合装 bundle_sku",
    )
    standard_title = models.CharField(
        max_length=200,
        verbose_name="葡语标准标题",
        help_text="葡语标准标题",
    )
    brand_name = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name="品牌名称",
        help_text="品牌名称",
    )
    gtin_ean = models.CharField(
        max_length=64,
        blank=True,
        default="",
        verbose_name="国际条形码",
        help_text="国际条形码 GTIN/EAN（无码可留空）",
    )
    retail_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="零售价",
        help_text="产品零售价",
    )
    purchase_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="采购成本",
        help_text="产品采购成本（按关联商品采购价×数量自动汇总，支持手动调整）",
    )
    weight_g = models.PositiveIntegerField(
        default=0,
        verbose_name="克重(g)",
        help_text="包装克重（单位：g）",
    )
    length_cm = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0,
        verbose_name="长度(cm)",
        help_text="包装长度（单位：cm）",
    )
    width_cm = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0,
        verbose_name="宽度(cm)",
        help_text="包装宽度（单位：cm）",
    )
    height_cm = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0,
        verbose_name="高度(cm)",
        help_text="包装高度（单位：cm）",
    )
    images = models.JSONField(
        default=list,
        blank=True,
        verbose_name="图片列表",
        help_text="公网 HTTPS 图片 URL 列表",
    )
    description_plain = models.TextField(
        blank=True,
        default="",
        verbose_name="纯文本通用描述",
        help_text="纯文本通用描述",
    )
    common_attributes = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="通用物理参数",
        help_text='通用物理参数字典，如 {"color": "Preto", "voltage": "110V", "material": "ABS"}',
    )
    bom_items = models.JSONField(
        default=list,
        blank=True,
        verbose_name="关联商品明细",
        help_text='关联仓库商品列表（单品最多1项，组合装可多项），如 [{"goods_id": "...", "goods_code": "SKU001", "quantity": 2}]',
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="更新时间",
        help_text="母档案最后更新时间",
    )

    class Meta:
        db_table = "pim_master_product_profile"
        verbose_name = "标准产品母档案"
        verbose_name_plural = verbose_name
        ordering = ("-updated_at",)

    def __str__(self):
        return f"[{self.target_type}] {self.target_sku} - {self.standard_title}"


class ChannelShopConfig(CoreModel):
    """
    多平台店铺授权表
    """
    shop_type = models.PositiveSmallIntegerField(
        choices=ShopTypeChoices.choices,
        default=ShopTypeChoices.MERCADO,
        db_index=True,
        verbose_name="店铺类型",
        help_text="店铺类型：1-mercado 2-shopee 3-amazon",
    )
    platform = models.CharField(
        max_length=20,
        choices=PlatformChoices.choices,
        db_index=True,
        verbose_name="所属平台",
        help_text="枚举：MERCADO / SHOPEE / AMAZON",
    )
    site = models.CharField(
        max_length=32,
        blank=True,
        default="MLB",
        db_index=True,
        verbose_name="站点",
        help_text="平台站点编码，如 MLB(巴西)/MLA(阿根廷)/MLM(墨西哥)/BR/US 等",
    )
    shop_id = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        verbose_name="店铺唯一标识",
        help_text="店铺唯一标识（与 PlatformSkuMapping.shop_id 一致）",
    )
    shop_name = models.CharField(
        max_length=100,
        verbose_name="店铺名称",
        help_text="店铺名称",
    )
    sync_platform_warehouse_order = models.BooleanField(
        default=True,
        verbose_name="平台仓订单同步",
        help_text="是否开启平台仓（如 Full/FBM/FBA）订单同步",
    )
    auth_status = models.CharField(
        max_length=20,
        choices=ShopAuthStatusChoices.choices,
        default=ShopAuthStatusChoices.AUTHORIZED,
        db_index=True,
        verbose_name="授权状态",
        help_text="枚举：PENDING(待授权) / AUTHORIZED(已授权) / EXPIRED(已过期)",
    )
    auth_expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="授权到期时间",
        help_text="平台 OAuth 授权过期时间",
    )
    credentials = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="授权凭证",
        help_text="存放 OAuth access_token、refresh_token、partner_id、expires_at 等凭证",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="是否启用",
        help_text="是否启用该店铺授权",
    )

    class Meta:
        db_table = "pim_channel_shop_config"
        verbose_name = "多平台店铺授权"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)

    def save(self, *args, **kwargs):
        if not self.platform and self.shop_type in SHOP_TYPE_TO_PLATFORM:
            self.platform = SHOP_TYPE_TO_PLATFORM[self.shop_type]
        elif self.platform in PLATFORM_TO_SHOP_TYPE:
            self.shop_type = PLATFORM_TO_SHOP_TYPE[self.platform]

        if not self.site:
            default_sites = SHOP_SITES_BY_TYPE.get(self.shop_type) or []
            self.site = default_sites[0]["code"] if default_sites else ""

        if not self.shop_id:
            prefix = (self.site or self.platform or "SHOP").upper()
            self.shop_id = f"{prefix}_{uuid4().hex[:8].upper()}"

        super().save(*args, **kwargs)

    @property
    def site_name(self) -> str:
        return SITE_CODE_NAME_MAP.get((self.shop_type, self.site), self.site or "")

    def __str__(self):
        return f"[{self.platform}] {self.shop_name} ({self.shop_id})"


class ChannelCategorySchema(CoreModel):
    """
    多平台类目属性缓存表
    """
    platform = models.CharField(
        max_length=20,
        choices=PlatformChoices.choices,
        db_index=True,
        verbose_name="所属平台",
        help_text="枚举：MERCADO / SHOPEE / AMAZON",
    )
    category_id = models.CharField(
        max_length=64,
        db_index=True,
        verbose_name="平台类目ID",
        help_text="MeLi 类目 ID（如 MLB1055）、Shopee 类目 ID 或 Amazon productType",
    )
    category_name = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="类目名称",
        help_text="平台类目名称",
    )
    raw_schema = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="原始类目Schema",
        help_text="官方 API 返回的原始 JSON",
    )
    normalized_schema = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="标准前端表单Schema",
        help_text="经由平台 Adapter 清洗后的统一前端表单协议 JSON",
    )
    synced_at = models.DateTimeField(
        auto_now=True,
        verbose_name="缓存同步时间",
        help_text="缓存时间（超过 7 天自动刷新）",
    )

    class Meta:
        db_table = "pim_channel_category_schema"
        verbose_name = "多平台类目属性缓存"
        verbose_name_plural = verbose_name
        ordering = ("-synced_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("platform", "category_id"),
                name="uniq_pim_cat_schema_plat_cat",
            )
        ]

    def __str__(self):
        return f"[{self.platform}] {self.category_id} {self.category_name}".strip()


class ChannelAttributeMapping(CoreModel):
    """
    标准属性 -> 平台属性映射表
    实现发品时自动从母档案回填字段，同时支持配置类目默认值
    """
    platform = models.CharField(
        max_length=20,
        choices=PlatformChoices.choices,
        db_index=True,
        verbose_name="所属平台",
        help_text="枚举：MERCADO / SHOPEE / AMAZON",
    )
    category_id = models.CharField(
        max_length=64,
        db_index=True,
        verbose_name="平台类目ID",
        help_text="平台类目 ID",
    )
    local_field_key = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name="母档案字段路径",
        help_text='母档案字段路径，如 "brand_name" 或 "common_attributes.voltage"（若仅配默认值可留空）',
    )
    platform_attr_id = models.CharField(
        max_length=100,
        verbose_name="平台属性ID",
        help_text='平台属性 ID（如 MeLi 的 "VOLTAGE"、Shopee 的 "100234"）',
    )
    value_mapping = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="枚举值映射字典",
        help_text='枚举值翻译字典，如 {"Preto": "52049"}',
    )
    default_value = models.JSONField(
        null=True,
        blank=True,
        verbose_name="类目默认值",
        help_text="该类目默认值",
    )

    class Meta:
        db_table = "pim_channel_attribute_mapping"
        verbose_name = "标准属性到平台属性映射"
        verbose_name_plural = verbose_name
        ordering = ("platform", "category_id", "platform_attr_id")

    def __str__(self):
        return f"[{self.platform}:{self.category_id}] {self.local_field_key or '(default)'} -> {self.platform_attr_id}"


class ChannelListing(CoreModel):
    """
    平台刊登主表
    对应某平台前台的 1 个商品详情页（SPU）
    """
    shop = models.ForeignKey(
        to=ChannelShopConfig,
        on_delete=models.PROTECT,
        related_name="listings",
        db_constraint=False,
        verbose_name="所属店铺",
        help_text="关联的多平台店铺授权配置",
    )
    platform = models.CharField(
        max_length=20,
        choices=PlatformChoices.choices,
        db_index=True,
        verbose_name="所属平台",
        help_text="枚举：MERCADO / SHOPEE / AMAZON",
    )
    category_id = models.CharField(
        max_length=64,
        verbose_name="平台类目ID",
        help_text="平台类目 ID",
    )
    title = models.CharField(
        max_length=255,
        verbose_name="刊登标题",
        help_text="针对该平台微调后的标题（MeLi 限制 60 字，Shopee 120 字）",
    )
    description = models.TextField(
        blank=True,
        default="",
        verbose_name="商品描述",
        help_text="刊登商品描述",
    )
    pictures = models.JSONField(
        default=list,
        blank=True,
        verbose_name="详情页主图列表",
        help_text="详情页主图 URL 列表",
    )
    has_variations = models.BooleanField(
        default=False,
        verbose_name="是否多变体链接",
        help_text="是否为多变体链接",
    )
    spu_attributes = models.JSONField(
        default=list,
        blank=True,
        verbose_name="SPU层级动态属性",
        help_text="挂在父链接层级的动态属性（如品牌、电压、质保）",
    )
    extra_config = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="平台独有配置",
        help_text="平台独有配置（如 MeLi 的 listing_type_id，Shopee 的 days_to_ship、logistic_id）",
    )
    platform_item_id = models.CharField(
        max_length=64,
        blank=True,
        default="",
        db_index=True,
        verbose_name="线上链接ID",
        help_text="线上链接 ID / ASIN",
    )
    status = models.CharField(
        max_length=20,
        choices=ListingStatusChoices.choices,
        default=ListingStatusChoices.DRAFT,
        db_index=True,
        verbose_name="刊登状态",
        help_text="枚举：DRAFT / PUBLISHED / FAILED",
    )
    error_message = models.TextField(
        blank=True,
        default="",
        verbose_name="接口报错详情",
        help_text="平台接口报错详情",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="更新时间",
        help_text="刊登记录最后更新时间",
    )

    class Meta:
        db_table = "pim_channel_listing"
        verbose_name = "平台刊登主表"
        verbose_name_plural = verbose_name
        ordering = ("-updated_at",)

    def __str__(self):
        return f"[{self.platform}] {self.title} ({self.status})"


class ChannelListingVariant(CoreModel):
    """
    刊登变体明细表
    对应详情页里供买家点选的每一个选项（SKU）。即使是单品链接也在此表存 1 条记录。
    """
    listing = models.ForeignKey(
        to=ChannelListing,
        related_name="variants",
        on_delete=models.CASCADE,
        db_constraint=False,
        verbose_name="所属刊登主表",
        help_text="关联的平台刊登主表",
    )
    master_profile = models.ForeignKey(
        to=MasterProductProfile,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="listing_variants",
        db_constraint=False,
        verbose_name="关联母档案",
        help_text="关联的标准产品母档案",
    )
    target_type = models.CharField(
        max_length=16,
        choices=TargetTypeChoices.choices,
        default=TargetTypeChoices.SINGLE,
        verbose_name="目标类型",
        help_text="枚举：SINGLE / BUNDLE",
    )
    target_sku = models.CharField(
        max_length=100,
        db_index=True,
        verbose_name="目标SKU",
        help_text="绑定的仓库单品 goods_code 或组合装 bundle_sku",
    )
    seller_sku = models.CharField(
        max_length=100,
        blank=True,
        default="",
        db_index=True,
        verbose_name="卖家SKU",
        help_text="提交给平台用于订单匹配的 Seller SKU（默认等于 target_sku）",
    )
    variant_attributes = models.JSONField(
        default=list,
        blank=True,
        verbose_name="变体区分属性",
        help_text='变体区分属性，如 [{"id": "Opção", "value_name": "1x Secador + Escova"}]',
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="独立售价(BRL)",
        help_text="该变体独立售价（BRL）",
    )
    available_quantity = models.PositiveIntegerField(
        default=0,
        verbose_name="刊登可售库存",
        help_text="刊登可售库存（系统自动按单品库存或 BOM 木桶效应计算）",
    )
    picture_url = models.URLField(
        max_length=500,
        blank=True,
        default="",
        verbose_name="变体专属图",
        help_text="该变体专属图 URL",
    )
    platform_variation_id = models.CharField(
        max_length=64,
        blank=True,
        default="",
        db_index=True,
        verbose_name="平台变体ID",
        help_text="发布成功后平台返回的变体 ID（MeLi variation_id / Shopee model_id / Amazon 子 ASIN）",
    )

    class Meta:
        db_table = "pim_channel_listing_variant"
        verbose_name = "刊登变体明细"
        verbose_name_plural = verbose_name
        ordering = ("create_datetime",)

    def save(self, *args, **kwargs):
        if not self.seller_sku and self.target_sku:
            self.seller_sku = self.target_sku
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.seller_sku or self.target_sku} ({self.price} BRL)"
