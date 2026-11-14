import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "application.settings")
django.setup()

from mysystem.models import Menu, MenuButton, Role, RoleMenuPermission, RoleMenuButtonPermission
from apps.goods.models import (
    GoodsUnit,
    GoodsClass,
    GoodsColor,
    GoodsBrand,
    GoodsShape,
    GoodsSpecs,
    GoodsOrigin,
    Supplier,
)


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

    def init_goods_base_data(self):
        """初始化GreaterWMS商品基础字典默认数据"""
        unit_data = [
            {"id": "goods_unit_default_001", "creator_id": self.creator_id, "goods_unit": "件"},
            {"id": "goods_unit_default_002", "creator_id": self.creator_id, "goods_unit": "箱"},
            {"id": "goods_unit_default_003", "creator_id": self.creator_id, "goods_unit": "个"},
            {"id": "goods_unit_default_004", "creator_id": self.creator_id, "goods_unit": "托"},
        ]
        self.save(GoodsUnit, unit_data, "商品单位表")

        class_data = [
            {"id": "goods_class_default_001", "creator_id": self.creator_id, "goods_class": "电子产品", "parent_id": None, "sort": 1},
            {"id": "goods_class_default_002", "creator_id": self.creator_id, "goods_class": "日用百货", "parent_id": None, "sort": 2},
            {"id": "goods_class_default_003", "creator_id": self.creator_id, "goods_class": "五金配件", "parent_id": None, "sort": 3},
            {"id": "goods_class_default_004", "creator_id": self.creator_id, "goods_class": "手机数码", "parent_id": "goods_class_default_001", "sort": 1},
            {"id": "goods_class_default_005", "creator_id": self.creator_id, "goods_class": "电脑办公", "parent_id": "goods_class_default_001", "sort": 2},
            {"id": "goods_class_default_006", "creator_id": self.creator_id, "goods_class": "智能手机", "parent_id": "goods_class_default_004", "sort": 1},
        ]
        self.save(GoodsClass, class_data, "商品类别表")

        color_data = [
            {"id": "goods_color_default_001", "creator_id": self.creator_id, "goods_color": "黑色"},
            {"id": "goods_color_default_002", "creator_id": self.creator_id, "goods_color": "白色"},
            {"id": "goods_color_default_003", "creator_id": self.creator_id, "goods_color": "银色"},
        ]
        self.save(GoodsColor, color_data, "商品颜色表")

        brand_data = [
            {"id": "goods_brand_default_001", "creator_id": self.creator_id, "goods_brand": "自有品牌"},
            {"id": "goods_brand_default_002", "creator_id": self.creator_id, "goods_brand": "通用品牌"},
        ]
        self.save(GoodsBrand, brand_data, "商品品牌表")

        shape_data = [
            {"id": "goods_shape_default_001", "creator_id": self.creator_id, "goods_shape": "长方体"},
            {"id": "goods_shape_default_002", "creator_id": self.creator_id, "goods_shape": "正方体"},
            {"id": "goods_shape_default_003", "creator_id": self.creator_id, "goods_shape": "圆柱体"},
        ]
        self.save(GoodsShape, shape_data, "商品形状表")

        specs_data = [
            {"id": "goods_specs_default_001", "creator_id": self.creator_id, "goods_specs": "标准装"},
            {"id": "goods_specs_default_002", "creator_id": self.creator_id, "goods_specs": "整箱装"},
        ]
        self.save(GoodsSpecs, specs_data, "商品规格表")

        origin_data = [
            {"id": "goods_origin_default_001", "creator_id": self.creator_id, "goods_origin": "中国深圳"},
            {"id": "goods_origin_default_002", "creator_id": self.creator_id, "goods_origin": "中国上海"},
            {"id": "goods_origin_default_003", "creator_id": self.creator_id, "goods_origin": "中国广州"},
        ]
        self.save(GoodsOrigin, origin_data, "商品产地表")

        supplier_data = [
            {
                "id": "goods_supplier_default_001",
                "creator_id": self.creator_id,
                "supplier_name": "默认供应商",
                "supplier_city": "深圳市",
                "supplier_address": "南山区科技园路1号",
                "supplier_contact": "13800138000",
                "supplier_manager": "张经理",
                "supplier_level": 1,
            }
        ]
        self.save(Supplier, supplier_data, "供应商表")

    def init_menu(self):
        """初始化商品管理菜单"""
        self.menu_data = [
            {
                "id": "goods_menu_dir_001",
                "creator_id": self.creator_id,
                "parent_id": None,
                "icon": "Goods",
                "name": "商品管理",
                "sort": 20,
                "type": 0,
                "link_url": "",
                "web_path": "/goodsDir",
                "component": "",
                "component_name": "",
                "status": True,
                "isautopm": False,
                "cache": False,
                "visible": True,
            },
            {
                "id": "goods_menu_list_001",
                "creator_id": self.creator_id,
                "parent_id": "goods_menu_dir_001",
                "icon": "Tickets",
                "name": "商品列表",
                "sort": 1,
                "type": 1,
                "link_url": "",
                "web_path": "/goodsList",
                "component": "goods/goodsList/goodsList",
                "component_name": "goodsList",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "goods_menu_unit_001",
                "creator_id": self.creator_id,
                "parent_id": "goods_menu_dir_001",
                "icon": "ScaleToOriginal",
                "name": "商品单位",
                "sort": 2,
                "type": 1,
                "link_url": "",
                "web_path": "/goodsUnit",
                "component": "goods/goodsUnit/goodsUnit",
                "component_name": "goodsUnit",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "goods_menu_class_001",
                "creator_id": self.creator_id,
                "parent_id": "goods_menu_dir_001",
                "icon": "FolderOpened",
                "name": "商品类别",
                "sort": 3,
                "type": 1,
                "link_url": "",
                "web_path": "/goodsClass",
                "component": "goods/goodsClass/goodsClass",
                "component_name": "goodsClass",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "goods_menu_color_001",
                "creator_id": self.creator_id,
                "parent_id": "goods_menu_dir_001",
                "icon": "Brush",
                "name": "商品颜色",
                "sort": 4,
                "type": 1,
                "link_url": "",
                "web_path": "/goodsColor",
                "component": "goods/goodsColor/goodsColor",
                "component_name": "goodsColor",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "goods_menu_brand_001",
                "creator_id": self.creator_id,
                "parent_id": "goods_menu_dir_001",
                "icon": "Medal",
                "name": "商品品牌",
                "sort": 5,
                "type": 1,
                "link_url": "",
                "web_path": "/goodsBrand",
                "component": "goods/goodsBrand/goodsBrand",
                "component_name": "goodsBrand",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "goods_menu_shape_001",
                "creator_id": self.creator_id,
                "parent_id": "goods_menu_dir_001",
                "icon": "Crop",
                "name": "商品形状",
                "sort": 6,
                "type": 1,
                "link_url": "",
                "web_path": "/goodsShape",
                "component": "goods/goodsShape/goodsShape",
                "component_name": "goodsShape",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "goods_menu_specs_001",
                "creator_id": self.creator_id,
                "parent_id": "goods_menu_dir_001",
                "icon": "Operation",
                "name": "商品规格",
                "sort": 7,
                "type": 1,
                "link_url": "",
                "web_path": "/goodsSpecs",
                "component": "goods/goodsSpecs/goodsSpecs",
                "component_name": "goodsSpecs",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "goods_menu_origin_001",
                "creator_id": self.creator_id,
                "parent_id": "goods_menu_dir_001",
                "icon": "Location",
                "name": "商品产地",
                "sort": 8,
                "type": 1,
                "link_url": "",
                "web_path": "/goodsOrigin",
                "component": "goods/goodsOrigin/goodsOrigin",
                "component_name": "goodsOrigin",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "goods_menu_supplier_001",
                "creator_id": self.creator_id,
                "parent_id": "goods_menu_dir_001",
                "icon": "Van",
                "name": "供应商",
                "sort": 9,
                "type": 1,
                "link_url": "",
                "web_path": "/supplier",
                "component": "goods/supplier/supplier",
                "component_name": "supplier",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
        ]
        self.save(Menu, self.menu_data, "商品管理菜单")

    def init_menu_button(self):
        """初始化商品管理菜单按钮权限"""
        self.menu_button_data = [
            # 商品列表 (goodsList)
            {"id": 301, "menu_id": "goods_menu_list_001", "name": "查询", "value": "goodsList:Search", "api": "/api/goods/goods/", "method": 0},
            {"id": 302, "menu_id": "goods_menu_list_001", "name": "新增", "value": "goodsList:Create", "api": "/api/goods/goods/", "method": 1},
            {"id": 303, "menu_id": "goods_menu_list_001", "name": "编辑", "value": "goodsList:Update", "api": "/api/goods/goods/{id}/", "method": 2},
            {"id": 304, "menu_id": "goods_menu_list_001", "name": "删除", "value": "goodsList:Delete", "api": "/api/goods/goods/{id}/", "method": 3},
            {"id": 305, "menu_id": "goods_menu_list_001", "name": "导出", "value": "goodsList:Export", "api": "/api/goods/goods/export_data/", "method": 1},
            {"id": 306, "menu_id": "goods_menu_list_001", "name": "导入", "value": "goodsList:Import", "api": "/api/goods/goods/import_data/", "method": 1},
            # 商品单位 (goodsUnit)
            {"id": 311, "menu_id": "goods_menu_unit_001", "name": "查询", "value": "goodsUnit:Search", "api": "/api/goods/goodsunit/", "method": 0},
            {"id": 312, "menu_id": "goods_menu_unit_001", "name": "新增", "value": "goodsUnit:Create", "api": "/api/goods/goodsunit/", "method": 1},
            {"id": 313, "menu_id": "goods_menu_unit_001", "name": "编辑", "value": "goodsUnit:Update", "api": "/api/goods/goodsunit/{id}/", "method": 2},
            {"id": 314, "menu_id": "goods_menu_unit_001", "name": "删除", "value": "goodsUnit:Delete", "api": "/api/goods/goodsunit/{id}/", "method": 3},
            {"id": 315, "menu_id": "goods_menu_unit_001", "name": "导出", "value": "goodsUnit:Export", "api": "/api/goods/goodsunit/export_data/", "method": 1},
            {"id": 316, "menu_id": "goods_menu_unit_001", "name": "导入", "value": "goodsUnit:Import", "api": "/api/goods/goodsunit/import_data/", "method": 1},
            # 商品类别 (goodsClass)
            {"id": 321, "menu_id": "goods_menu_class_001", "name": "查询", "value": "goodsClass:Search", "api": "/api/goods/goodsclass/", "method": 0},
            {"id": 322, "menu_id": "goods_menu_class_001", "name": "新增", "value": "goodsClass:Create", "api": "/api/goods/goodsclass/", "method": 1},
            {"id": 323, "menu_id": "goods_menu_class_001", "name": "编辑", "value": "goodsClass:Update", "api": "/api/goods/goodsclass/{id}/", "method": 2},
            {"id": 324, "menu_id": "goods_menu_class_001", "name": "删除", "value": "goodsClass:Delete", "api": "/api/goods/goodsclass/{id}/", "method": 3},
            {"id": 325, "menu_id": "goods_menu_class_001", "name": "导出", "value": "goodsClass:Export", "api": "/api/goods/goodsclass/export_data/", "method": 1},
            {"id": 326, "menu_id": "goods_menu_class_001", "name": "导入", "value": "goodsClass:Import", "api": "/api/goods/goodsclass/import_data/", "method": 1},
            # 商品颜色 (goodsColor)
            {"id": 331, "menu_id": "goods_menu_color_001", "name": "查询", "value": "goodsColor:Search", "api": "/api/goods/goodscolor/", "method": 0},
            {"id": 332, "menu_id": "goods_menu_color_001", "name": "新增", "value": "goodsColor:Create", "api": "/api/goods/goodscolor/", "method": 1},
            {"id": 333, "menu_id": "goods_menu_color_001", "name": "编辑", "value": "goodsColor:Update", "api": "/api/goods/goodscolor/{id}/", "method": 2},
            {"id": 334, "menu_id": "goods_menu_color_001", "name": "删除", "value": "goodsColor:Delete", "api": "/api/goods/goodscolor/{id}/", "method": 3},
            {"id": 335, "menu_id": "goods_menu_color_001", "name": "导出", "value": "goodsColor:Export", "api": "/api/goods/goodscolor/export_data/", "method": 1},
            {"id": 336, "menu_id": "goods_menu_color_001", "name": "导入", "value": "goodsColor:Import", "api": "/api/goods/goodscolor/import_data/", "method": 1},
            # 商品品牌 (goodsBrand)
            {"id": 341, "menu_id": "goods_menu_brand_001", "name": "查询", "value": "goodsBrand:Search", "api": "/api/goods/goodsbrand/", "method": 0},
            {"id": 342, "menu_id": "goods_menu_brand_001", "name": "新增", "value": "goodsBrand:Create", "api": "/api/goods/goodsbrand/", "method": 1},
            {"id": 343, "menu_id": "goods_menu_brand_001", "name": "编辑", "value": "goodsBrand:Update", "api": "/api/goods/goodsbrand/{id}/", "method": 2},
            {"id": 344, "menu_id": "goods_menu_brand_001", "name": "删除", "value": "goodsBrand:Delete", "api": "/api/goods/goodsbrand/{id}/", "method": 3},
            {"id": 345, "menu_id": "goods_menu_brand_001", "name": "导出", "value": "goodsBrand:Export", "api": "/api/goods/goodsbrand/export_data/", "method": 1},
            {"id": 346, "menu_id": "goods_menu_brand_001", "name": "导入", "value": "goodsBrand:Import", "api": "/api/goods/goodsbrand/import_data/", "method": 1},
            # 商品形状 (goodsShape)
            {"id": 351, "menu_id": "goods_menu_shape_001", "name": "查询", "value": "goodsShape:Search", "api": "/api/goods/goodsshape/", "method": 0},
            {"id": 352, "menu_id": "goods_menu_shape_001", "name": "新增", "value": "goodsShape:Create", "api": "/api/goods/goodsshape/", "method": 1},
            {"id": 353, "menu_id": "goods_menu_shape_001", "name": "编辑", "value": "goodsShape:Update", "api": "/api/goods/goodsshape/{id}/", "method": 2},
            {"id": 354, "menu_id": "goods_menu_shape_001", "name": "删除", "value": "goodsShape:Delete", "api": "/api/goods/goodsshape/{id}/", "method": 3},
            {"id": 355, "menu_id": "goods_menu_shape_001", "name": "导出", "value": "goodsShape:Export", "api": "/api/goods/goodsshape/export_data/", "method": 1},
            {"id": 356, "menu_id": "goods_menu_shape_001", "name": "导入", "value": "goodsShape:Import", "api": "/api/goods/goodsshape/import_data/", "method": 1},
            # 商品规格 (goodsSpecs)
            {"id": 361, "menu_id": "goods_menu_specs_001", "name": "查询", "value": "goodsSpecs:Search", "api": "/api/goods/goodsspecs/", "method": 0},
            {"id": 362, "menu_id": "goods_menu_specs_001", "name": "新增", "value": "goodsSpecs:Create", "api": "/api/goods/goodsspecs/", "method": 1},
            {"id": 363, "menu_id": "goods_menu_specs_001", "name": "编辑", "value": "goodsSpecs:Update", "api": "/api/goods/goodsspecs/{id}/", "method": 2},
            {"id": 364, "menu_id": "goods_menu_specs_001", "name": "删除", "value": "goodsSpecs:Delete", "api": "/api/goods/goodsspecs/{id}/", "method": 3},
            {"id": 365, "menu_id": "goods_menu_specs_001", "name": "导出", "value": "goodsSpecs:Export", "api": "/api/goods/goodsspecs/export_data/", "method": 1},
            {"id": 366, "menu_id": "goods_menu_specs_001", "name": "导入", "value": "goodsSpecs:Import", "api": "/api/goods/goodsspecs/import_data/", "method": 1},
            # 商品产地 (goodsOrigin)
            {"id": 371, "menu_id": "goods_menu_origin_001", "name": "查询", "value": "goodsOrigin:Search", "api": "/api/goods/goodsorigin/", "method": 0},
            {"id": 372, "menu_id": "goods_menu_origin_001", "name": "新增", "value": "goodsOrigin:Create", "api": "/api/goods/goodsorigin/", "method": 1},
            {"id": 373, "menu_id": "goods_menu_origin_001", "name": "编辑", "value": "goodsOrigin:Update", "api": "/api/goods/goodsorigin/{id}/", "method": 2},
            {"id": 374, "menu_id": "goods_menu_origin_001", "name": "删除", "value": "goodsOrigin:Delete", "api": "/api/goods/goodsorigin/{id}/", "method": 3},
            {"id": 375, "menu_id": "goods_menu_origin_001", "name": "导出", "value": "goodsOrigin:Export", "api": "/api/goods/goodsorigin/export_data/", "method": 1},
            {"id": 376, "menu_id": "goods_menu_origin_001", "name": "导入", "value": "goodsOrigin:Import", "api": "/api/goods/goodsorigin/import_data/", "method": 1},
            # 供应商 (supplier)
            {"id": 381, "menu_id": "goods_menu_supplier_001", "name": "查询", "value": "supplier:Search", "api": "/api/goods/supplier/", "method": 0},
            {"id": 382, "menu_id": "goods_menu_supplier_001", "name": "新增", "value": "supplier:Create", "api": "/api/goods/supplier/", "method": 1},
            {"id": 383, "menu_id": "goods_menu_supplier_001", "name": "编辑", "value": "supplier:Update", "api": "/api/goods/supplier/{id}/", "method": 2},
            {"id": 384, "menu_id": "goods_menu_supplier_001", "name": "删除", "value": "supplier:Delete", "api": "/api/goods/supplier/{id}/", "method": 3},
            {"id": 385, "menu_id": "goods_menu_supplier_001", "name": "导出", "value": "supplier:Export", "api": "/api/goods/supplier/export_data/", "method": 1},
            {"id": 386, "menu_id": "goods_menu_supplier_001", "name": "导入", "value": "supplier:Import", "api": "/api/goods/supplier/import_data/", "method": 1},
        ]
        self.save(MenuButton, self.menu_button_data, "商品管理菜单按钮权限")

    def init_role_permission(self):
        """为管理员角色授权商品管理菜单及按钮权限"""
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
        print("初始化完成【管理员角色商品管理菜单与按钮授权】")

    def run(self):
        self.init_goods_base_data()
        self.init_menu()
        self.init_menu_button()
        self.init_role_permission()


def main(is_delete=False):
    Initialize(is_delete).run()


if __name__ == "__main__":
    main()
