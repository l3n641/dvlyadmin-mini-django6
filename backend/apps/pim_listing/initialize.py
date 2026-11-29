import os
import sys
import django

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "application.settings")
django.setup()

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
        """初始化独立一级菜单：多平台刊登（聚合刊登工作台、产品母档案、店铺与属性映射）"""
        self.menu_data = [
            {
                "id": "pim_menu_dir_001",
                "creator_id": self.creator_id,
                "parent_id": None,
                "icon": "Promotion",
                "name": "多平台刊登",
                "sort": 26,
                "type": 0,
                "link_url": "",
                "web_path": "/pimDir",
                "component": "",
                "component_name": "",
                "status": True,
                "isautopm": False,
                "cache": False,
                "visible": True,
            },
            {
                "id": "pim_menu_workbench_001",
                "creator_id": self.creator_id,
                "parent_id": "pim_menu_dir_001",
                "icon": "UploadFilled",
                "name": "一键刊登工作台",
                "sort": 1,
                "type": 1,
                "link_url": "",
                "web_path": "/pimWorkbench",
                "component": "pimListing/listingWorkbench",
                "component_name": "listingWorkbench",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "pim_menu_profiles_001",
                "creator_id": self.creator_id,
                "parent_id": "pim_menu_dir_001",
                "icon": "Box",
                "name": "产品母档案",
                "sort": 2,
                "type": 1,
                "link_url": "",
                "web_path": "/pimProfiles",
                "component": "pimListing/masterProfiles",
                "component_name": "masterProfiles",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "pim_menu_shops_001",
                "creator_id": self.creator_id,
                "parent_id": "pim_menu_dir_001",
                "icon": "Shop",
                "name": "店铺管理",
                "sort": 3,
                "type": 1,
                "link_url": "",
                "web_path": "/pimShops",
                "component": "pimListing/shopManagement",
                "component_name": "shopManagement",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "pim_menu_settings_001",
                "creator_id": self.creator_id,
                "parent_id": "pim_menu_dir_001",
                "icon": "Setting",
                "name": "店铺与属性映射",
                "sort": 4,
                "type": 1,
                "link_url": "",
                "web_path": "/pimSettings",
                "component": "pimListing/channelSettings",
                "component_name": "channelSettings",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
        ]
        self.save(Menu, self.menu_data, "多平台刊登菜单")

    def init_menu_button(self):
        """初始化多平台刊登菜单按钮与 API 权限（ID 段 901-925）"""
        self.menu_button_data = [
            # 一键刊登工作台
            {
                "id": 901,
                "menu_id": "pim_menu_workbench_001",
                "name": "查询刊登草稿",
                "value": "listingWorkbench:Search",
                "api": "/api/pim/listings/",
                "method": 0,
            },
            {
                "id": 902,
                "menu_id": "pim_menu_workbench_001",
                "name": "新增刊登草稿",
                "value": "listingWorkbench:Create",
                "api": "/api/pim/listings/",
                "method": 1,
            },
            {
                "id": 903,
                "menu_id": "pim_menu_workbench_001",
                "name": "编辑刊登草稿",
                "value": "listingWorkbench:Update",
                "api": "/api/pim/listings/{id}/",
                "method": 2,
            },
            {
                "id": 904,
                "menu_id": "pim_menu_workbench_001",
                "name": "删除刊登草稿",
                "value": "listingWorkbench:Delete",
                "api": "/api/pim/listings/{id}/",
                "method": 3,
            },
            {
                "id": 905,
                "menu_id": "pim_menu_workbench_001",
                "name": "一键刊登发布",
                "value": "listingWorkbench:Publish",
                "api": "/api/pim/listings/{id}/publish/",
                "method": 1,
            },
            {
                "id": 906,
                "menu_id": "pim_menu_workbench_001",
                "name": "一键拆分独立草稿",
                "value": "listingWorkbench:Split",
                "api": "/api/pim/listings/{id}/split-to-singles/",
                "method": 1,
            },
            # 产品母档案
            {
                "id": 911,
                "menu_id": "pim_menu_profiles_001",
                "name": "查询",
                "value": "masterProfiles:Search",
                "api": "/api/pim/profiles/",
                "method": 0,
            },
            {
                "id": 912,
                "menu_id": "pim_menu_profiles_001",
                "name": "新增",
                "value": "masterProfiles:Create",
                "api": "/api/pim/profiles/",
                "method": 1,
            },
            {
                "id": 913,
                "menu_id": "pim_menu_profiles_001",
                "name": "编辑",
                "value": "masterProfiles:Update",
                "api": "/api/pim/profiles/{id}/",
                "method": 2,
            },
            {
                "id": 914,
                "menu_id": "pim_menu_profiles_001",
                "name": "删除",
                "value": "masterProfiles:Delete",
                "api": "/api/pim/profiles/{id}/",
                "method": 3,
            },
            {
                "id": 915,
                "menu_id": "pim_menu_profiles_001",
                "name": "搜索仓库商品",
                "value": "masterProfiles:GoodsSearch",
                "api": "/api/pim/profiles/goods-search/",
                "method": 0,
            },
            # 店铺与属性映射
            {
                "id": 921,
                "menu_id": "pim_menu_settings_001",
                "name": "查询店铺",
                "value": "channelSettings:ShopSearch",
                "api": "/api/pim/shops/",
                "method": 0,
            },
            {
                "id": 922,
                "menu_id": "pim_menu_settings_001",
                "name": "新增店铺",
                "value": "channelSettings:ShopCreate",
                "api": "/api/pim/shops/",
                "method": 1,
            },
            {
                "id": 923,
                "menu_id": "pim_menu_settings_001",
                "name": "编辑店铺",
                "value": "channelSettings:ShopUpdate",
                "api": "/api/pim/shops/{id}/",
                "method": 2,
            },
            {
                "id": 924,
                "menu_id": "pim_menu_settings_001",
                "name": "删除店铺",
                "value": "channelSettings:ShopDelete",
                "api": "/api/pim/shops/{id}/",
                "method": 3,
            },
            {
                "id": 925,
                "menu_id": "pim_menu_settings_001",
                "name": "查询属性映射",
                "value": "channelSettings:MappingSearch",
                "api": "/api/pim/attribute-mappings/",
                "method": 0,
            },
            {
                "id": 926,
                "menu_id": "pim_menu_settings_001",
                "name": "新增属性映射",
                "value": "channelSettings:MappingCreate",
                "api": "/api/pim/attribute-mappings/",
                "method": 1,
            },
            {
                "id": 927,
                "menu_id": "pim_menu_settings_001",
                "name": "编辑属性映射",
                "value": "channelSettings:MappingUpdate",
                "api": "/api/pim/attribute-mappings/{id}/",
                "method": 2,
            },
            {
                "id": 928,
                "menu_id": "pim_menu_settings_001",
                "name": "删除属性映射",
                "value": "channelSettings:MappingDelete",
                "api": "/api/pim/attribute-mappings/{id}/",
                "method": 3,
            },
            # 店铺管理
            {
                "id": 931,
                "menu_id": "pim_menu_shops_001",
                "name": "查询店铺",
                "value": "shopManagement:Search",
                "api": "/api/pim/shops/",
                "method": 0,
            },
            {
                "id": 932,
                "menu_id": "pim_menu_shops_001",
                "name": "授权新增店铺",
                "value": "shopManagement:Create",
                "api": "/api/pim/shops/",
                "method": 1,
            },
            {
                "id": 933,
                "menu_id": "pim_menu_shops_001",
                "name": "编辑店铺",
                "value": "shopManagement:Update",
                "api": "/api/pim/shops/{id}/",
                "method": 2,
            },
            {
                "id": 934,
                "menu_id": "pim_menu_shops_001",
                "name": "删除店铺",
                "value": "shopManagement:Delete",
                "api": "/api/pim/shops/{id}/",
                "method": 3,
            },
            {
                "id": 935,
                "menu_id": "pim_menu_shops_001",
                "name": "重新授权店铺",
                "value": "shopManagement:Reauthorize",
                "api": "/api/pim/shops/{id}/reauthorize/",
                "method": 1,
            },
            {
                "id": 936,
                "menu_id": "pim_menu_shops_001",
                "name": "切换平台仓同步",
                "value": "shopManagement:ToggleSync",
                "api": "/api/pim/shops/{id}/toggle-sync/",
                "method": 1,
            },
            {
                "id": 937,
                "menu_id": "pim_menu_shops_001",
                "name": "刷新店铺令牌",
                "value": "shopManagement:RefreshToken",
                "api": "/api/pim/shops/{id}/refresh-token/",
                "method": 1,
            },
            {
                "id": 938,
                "menu_id": "pim_menu_shops_001",
                "name": "查看美客多OAuth配置",
                "value": "shopManagement:MeliConfigView",
                "api": "/api/pim/oauth/mercado/config/",
                "method": 0,
            },
            {
                "id": 939,
                "menu_id": "pim_menu_shops_001",
                "name": "保存美客多OAuth配置",
                "value": "shopManagement:MeliConfigUpdate",
                "api": "/api/pim/oauth/mercado/config/",
                "method": 2,
            },
            {
                "id": 940,
                "menu_id": "pim_menu_shops_001",
                "name": "发起美客多OAuth授权",
                "value": "shopManagement:MeliAuthorize",
                "api": "/api/pim/oauth/mercado/authorize-url/",
                "method": 1,
            },
            {
                "id": 941,
                "menu_id": "pim_menu_shops_001",
                "name": "美客多授权码换取令牌",
                "value": "shopManagement:MeliExchange",
                "api": "/api/pim/oauth/mercado/exchange/",
                "method": 1,
            },
        ]
        self.save(MenuButton, self.menu_button_data, "多平台刊登菜单按钮权限")

    def init_role_permission(self):
        """为管理员角色授权多平台刊登菜单及按钮权限"""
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
        print("初始化完成【管理员角色多平台刊登菜单与按钮授权】")

    def run(self):
        self.init_menu()
        self.init_menu_button()
        self.init_role_permission()


def main(is_delete=False):
    Initialize(is_delete).run()


if __name__ == "__main__":
    main()
