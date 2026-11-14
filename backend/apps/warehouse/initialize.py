import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "application.settings")
django.setup()

from mysystem.models import Menu, MenuButton, Role, RoleMenuPermission, RoleMenuButtonPermission
from apps.warehouse.models import BinProperty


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

    def init_bin_property(self):
        """初始化GreaterWMS内置的4个库位属性"""
        data = [
            {
                "id": "wh_binprop_normal_001",
                "creator_id": self.creator_id,
                "bin_property": "正常库位",
                "bin_property_code": "Normal",
                "is_default": True,
                "remark": "GreaterWMS系统默认：正常库位",
            },
            {
                "id": "wh_binprop_damage_002",
                "creator_id": self.creator_id,
                "bin_property": "破损",
                "bin_property_code": "Damage",
                "is_default": True,
                "remark": "GreaterWMS系统默认：破损库位",
            },
            {
                "id": "wh_binprop_inspection_003",
                "creator_id": self.creator_id,
                "bin_property": "质检",
                "bin_property_code": "Inspection",
                "is_default": True,
                "remark": "GreaterWMS系统默认：质检库位",
            },
            {
                "id": "wh_binprop_holding_004",
                "creator_id": self.creator_id,
                "bin_property": "锁货",
                "bin_property_code": "Holding",
                "is_default": True,
                "remark": "GreaterWMS系统默认：锁货库位",
            },
        ]
        self.save(BinProperty, data, "仓库库位属性表")

    def init_menu(self):
        """初始化仓库设置菜单"""
        self.menu_data = [
            {
                "id": "wh_menu_dir_001",
                "creator_id": self.creator_id,
                "parent_id": None,
                "icon": "Box",
                "name": "仓库设置",
                "sort": 25,
                "type": 0,
                "link_url": "",
                "web_path": "/warehouseDir",
                "component": "",
                "component_name": "",
                "status": True,
                "isautopm": False,
                "cache": False,
                "visible": True,
            },
            {
                "id": "wh_menu_set_001",
                "creator_id": self.creator_id,
                "parent_id": "wh_menu_dir_001",
                "icon": "OfficeBuilding",
                "name": "仓库设置",
                "sort": 1,
                "type": 1,
                "link_url": "",
                "web_path": "/warehouseSet",
                "component": "warehouse/warehouseSet/warehouseSet",
                "component_name": "warehouseSet",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "wh_menu_binset_001",
                "creator_id": self.creator_id,
                "parent_id": "wh_menu_dir_001",
                "icon": "Grid",
                "name": "库位设置",
                "sort": 2,
                "type": 1,
                "link_url": "",
                "web_path": "/binSet",
                "component": "warehouse/binSet/binSet",
                "component_name": "binSet",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "wh_menu_binsize_001",
                "creator_id": self.creator_id,
                "parent_id": "wh_menu_dir_001",
                "icon": "ScaleToOriginal",
                "name": "库位尺寸",
                "sort": 3,
                "type": 1,
                "link_url": "",
                "web_path": "/binSize",
                "component": "warehouse/binSize/binSize",
                "component_name": "binSize",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "wh_menu_binprop_001",
                "creator_id": self.creator_id,
                "parent_id": "wh_menu_dir_001",
                "icon": "CollectionTag",
                "name": "库位属性",
                "sort": 4,
                "type": 1,
                "link_url": "",
                "web_path": "/binProperty",
                "component": "warehouse/binProperty/binProperty",
                "component_name": "binProperty",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
        ]
        self.save(Menu, self.menu_data, "仓库设置菜单")

    def init_menu_button(self):
        """初始化仓库菜单按钮权限"""
        self.menu_button_data = [
            # 仓库设置 (warehouseSet)
            {"id": 201, "menu_id": "wh_menu_set_001", "name": "查询", "value": "warehouseSet:Search", "api": "/api/warehouse/warehouse/", "method": 0},
            {"id": 202, "menu_id": "wh_menu_set_001", "name": "新增", "value": "warehouseSet:Create", "api": "/api/warehouse/warehouse/", "method": 1},
            {"id": 203, "menu_id": "wh_menu_set_001", "name": "编辑", "value": "warehouseSet:Update", "api": "/api/warehouse/warehouse/{id}/", "method": 2},
            {"id": 204, "menu_id": "wh_menu_set_001", "name": "删除", "value": "warehouseSet:Delete", "api": "/api/warehouse/warehouse/{id}/", "method": 3},
            {"id": 205, "menu_id": "wh_menu_set_001", "name": "导出", "value": "warehouseSet:Export", "api": "/api/warehouse/warehouse/export_data/", "method": 1},
            {"id": 206, "menu_id": "wh_menu_set_001", "name": "导入", "value": "warehouseSet:Import", "api": "/api/warehouse/warehouse/import_data/", "method": 1},
            {"id": 207, "menu_id": "wh_menu_set_001", "name": "发布", "value": "warehouseSet:Publish", "api": "/api/warehouse/warehouse/publish/", "method": 1},
            # 库位设置 (binSet)
            {"id": 211, "menu_id": "wh_menu_binset_001", "name": "查询", "value": "binSet:Search", "api": "/api/warehouse/binset/", "method": 0},
            {"id": 212, "menu_id": "wh_menu_binset_001", "name": "新增", "value": "binSet:Create", "api": "/api/warehouse/binset/", "method": 1},
            {"id": 213, "menu_id": "wh_menu_binset_001", "name": "编辑", "value": "binSet:Update", "api": "/api/warehouse/binset/{id}/", "method": 2},
            {"id": 214, "menu_id": "wh_menu_binset_001", "name": "删除", "value": "binSet:Delete", "api": "/api/warehouse/binset/{id}/", "method": 3},
            {"id": 215, "menu_id": "wh_menu_binset_001", "name": "导出", "value": "binSet:Export", "api": "/api/warehouse/binset/export_data/", "method": 1},
            {"id": 216, "menu_id": "wh_menu_binset_001", "name": "导入", "value": "binSet:Import", "api": "/api/warehouse/binset/import_data/", "method": 1},
            # 库位尺寸 (binSize)
            {"id": 221, "menu_id": "wh_menu_binsize_001", "name": "查询", "value": "binSize:Search", "api": "/api/warehouse/binsize/", "method": 0},
            {"id": 222, "menu_id": "wh_menu_binsize_001", "name": "新增", "value": "binSize:Create", "api": "/api/warehouse/binsize/", "method": 1},
            {"id": 223, "menu_id": "wh_menu_binsize_001", "name": "编辑", "value": "binSize:Update", "api": "/api/warehouse/binsize/{id}/", "method": 2},
            {"id": 224, "menu_id": "wh_menu_binsize_001", "name": "删除", "value": "binSize:Delete", "api": "/api/warehouse/binsize/{id}/", "method": 3},
            {"id": 225, "menu_id": "wh_menu_binsize_001", "name": "导出", "value": "binSize:Export", "api": "/api/warehouse/binsize/export_data/", "method": 1},
            {"id": 226, "menu_id": "wh_menu_binsize_001", "name": "导入", "value": "binSize:Import", "api": "/api/warehouse/binsize/import_data/", "method": 1},
            # 库位属性 (binProperty)
            {"id": 231, "menu_id": "wh_menu_binprop_001", "name": "查询", "value": "binProperty:Search", "api": "/api/warehouse/binproperty/", "method": 0},
            {"id": 232, "menu_id": "wh_menu_binprop_001", "name": "新增", "value": "binProperty:Create", "api": "/api/warehouse/binproperty/", "method": 1},
            {"id": 233, "menu_id": "wh_menu_binprop_001", "name": "编辑", "value": "binProperty:Update", "api": "/api/warehouse/binproperty/{id}/", "method": 2},
            {"id": 234, "menu_id": "wh_menu_binprop_001", "name": "删除", "value": "binProperty:Delete", "api": "/api/warehouse/binproperty/{id}/", "method": 3},
            {"id": 235, "menu_id": "wh_menu_binprop_001", "name": "导出", "value": "binProperty:Export", "api": "/api/warehouse/binproperty/export_data/", "method": 1},
        ]
        self.save(MenuButton, self.menu_button_data, "仓库菜单按钮权限")

    def init_role_permission(self):
        """为管理员角色授权仓库菜单及按钮权限"""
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
        print("初始化完成【管理员角色仓库菜单与按钮授权】")

    def run(self):
        self.init_bin_property()
        self.init_menu()
        self.init_menu_button()
        self.init_role_permission()


def main(is_delete=False):
    Initialize(is_delete).run()


if __name__ == "__main__":
    main()
