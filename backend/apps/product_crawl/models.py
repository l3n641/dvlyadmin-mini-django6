# -*- coding: utf-8 -*-

"""
@Remark: 商品数据采集模块模型（对标店小秘数据采集箱：SPU采集主表 + 多SKU变体矩阵表）
"""
from django.db import models
from utils.models import CoreModel


class CrawlProduct(CoreModel):
    """
    采集商品主表（SPU级）
    """
    # 1. 采集来源信息
    spider_name = models.CharField(
        max_length=50,
        default="yiwugo_cn",
        verbose_name="来源平台标识",
        help_text="来源平台标识（如 yiwugo_cn, yiwugo_en, 1688 等）",
    )
    supplier_platform = models.IntegerField(
        default=8,
        verbose_name="来源平台编号",
        help_text="来源平台编号（8=义乌购中文, 9=义乌购英文）",
    )
    spider_url = models.CharField(
        max_length=1000,
        blank=True,
        default="",
        verbose_name="采集源链接",
        help_text="采集源商品详情页URL",
    )
    source_product_id = models.CharField(
        max_length=128,
        blank=True,
        default="",
        db_index=True,
        verbose_name="源平台商品ID",
        help_text="源平台商品ID",
    )
    collection_type = models.CharField(
        max_length=10,
        default="1",
        verbose_name="采集方式",
        help_text="1: 快速采集, 2: 完整采集",
    )

    # 2. 基本信息与供应商档口
    spu = models.CharField(
        max_length=255,
        db_index=True,
        verbose_name="SPU编码",
        help_text="商品SPU主编码",
    )
    title = models.CharField(
        max_length=500,
        verbose_name="产品标题",
        help_text="产品标题",
    )
    supplier_name = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="供应商/档口名称",
        help_text="供应商/档口名称",
    )
    supplier_site = models.CharField(
        max_length=500,
        blank=True,
        default="",
        verbose_name="供应商店铺链接",
        help_text="供应商店铺链接",
    )
    shop_address = models.CharField(
        max_length=500,
        blank=True,
        default="",
        verbose_name="档口地址",
        help_text="档口实体地址/摊位号",
    )
    shop_contact = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="档口联系方式",
        help_text="档口联系电话/微信",
    )

    # 3. 关联商品管理字典属性（与 apps.goods 字典对齐）
    goods_class = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="商品类别",
        help_text="关联商品类别名称",
    )
    goods_brand = models.CharField(
        max_length=255,
        blank=True,
        default="通用品牌",
        verbose_name="商品品牌",
        help_text="关联商品品牌名称",
    )
    goods_unit = models.CharField(
        max_length=255,
        blank=True,
        default="件",
        verbose_name="商品单位",
        help_text="关联商品单位名称",
    )
    goods_origin = models.CharField(
        max_length=255,
        blank=True,
        default="中国义乌",
        verbose_name="商品产地",
        help_text="关联商品产地名称",
    )
    goods_shape = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="商品形状",
        help_text="关联商品形状名称",
    )
    goods_suppliers = models.JSONField(
        default=list,
        blank=True,
        verbose_name="关联供应商列表",
        help_text="关联商品库供应商名称列表",
    )

    # 4. 价格、起批与扩展属性
    min_order_qty = models.IntegerField(
        default=1,
        verbose_name="起批数量",
        help_text="最小起批数量",
    )
    price_ranges = models.JSONField(
        default=list,
        blank=True,
        verbose_name="阶梯批发价",
        help_text="阶梯批发价列表 [{'min_qty': 2, 'price': 15.0}]",
    )
    cost = models.FloatField(
        default=0,
        verbose_name="默认采购成本",
        help_text="默认采购成本价",
    )
    cost_premium = models.FloatField(
        default=0,
        verbose_name="溢价系数/加价",
        help_text="商品溢价参数",
    )
    default_price = models.FloatField(
        default=0,
        verbose_name="默认销售价格",
        help_text="默认销售价格",
    )
    custom_attributes = models.JSONField(
        default=list,
        blank=True,
        verbose_name="商品扩展参数列表",
        help_text="商品扩展参数列表 [{'name': '材质', 'value': '304不锈钢'}]",
    )
    size_chart_content = models.JSONField(
        default=list,
        blank=True,
        verbose_name="尺码表内容",
        help_text="尺码表内容列表",
    )

    # 5. 产品图片与多规格变体定义
    main_image = models.CharField(
        max_length=500,
        blank=True,
        default="",
        verbose_name="产品主图",
        help_text="产品主图URL",
    )
    extra_images = models.JSONField(
        default=list,
        blank=True,
        verbose_name="产品轮播图列表",
        help_text="产品轮播图片URL列表",
    )
    spec_definitions = models.JSONField(
        default=list,
        blank=True,
        verbose_name="变体属性维度定义",
        help_text="有序变体属性维度列表 [{'name': '颜色', 'values': ['樱花粉', '星空蓝']}, {'name': '容量', 'values': ['350ml', '500ml']}]",
    )

    # 6. 描述与默认包装尺寸
    short_desc = models.TextField(
        blank=True,
        default="",
        verbose_name="简短描述",
        help_text="产品简短描述",
    )
    description = models.TextField(
        blank=True,
        default="",
        verbose_name="图文详情描述",
        help_text="产品详细描述或HTML",
    )
    detail_images = models.JSONField(
        default=list,
        blank=True,
        verbose_name="详情图片列表",
        help_text="详情长图URL列表",
    )
    weight = models.FloatField(
        default=100,
        verbose_name="默认重量(单位:克)",
        help_text="默认重量(单位:克)",
    )
    default_w = models.FloatField(
        default=100,
        verbose_name="默认长度(单位:毫米)",
        help_text="默认长度(单位:毫米)",
    )
    default_d = models.FloatField(
        default=100,
        verbose_name="默认宽度(单位:毫米)",
        help_text="默认宽度(单位:毫米)",
    )
    default_h = models.FloatField(
        default=100,
        verbose_name="默认高度(单位:毫米)",
        help_text="默认高度(单位:毫米)",
    )

    # 7. 状态控制与原始报文
    crawl_status = models.SmallIntegerField(
        default=0,
        verbose_name="采集状态",
        help_text="0:待编辑草稿 1:已完善 2:已认领入库",
    )
    save_image = models.BooleanField(
        default=False,
        verbose_name="是否保存图片到本地",
        help_text="是否保存图片到本地",
    )
    claimed_count = models.IntegerField(
        default=0,
        verbose_name="已认领SKU数",
        help_text="已认领同步到商品库的SKU数量",
    )
    raw_payload = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="原始采集数据",
        help_text="插件提交的原始数据备份",
    )
    is_delete = models.BooleanField(
        default=False,
        verbose_name="是否逻辑删除",
        help_text="是否逻辑删除",
    )

    class Meta:
        db_table = "crawl_product"
        verbose_name = "采集商品"
        verbose_name_plural = verbose_name
        ordering = ("-create_datetime",)


class CrawlProductSku(CoreModel):
    """
    采集商品变体SKU明细表（对应店小秘价格与库存矩阵行）
    """
    crawl_product = models.ForeignKey(
        to=CrawlProduct,
        on_delete=models.CASCADE,
        related_name="skus",
        db_constraint=False,
        verbose_name="所属采集商品",
        help_text="所属采集商品",
    )
    sku_code = models.CharField(
        max_length=255,
        verbose_name="SKU编码",
        help_text="变体SKU编码（认领后对应Goods.goods_code）",
    )
    spec_attrs = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="变体属性键值",
        help_text="SKU多维变体属性键值对 {'颜色': '樱花粉', '容量': '350ml'}",
    )
    goods_barcode = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="商品条形码",
        help_text="商品条形码",
    )
    sku_image = models.CharField(
        max_length=500,
        blank=True,
        default="",
        verbose_name="SKU主图",
        help_text="SKU专属主图URL（默认取sku_images首张）",
    )
    sku_images = models.JSONField(
        default=list,
        blank=True,
        verbose_name="SKU图片列表",
        help_text="该SKU专属图片URL列表",
    )
    goods_cost = models.FloatField(
        default=0,
        verbose_name="采购成本",
        help_text="采购成本价",
    )
    goods_price = models.FloatField(
        default=0,
        verbose_name="销售价格",
        help_text="销售价格",
    )
    stock_qty = models.BigIntegerField(
        default=999,
        verbose_name="源站库存",
        help_text="源站参考库存",
    )
    safety_stock = models.BigIntegerField(
        default=10,
        verbose_name="安全库存",
        help_text="安全库存",
    )
    goods_weight = models.FloatField(
        default=100,
        verbose_name="商品重量(单位:克)",
        help_text="商品重量(单位:克)",
    )
    goods_w = models.FloatField(
        default=100,
        verbose_name="商品长度(单位:毫米)",
        help_text="商品长度(单位:毫米)",
    )
    goods_d = models.FloatField(
        default=100,
        verbose_name="商品宽度(单位:毫米)",
        help_text="商品宽度(单位:毫米)",
    )
    goods_h = models.FloatField(
        default=100,
        verbose_name="商品高度(单位:毫米)",
        help_text="商品高度(单位:毫米)",
    )
    linked_goods_id = models.CharField(
        max_length=64,
        blank=True,
        default="",
        verbose_name="关联商品库ID",
        help_text="已认领生成的Goods记录ID",
    )
    sort = models.IntegerField(
        default=1,
        verbose_name="排序",
        help_text="显示排序",
    )
    is_delete = models.BooleanField(
        default=False,
        verbose_name="是否逻辑删除",
        help_text="是否逻辑删除",
    )

    class Meta:
        db_table = "crawl_product_sku"
        verbose_name = "采集商品SKU明细"
        verbose_name_plural = verbose_name
        ordering = ("sort", "create_datetime")
