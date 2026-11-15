import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "application.settings")
django.setup()

from mysystem.models import Menu, MenuButton, Role, RoleMenuPermission, RoleMenuButtonPermission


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
        """初始化收货管理菜单"""
        self.menu_data = [
            {
                "id": "inbound_menu_dir_001",
                "creator_id": self.creator_id,
                "parent_id": None,
                "icon": "Box",
                "name": "收货管理",
                "sort": 21,
                "type": 0,
                "link_url": "",
                "web_path": "/inboundDir",
                "component": "",
                "component_name": "",
                "status": True,
                "isautopm": False,
                "cache": False,
                "visible": True,
            },
            {
                "id": "inbound_menu_asn_001",
                "creator_id": self.creator_id,
                "parent_id": "inbound_menu_dir_001",
                "icon": "Document",
                "name": "到货通知书",
                "sort": 1,
                "type": 1,
                "link_url": "",
                "web_path": "/asn",
                "component": "inbound/asn",
                "component_name": "asn",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "inbound_menu_predelivery_001",
                "creator_id": self.creator_id,
                "parent_id": "inbound_menu_dir_001",
                "icon": "Clock",
                "name": "待到货",
                "sort": 2,
                "type": 1,
                "link_url": "",
                "web_path": "/predeliverystock",
                "component": "inbound/predeliverystock",
                "component_name": "predeliverystock",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "inbound_menu_preload_001",
                "creator_id": self.creator_id,
                "parent_id": "inbound_menu_dir_001",
                "icon": "Download",
                "name": "待卸货",
                "sort": 3,
                "type": 1,
                "link_url": "",
                "web_path": "/preloadstock",
                "component": "inbound/preloadstock",
                "component_name": "preloadstock",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "inbound_menu_presort_001",
                "creator_id": self.creator_id,
                "parent_id": "inbound_menu_dir_001",
                "icon": "SetUp",
                "name": "待分拣",
                "sort": 4,
                "type": 1,
                "link_url": "",
                "web_path": "/presortstock",
                "component": "inbound/presortstock",
                "component_name": "presortstock",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "inbound_menu_sortstock_001",
                "creator_id": self.creator_id,
                "parent_id": "inbound_menu_dir_001",
                "icon": "Sell",
                "name": "已分拣",
                "sort": 5,
                "type": 1,
                "link_url": "",
                "web_path": "/sortstock",
                "component": "inbound/sortstock",
                "component_name": "sortstock",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "inbound_menu_shortage_001",
                "creator_id": self.creator_id,
                "parent_id": "inbound_menu_dir_001",
                "icon": "Warning",
                "name": "来货短少",
                "sort": 6,
                "type": 1,
                "link_url": "",
                "web_path": "/shortage",
                "component": "inbound/shortage",
                "component_name": "shortage",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "inbound_menu_more_001",
                "creator_id": self.creator_id,
                "parent_id": "inbound_menu_dir_001",
                "icon": "CirclePlus",
                "name": "多到货",
                "sort": 7,
                "type": 1,
                "link_url": "",
                "web_path": "/more",
                "component": "inbound/more",
                "component_name": "more",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "inbound_menu_finish_001",
                "creator_id": self.creator_id,
                "parent_id": "inbound_menu_dir_001",
                "icon": "Finished",
                "name": "收货明细",
                "sort": 8,
                "type": 1,
                "link_url": "",
                "web_path": "/asnfinish",
                "component": "inbound/asnfinish",
                "component_name": "asnfinish",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
        ]
        self.save(Menu, self.menu_data, "收货管理菜单")

    def init_menu_button(self):
        """初始化收货管理菜单按钮权限"""
        self.menu_button_data = [
            # 到货通知书 (asn)
            {"id": 401, "menu_id": "inbound_menu_asn_001", "name": "查询", "value": "asn:Search", "api": "/api/inbound/asnlist/", "method": 0},
            {"id": 402, "menu_id": "inbound_menu_asn_001", "name": "新增", "value": "asn:Create", "api": "/api/inbound/asnlist/", "method": 1},
            {"id": 403, "menu_id": "inbound_menu_asn_001", "name": "编辑", "value": "asn:Update", "api": "/api/inbound/asnlist/{id}/", "method": 2},
            {"id": 404, "menu_id": "inbound_menu_asn_001", "name": "删除", "value": "asn:Delete", "api": "/api/inbound/asnlist/{id}/", "method": 3},
            {"id": 405, "menu_id": "inbound_menu_asn_001", "name": "导出", "value": "asn:Export", "api": "/api/inbound/asnlist/export_data/", "method": 1},
            {"id": 406, "menu_id": "inbound_menu_asn_001", "name": "查看", "value": "asn:ViewPrint", "api": "/api/inbound/asnlist/{id}/view_print/", "method": 0},
            {"id": 407, "menu_id": "inbound_menu_asn_001", "name": "确认到货", "value": "asn:Preload", "api": "/api/inbound/asnlist/{id}/preload/", "method": 1},
            {"id": 408, "menu_id": "inbound_menu_asn_001", "name": "确认卸货", "value": "asn:Presort", "api": "/api/inbound/asnlist/{id}/presort/", "method": 1},
            {"id": 409, "menu_id": "inbound_menu_asn_001", "name": "确认分拣", "value": "asn:Sorted", "api": "/api/inbound/asnlist/{id}/sorted/", "method": 1},
            # 待到货 (predeliverystock)
            {"id": 411, "menu_id": "inbound_menu_predelivery_001", "name": "查询", "value": "predeliverystock:Search", "api": "/api/inbound/asndetail/", "method": 0},
            {"id": 412, "menu_id": "inbound_menu_predelivery_001", "name": "导出", "value": "predeliverystock:Export", "api": "/api/inbound/asndetail/export_data/", "method": 1},
            # 待卸货 (preloadstock)
            {"id": 421, "menu_id": "inbound_menu_preload_001", "name": "查询", "value": "preloadstock:Search", "api": "/api/inbound/asndetail/", "method": 0},
            {"id": 422, "menu_id": "inbound_menu_preload_001", "name": "导出", "value": "preloadstock:Export", "api": "/api/inbound/asndetail/export_data/", "method": 1},
            # 待分拣 (presortstock)
            {"id": 431, "menu_id": "inbound_menu_presort_001", "name": "查询", "value": "presortstock:Search", "api": "/api/inbound/asndetail/", "method": 0},
            {"id": 432, "menu_id": "inbound_menu_presort_001", "name": "导出", "value": "presortstock:Export", "api": "/api/inbound/asndetail/export_data/", "method": 1},
            # 已分拣 (sortstock)
            {"id": 441, "menu_id": "inbound_menu_sortstock_001", "name": "查询", "value": "sortstock:Search", "api": "/api/inbound/asndetail/", "method": 0},
            {"id": 442, "menu_id": "inbound_menu_sortstock_001", "name": "导出", "value": "sortstock:Export", "api": "/api/inbound/asndetail/export_data/", "method": 1},
            {"id": 443, "menu_id": "inbound_menu_sortstock_001", "name": "上架", "value": "sortstock:MoveToBin", "api": "/api/inbound/asndetail/{id}/movetobin/", "method": 1},
            # 来货短少 (shortage)
            {"id": 451, "menu_id": "inbound_menu_shortage_001", "name": "查询", "value": "shortage:Search", "api": "/api/inbound/asndetail/", "method": 0},
            {"id": 452, "menu_id": "inbound_menu_shortage_001", "name": "导出", "value": "shortage:Export", "api": "/api/inbound/asndetail/export_data/", "method": 1},
            # 多到货 (more)
            {"id": 461, "menu_id": "inbound_menu_more_001", "name": "查询", "value": "more:Search", "api": "/api/inbound/asndetail/", "method": 0},
            {"id": 462, "menu_id": "inbound_menu_more_001", "name": "导出", "value": "more:Export", "api": "/api/inbound/asndetail/export_data/", "method": 1},
            # 收货明细 (asnfinish)
            {"id": 471, "menu_id": "inbound_menu_finish_001", "name": "查询", "value": "asnfinish:Search", "api": "/api/inbound/asndetail/", "method": 0},
            {"id": 472, "menu_id": "inbound_menu_finish_001", "name": "导出", "value": "asnfinish:Export", "api": "/api/inbound/asndetail/export_data/", "method": 1},
        ]
        self.save(MenuButton, self.menu_button_data, "收货管理菜单按钮权限")

    def init_role_permission(self):
        """为管理员角色授权收货管理菜单及按钮权限"""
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
        print("初始化完成【管理员角色收货管理菜单与按钮授权】")

    def run(self):
        self.init_menu()
        self.init_menu_button()
        self.init_role_permission()


def main(is_delete=False):
    Initialize(is_delete).run()


if __name__ == "__main__":
    main()
