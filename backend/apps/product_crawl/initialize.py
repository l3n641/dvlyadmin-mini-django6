import os
import sys
import django

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "application.settings")
django.setup()

from apps.product_crawl.models import CrawlProduct, CrawlProductSku
from mysystem.models import Menu, MenuButton, Role, RoleMenuButtonPermission, RoleMenuPermission


class Initialize:
    def __init__(self, delete=False):
        self.delete = delete
        self.creator_id = "0"
        self.admin_role_id = "854f77a5df34497a9af1d16379821f2b"

    def save(self, obj, data: list, name: str):
        print(f"正在初始化【{name}】")
        if self.delete:
            try:
                obj.objects.filter(id__in=[ele.get("id") for ele in data if ele.get("id")]).delete()
            except Exception as e:
                print(f"删除{name}数据时出错: {str(e)}")

        for ele in data:
            new_data = {k: v for k, v in ele.items() if not isinstance(v, list)}
            try:
                obj.objects.update_or_create(id=ele.get("id"), defaults=new_data)
            except Exception as e:
                print(f"保存{name}数据时出错(ID:{ele.get('id')}): {str(e)}")

        print(f"初始化完成【{name}】")

    def init_menu(self):
        """初始化独立一级菜单：数据采集"""
        self.menu_data = [
            {
                "id": "crawl_menu_dir_001",
                "creator_id": self.creator_id,
                "parent_id": None,
                "icon": "Collection",
                "name": "数据采集",
                "sort": 25,
                "type": 0,
                "link_url": "",
                "web_path": "/crawlDir",
                "component": "",
                "component_name": "",
                "status": True,
                "isautopm": False,
                "cache": False,
                "visible": True,
            },
            {
                "id": "crawl_menu_product_001",
                "creator_id": self.creator_id,
                "parent_id": "crawl_menu_dir_001",
                "icon": "ShoppingBag",
                "name": "采集商品箱",
                "sort": 1,
                "type": 1,
                "link_url": "",
                "web_path": "/crawlProduct",
                "component": "productCrawl/crawlProduct/crawlProduct",
                "component_name": "crawlProduct",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
        ]
        self.save(Menu, self.menu_data, "数据采集菜单")

    def init_menu_button(self):
        """初始化采集商品箱菜单按钮权限"""
        self.menu_button_data = [
            {
                "id": 801,
                "menu_id": "crawl_menu_product_001",
                "name": "查询",
                "value": "crawlProduct:Search",
                "api": "/api/product_crawl/product/",
                "method": 0,
            },
            {
                "id": 802,
                "menu_id": "crawl_menu_product_001",
                "name": "新增",
                "value": "crawlProduct:Create",
                "api": "/api/product_crawl/product/",
                "method": 1,
            },
            {
                "id": 803,
                "menu_id": "crawl_menu_product_001",
                "name": "编辑",
                "value": "crawlProduct:Update",
                "api": "/api/product_crawl/product/{id}/",
                "method": 2,
            },
            {
                "id": 804,
                "menu_id": "crawl_menu_product_001",
                "name": "删除",
                "value": "crawlProduct:Delete",
                "api": "/api/product_crawl/product/{id}/",
                "method": 3,
            },
            {
                "id": 805,
                "menu_id": "crawl_menu_product_001",
                "name": "认领入库",
                "value": "crawlProduct:Claim",
                "api": "/api/product_crawl/product/claim/",
                "method": 1,
            },
            {
                "id": 806,
                "menu_id": "crawl_menu_product_001",
                "name": "导出",
                "value": "crawlProduct:Export",
                "api": "/api/product_crawl/product/export_data/",
                "method": 1,
            },
        ]
        self.save(MenuButton, self.menu_button_data, "数据采集菜单按钮权限")

    def init_role_permission(self):
        """为管理员角色授权数据采集菜单及按钮权限"""
        role = Role.objects.filter(id=self.admin_role_id).first()
        if not role:
            role = Role.objects.filter(key="admin").first()
        if not role:
            return
        for menu_item in self.menu_data:
            RoleMenuPermission.objects.get_or_create(
                role_id=role.id,
                menu_id=menu_item["id"],
                defaults={"data_scope": 4},
            )
        for btn_item in self.menu_button_data:
            RoleMenuButtonPermission.objects.get_or_create(
                role_id=role.id,
                menu_button_id=btn_item["id"],
                defaults={"data_scope": 5},
            )
        print("初始化完成【管理员角色数据采集菜单与按钮授权】")

    def init_demo_crawl_data(self):
        """初始化一条义乌购保温杯示例采集数据（复刻店小秘多规格保温杯示例）"""
        demo_id = "crawl_product_demo_001"
        base_data = [
            {
                "id": demo_id,
                "creator_id": self.creator_id,
                "spider_name": "yiwugo_cn",
                "supplier_platform": 8,
                "spider_url": "https://www.yiwugo.com/product/detail/934886601.html",
                "source_product_id": "934886601",
                "collection_type": "2",
                "spu": "YWG-934886601",
                "title": "新款304不锈钢保温杯女高颜值便携车载咖啡杯定制印字礼品随行水杯",
                "supplier_name": "义乌市星耀杯壶商行",
                "supplier_site": "https://www.yiwugo.com/shop/xingyao.html",
                "shop_address": "义乌国际商贸城二区G区2楼15882摊位",
                "shop_contact": "13857990001",
                "goods_class": "日用百货",
                "goods_brand": "自有品牌",
                "goods_unit": "个",
                "goods_origin": "中国义乌",
                "goods_shape": "圆柱体",
                "min_order_qty": 2,
                "cost": 14.5,
                "cost_premium": 8.0,
                "default_price": 22.5,
                "main_image": "",
                "short_desc": "304食品级不锈钢内胆，长效保温保冷12小时，支持激光刻字定制LOGO，整箱72个装。",
                "description": "<p>【产品名称】304不锈钢便携保温随行杯</p><p>【产品材质】内外304不锈钢 + PP食品级硅胶密封圈</p><p>【装箱规格】50pcs/箱，支持混批与一件代发</p>",
                "weight": 280,
                "default_w": 75,
                "default_d": 75,
                "default_h": 195,
                "crawl_status": 0,
                "save_image": False,
                "claimed_count": 0,
            }
        ]
        self.save(CrawlProduct, base_data, "示例采集商品")

        # JSONField 值为 list 的字段单独保存（遵循 dvlyadmin-initialize-data 规范）
        product = CrawlProduct.objects.filter(id=demo_id).first()
        if product:
            product.goods_suppliers = ["义乌市星耀杯壶商行"]
            product.price_ranges = [
                {"min_qty": 2, "price": 14.5},
                {"min_qty": 50, "price": 13.2},
                {"min_qty": 200, "price": 12.0},
            ]
            product.custom_attributes = [
                {"name": "材质", "value": "内外304不锈钢"},
                {"name": "保温性能", "value": "6-12小时"},
                {"name": "装箱数", "value": "50个/箱"},
                {"name": "包装方式", "value": "独立彩盒装"},
            ]
            product.spec_definitions = [
                {"name": "颜色", "values": ["樱花粉", "星空蓝", "摩卡咖", "珍珠白"]},
                {"name": "容量", "values": ["350ml", "500ml"]},
            ]
            product.extra_images = []
            product.detail_images = []
            product.save()

            sku_defs = [
                ("crawl_sku_demo_001", "樱花粉", "350ml", 14.5, 22.5, 250, 75, 75, 175, 1),
                ("crawl_sku_demo_002", "樱花粉", "500ml", 16.5, 25.5, 290, 75, 75, 205, 2),
                ("crawl_sku_demo_003", "星空蓝", "350ml", 14.5, 22.5, 250, 75, 75, 175, 3),
                ("crawl_sku_demo_004", "星空蓝", "500ml", 16.5, 25.5, 290, 75, 75, 205, 4),
                ("crawl_sku_demo_005", "摩卡咖", "350ml", 14.5, 22.5, 250, 75, 75, 175, 5),
                ("crawl_sku_demo_006", "摩卡咖", "500ml", 16.5, 25.5, 290, 75, 75, 205, 6),
                ("crawl_sku_demo_007", "珍珠白", "350ml", 14.5, 22.5, 250, 75, 75, 175, 7),
                ("crawl_sku_demo_008", "珍珠白", "500ml", 16.5, 25.5, 290, 75, 75, 205, 8),
            ]
            sku_data = []
            for sid, color, size, cost, price, weight, w, d, h, sort_idx in sku_defs:
                sku_data.append({
                    "id": sid,
                    "creator_id": self.creator_id,
                    "crawl_product_id": demo_id,
                    "sku_code": f"YWG-934886601-{color}-{size}",
                    "spec_attrs": {"颜色": color, "容量": size},
                    "goods_barcode": f"69093488660{sort_idx}",
                    "sku_image": "",
                    "goods_cost": cost,
                    "goods_price": price,
                    "stock_qty": 1200,
                    "safety_stock": 20,
                    "goods_weight": weight,
                    "goods_w": w,
                    "goods_d": d,
                    "goods_h": h,
                    "sort": sort_idx,
                })
            self.save(CrawlProductSku, sku_data, "示例采集商品SKU明细")

    def run(self):
        self.init_menu()
        self.init_menu_button()
        self.init_role_permission()
        self.init_demo_crawl_data()


def main(is_delete=False):
    Initialize(is_delete).run()


if __name__ == "__main__":
    main()
