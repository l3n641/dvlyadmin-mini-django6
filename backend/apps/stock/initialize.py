import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "application.settings")
django.setup()

from apps.stock.services import backfill_stock_from_inbound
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
        """初始化库存管理菜单"""
        self.menu_data = [
            {
                "id": "stock_menu_dir_001",
                "creator_id": self.creator_id,
                "parent_id": None,
                "icon": "Goods",
                "name": "库存管理",
                "sort": 22,
                "type": 0,
                "link_url": "",
                "web_path": "/stockDir",
                "component": "",
                "component_name": "",
                "status": True,
                "isautopm": False,
                "cache": False,
                "visible": True,
            },
            {
                "id": "stock_menu_list_001",
                "creator_id": self.creator_id,
                "parent_id": "stock_menu_dir_001",
                "icon": "List",
                "name": "库存列表",
                "sort": 1,
                "type": 1,
                "link_url": "",
                "web_path": "/stocklist",
                "component": "stock/stocklist",
                "component_name": "stocklist",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "stock_menu_bin_001",
                "creator_id": self.creator_id,
                "parent_id": "stock_menu_dir_001",
                "icon": "Grid",
                "name": "库位列表",
                "sort": 2,
                "type": 1,
                "link_url": "",
                "web_path": "/stockbinlist",
                "component": "stock/stockbinlist",
                "component_name": "stockbinlist",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "stock_menu_empty_001",
                "creator_id": self.creator_id,
                "parent_id": "stock_menu_dir_001",
                "icon": "Folder",
                "name": "空库位",
                "sort": 3,
                "type": 1,
                "link_url": "",
                "web_path": "/emptybin",
                "component": "stock/emptybin",
                "component_name": "emptybin",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "stock_menu_occupied_001",
                "creator_id": self.creator_id,
                "parent_id": "stock_menu_dir_001",
                "icon": "FolderOpened",
                "name": "有货库位",
                "sort": 4,
                "type": 1,
                "link_url": "",
                "web_path": "/occupiedbin",
                "component": "stock/occupiedbin",
                "component_name": "occupiedbin",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "stock_menu_cyclecount_001",
                "creator_id": self.creator_id,
                "parent_id": "stock_menu_dir_001",
                "icon": "Refresh",
                "name": "动态盘点",
                "sort": 5,
                "type": 1,
                "link_url": "",
                "web_path": "/cyclecount",
                "component": "stock/cyclecount",
                "component_name": "cyclecount",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "stock_menu_ccrec_001",
                "creator_id": self.creator_id,
                "parent_id": "stock_menu_dir_001",
                "icon": "Tickets",
                "name": "盘点记录",
                "sort": 6,
                "type": 1,
                "link_url": "",
                "web_path": "/cyclecountrecorder",
                "component": "stock/cyclecountrecorder",
                "component_name": "cyclecountrecorder",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "stock_menu_handcount_001",
                "creator_id": self.creator_id,
                "parent_id": "stock_menu_dir_001",
                "icon": "EditPen",
                "name": "单项盘点",
                "sort": 7,
                "type": 1,
                "link_url": "",
                "web_path": "/handcount",
                "component": "stock/handcount",
                "component_name": "handcount",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "stock_menu_hcrec_001",
                "creator_id": self.creator_id,
                "parent_id": "stock_menu_dir_001",
                "icon": "DocumentChecked",
                "name": "单项盘点记录",
                "sort": 8,
                "type": 1,
                "link_url": "",
                "web_path": "/handcountrecorder",
                "component": "stock/handcountrecorder",
                "component_name": "handcountrecorder",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "stock_menu_costlayer_001",
                "creator_id": self.creator_id,
                "parent_id": "stock_menu_dir_001",
                "icon": "Coin",
                "name": "库存成本批次",
                "sort": 9,
                "type": 1,
                "link_url": "",
                "web_path": "/costlayer",
                "component": "stock/costlayer",
                "component_name": "costlayer",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
        ]
        self.save(Menu, self.menu_data, "库存管理菜单")

    def init_menu_button(self):
        """初始化库存管理菜单按钮"""
        self.menu_button_data = [
            # 库存列表 (stocklist)
            {"id": 501, "menu_id": "stock_menu_list_001", "name": "查询", "value": "stocklist:Search", "api": "/api/stock/stocklist/", "method": 0},
            {"id": 502, "menu_id": "stock_menu_list_001", "name": "导出", "value": "stocklist:Export", "api": "/api/stock/stocklist/export_data/", "method": 1},
            {"id": 503, "menu_id": "stock_menu_list_001", "name": "同步", "value": "stocklist:Sync", "api": "/api/stock/stocklist/sync/", "method": 1},
            # 库位列表 (stockbinlist)
            {"id": 511, "menu_id": "stock_menu_bin_001", "name": "查询", "value": "stockbinlist:Search", "api": "/api/stock/stockbinlist/", "method": 0},
            {"id": 512, "menu_id": "stock_menu_bin_001", "name": "导出", "value": "stockbinlist:Export", "api": "/api/stock/stockbinlist/export_data/", "method": 1},
            {"id": 513, "menu_id": "stock_menu_bin_001", "name": "移库", "value": "stockbinlist:MoveToBin", "api": "/api/stock/stockbinlist/{id}/movetobin/", "method": 1},
            # 空库位 (emptybin)
            {"id": 521, "menu_id": "stock_menu_empty_001", "name": "查询", "value": "emptybin:Search", "api": "/api/stock/emptybin/", "method": 0},
            {"id": 522, "menu_id": "stock_menu_empty_001", "name": "导出", "value": "emptybin:Export", "api": "/api/stock/emptybin/export_data/", "method": 1},
            # 有货库位 (occupiedbin)
            {"id": 531, "menu_id": "stock_menu_occupied_001", "name": "查询", "value": "occupiedbin:Search", "api": "/api/stock/occupiedbin/", "method": 0},
            {"id": 532, "menu_id": "stock_menu_occupied_001", "name": "导出", "value": "occupiedbin:Export", "api": "/api/stock/occupiedbin/export_data/", "method": 1},
            # 动态盘点 (cyclecount)
            {"id": 541, "menu_id": "stock_menu_cyclecount_001", "name": "查询", "value": "cyclecount:Search", "api": "/api/stock/cyclecount/", "method": 0},
            {"id": 542, "menu_id": "stock_menu_cyclecount_001", "name": "生成盘点表", "value": "cyclecount:Generate", "api": "/api/stock/cyclecount/generate/", "method": 1},
            {"id": 543, "menu_id": "stock_menu_cyclecount_001", "name": "确认结果", "value": "cyclecount:Confirm", "api": "/api/stock/cyclecount/confirm/", "method": 1},
            {"id": 544, "menu_id": "stock_menu_cyclecount_001", "name": "复盘", "value": "cyclecount:Reset", "api": "/api/stock/cyclecount/{id}/reset/", "method": 1},
            {"id": 545, "menu_id": "stock_menu_cyclecount_001", "name": "导出", "value": "cyclecount:Export", "api": "/api/stock/cyclecount/export_data/", "method": 1},
            # 盘点记录 (cyclecountrecorder)
            {"id": 551, "menu_id": "stock_menu_ccrec_001", "name": "查询", "value": "cyclecountrecorder:Search", "api": "/api/stock/cyclecountrecorder/", "method": 0},
            {"id": 552, "menu_id": "stock_menu_ccrec_001", "name": "导出", "value": "cyclecountrecorder:Export", "api": "/api/stock/cyclecountrecorder/export_data/", "method": 1},
            # 单项盘点 (handcount)
            {"id": 561, "menu_id": "stock_menu_handcount_001", "name": "查询", "value": "handcount:Search", "api": "/api/stock/handcount/", "method": 0},
            {"id": 562, "menu_id": "stock_menu_handcount_001", "name": "单项盘点", "value": "handcount:Generate", "api": "/api/stock/handcount/generate/", "method": 1},
            {"id": 563, "menu_id": "stock_menu_handcount_001", "name": "确认结果", "value": "handcount:Confirm", "api": "/api/stock/handcount/confirm/", "method": 1},
            {"id": 564, "menu_id": "stock_menu_handcount_001", "name": "复盘", "value": "handcount:Reset", "api": "/api/stock/handcount/{id}/reset/", "method": 1},
            {"id": 565, "menu_id": "stock_menu_handcount_001", "name": "导出", "value": "handcount:Export", "api": "/api/stock/handcount/export_data/", "method": 1},
            # 单项盘点记录 (handcountrecorder)
            {"id": 571, "menu_id": "stock_menu_hcrec_001", "name": "查询", "value": "handcountrecorder:Search", "api": "/api/stock/handcountrecorder/", "method": 0},
            {"id": 572, "menu_id": "stock_menu_hcrec_001", "name": "导出", "value": "handcountrecorder:Export", "api": "/api/stock/handcountrecorder/export_data/", "method": 1},
            # 库存成本批次 (costlayer)
            {"id": 581, "menu_id": "stock_menu_costlayer_001", "name": "查询", "value": "costlayer:Search", "api": "/api/stock/costlayer/", "method": 0},
            {"id": 582, "menu_id": "stock_menu_costlayer_001", "name": "导出", "value": "costlayer:Export", "api": "/api/stock/costlayer/export_data/", "method": 1},
            {"id": 583, "menu_id": "stock_menu_costlayer_001", "name": "初始化期初批次", "value": "costlayer:InitOpening", "api": "/api/stock/costlayer/init_opening/", "method": 1},
            {"id": 584, "menu_id": "stock_menu_costlayer_001", "name": "查看分摊明细", "value": "costlayer:ViewAllocation", "api": "/api/stock/costallocation/", "method": 0},
        ]
        self.save(MenuButton, self.menu_button_data, "库存管理菜单按钮权限")

    def init_role_permission(self):
        """为管理员角色授权库存管理菜单及按钮权限"""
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
        print("初始化完成【管理员角色库存管理菜单与按钮授权】")

    def run(self):
        self.init_menu()
        self.init_menu_button()
        self.init_role_permission()
        res = backfill_stock_from_inbound()
        print(f"初始化完成【库存数据同步】: {res}")


def main(is_delete=False):
    Initialize(is_delete).run()


if __name__ == "__main__":
    main()
