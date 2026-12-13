import os
import sys
import django

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "application.settings")
django.setup()

from apps.outbound.models import Customer, Driver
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

    def init_outbound_base_data(self):
        """初始化默认客户与司机数据"""
        customer_data = [
            {
                "id": "outbound_customer_default_001",
                "creator_id": self.creator_id,
                "customer_name": "默认客户",
                "customer_city": "深圳市",
                "customer_address": "福田区深南大道100号",
                "customer_contact": "13800138888",
                "customer_manager": "王经理",
                "customer_level": 1,
                "creater": "系统",
            },
            {
                "id": "outbound_customer_default_002",
                "creator_id": self.creator_id,
                "customer_name": "华南数码直营店",
                "customer_city": "广州市",
                "customer_address": "天河区天河路208号",
                "customer_contact": "13900139999",
                "customer_manager": "李店长",
                "customer_level": 2,
                "creater": "系统",
            },
            {
                "id": "outbound_customer_default_003",
                "creator_id": self.creator_id,
                "customer_name": "华东电商分拨中心",
                "customer_city": "上海市",
                "customer_address": "浦东新区张江路88号",
                "customer_contact": "13700137777",
                "customer_manager": "赵主管",
                "customer_level": 1,
                "creater": "系统",
            },
        ]
        self.save(Customer, customer_data, "发货客户基础数据")

        driver_data = [
            {
                "id": "outbound_driver_default_001",
                "creator_id": self.creator_id,
                "driver_name": "张师傅",
                "license_plate": "粤B·88668",
                "contact": "13600136001",
                "creater": "系统",
            },
            {
                "id": "outbound_driver_default_002",
                "creator_id": self.creator_id,
                "driver_name": "李师傅",
                "license_plate": "粤A·66886",
                "contact": "13600136002",
                "creater": "系统",
            },
            {
                "id": "outbound_driver_default_003",
                "creator_id": self.creator_id,
                "driver_name": "王师傅",
                "license_plate": "沪A·99889",
                "contact": "13600136003",
                "creater": "系统",
            },
        ]
        self.save(Driver, driver_data, "派送司机基础数据")

    def init_menu(self):
        """初始化发货管理菜单"""
        self.menu_data = [
            {
                "id": "outbound_menu_dir_001",
                "creator_id": self.creator_id,
                "parent_id": None,
                "icon": "Van",
                "name": "发货管理",
                "sort": 23,
                "type": 0,
                "link_url": "",
                "web_path": "/outboundDir",
                "component": "",
                "component_name": "",
                "status": True,
                "isautopm": False,
                "cache": False,
                "visible": True,
            },
            {
                "id": "outbound_menu_dn_001",
                "creator_id": self.creator_id,
                "parent_id": "outbound_menu_dir_001",
                "icon": "Document",
                "name": "发货单",
                "sort": 1,
                "type": 1,
                "link_url": "",
                "web_path": "/dn",
                "component": "outbound/dn",
                "component_name": "dn",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "outbound_menu_freshorder_001",
                "creator_id": self.creator_id,
                "parent_id": "outbound_menu_dir_001",
                "icon": "DocumentAdd",
                "name": "预发货单",
                "sort": 2,
                "type": 1,
                "link_url": "",
                "web_path": "/freshorder",
                "component": "outbound/freshorder",
                "component_name": "freshorder",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "outbound_menu_neworder_001",
                "creator_id": self.creator_id,
                "parent_id": "outbound_menu_dir_001",
                "icon": "Checked",
                "name": "新发货单",
                "sort": 3,
                "type": 1,
                "link_url": "",
                "web_path": "/neworder",
                "component": "outbound/neworder",
                "component_name": "neworder",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "outbound_menu_backorder_001",
                "creator_id": self.creator_id,
                "parent_id": "outbound_menu_dir_001",
                "icon": "Warning",
                "name": "欠货订单",
                "sort": 4,
                "type": 1,
                "link_url": "",
                "web_path": "/backorder",
                "component": "outbound/backorder",
                "component_name": "backorder",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "outbound_menu_pickstock_001",
                "creator_id": self.creator_id,
                "parent_id": "outbound_menu_dir_001",
                "icon": "ShoppingCart",
                "name": "待拣货",
                "sort": 5,
                "type": 1,
                "link_url": "",
                "web_path": "/pickstock",
                "component": "outbound/pickstock",
                "component_name": "pickstock",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "outbound_menu_wavepick_001",
                "creator_id": self.creator_id,
                "parent_id": "outbound_menu_dir_001",
                "icon": "Files",
                "name": "波次拣货",
                "sort": 6,
                "type": 1,
                "link_url": "",
                "web_path": "/wavepick",
                "component": "outbound/wavepick",
                "component_name": "wavepick",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "outbound_menu_pickedstock_001",
                "creator_id": self.creator_id,
                "parent_id": "outbound_menu_dir_001",
                "icon": "ShoppingCartFull",
                "name": "已拣货",
                "sort": 7,
                "type": 1,
                "link_url": "",
                "web_path": "/pickedstock",
                "component": "outbound/pickedstock",
                "component_name": "pickedstock",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "outbound_menu_pickinglist_001",
                "creator_id": self.creator_id,
                "parent_id": "outbound_menu_dir_001",
                "icon": "List",
                "name": "拣货单明细",
                "sort": 8,
                "type": 1,
                "link_url": "",
                "web_path": "/pickinglist",
                "component": "outbound/pickinglist",
                "component_name": "pickinglist",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "outbound_menu_shippedstock_001",
                "creator_id": self.creator_id,
                "parent_id": "outbound_menu_dir_001",
                "icon": "Van",
                "name": "已发货",
                "sort": 9,
                "type": 1,
                "link_url": "",
                "web_path": "/shippedstock",
                "component": "outbound/shippedstock",
                "component_name": "shippedstock",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "outbound_menu_pod_001",
                "creator_id": self.creator_id,
                "parent_id": "outbound_menu_dir_001",
                "icon": "Finished",
                "name": "签收回单",
                "sort": 10,
                "type": 1,
                "link_url": "",
                "web_path": "/pod",
                "component": "outbound/pod",
                "component_name": "pod",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
            {
                "id": "outbound_menu_profit_001",
                "creator_id": self.creator_id,
                "parent_id": "outbound_menu_dir_001",
                "icon": "DataAnalysis",
                "name": "利润统计(FIFO)",
                "sort": 11,
                "type": 1,
                "link_url": "",
                "web_path": "/profit",
                "component": "outbound/profit",
                "component_name": "profit",
                "status": True,
                "isautopm": False,
                "cache": True,
                "visible": True,
            },
        ]
        self.save(Menu, self.menu_data, "发货管理菜单")

    def init_menu_button(self):
        """初始化发货管理菜单按钮权限"""
        self.menu_button_data = [
            # 发货单 (dn)
            {"id": 601, "menu_id": "outbound_menu_dn_001", "name": "查询", "value": "dn:Search", "api": "/api/outbound/dnlist/", "method": 0},
            {"id": 602, "menu_id": "outbound_menu_dn_001", "name": "新增", "value": "dn:Create", "api": "/api/outbound/dnlist/", "method": 1},
            {"id": 603, "menu_id": "outbound_menu_dn_001", "name": "编辑", "value": "dn:Update", "api": "/api/outbound/dnlist/{id}/", "method": 2},
            {"id": 604, "menu_id": "outbound_menu_dn_001", "name": "删除", "value": "dn:Delete", "api": "/api/outbound/dnlist/{id}/", "method": 3},
            {"id": 605, "menu_id": "outbound_menu_dn_001", "name": "导出", "value": "dn:Export", "api": "/api/outbound/dnlist/export_data/", "method": 1},
            {"id": 606, "menu_id": "outbound_menu_dn_001", "name": "查看", "value": "dn:ViewPrint", "api": "/api/outbound/dnlist/{id}/view_print/", "method": 0},
            {"id": 607, "menu_id": "outbound_menu_dn_001", "name": "确认订单", "value": "dn:NewOrder", "api": "/api/outbound/dnlist/{id}/neworder/", "method": 1},
            {"id": 608, "menu_id": "outbound_menu_dn_001", "name": "生成拣货单", "value": "dn:OrderRelease", "api": "/api/outbound/dnlist/{id}/orderrelease/", "method": 1},
            {"id": 609, "menu_id": "outbound_menu_dn_001", "name": "全部生成拣货单", "value": "dn:OrderReleaseAll", "api": "/api/outbound/dnlist/orderrelease/", "method": 1},
            {"id": 610, "menu_id": "outbound_menu_dn_001", "name": "打印拣货单", "value": "dn:PickingList", "api": "/api/outbound/dnlist/{id}/pickinglist/", "method": 0},
            {"id": 611, "menu_id": "outbound_menu_dn_001", "name": "确认拣货", "value": "dn:Picked", "api": "/api/outbound/dnlist/{id}/picked/", "method": 1},
            {"id": 612, "menu_id": "outbound_menu_dn_001", "name": "装车发货", "value": "dn:Dispatch", "api": "/api/outbound/dnlist/{id}/dispatch/", "method": 1},
            {"id": 613, "menu_id": "outbound_menu_dn_001", "name": "签收回单", "value": "dn:Pod", "api": "/api/outbound/dnlist/{id}/pod/", "method": 1},
            {"id": 614, "menu_id": "outbound_menu_dn_001", "name": "生成波次拣货", "value": "dn:CreateWave", "api": "/api/outbound/wavepick/", "method": 1},
            # 预发货单 (freshorder)
            {"id": 621, "menu_id": "outbound_menu_freshorder_001", "name": "查询", "value": "freshorder:Search", "api": "/api/outbound/dndetail/", "method": 0},
            {"id": 622, "menu_id": "outbound_menu_freshorder_001", "name": "导出", "value": "freshorder:Export", "api": "/api/outbound/dndetail/export_data/", "method": 1},
            # 新发货单 (neworder)
            {"id": 631, "menu_id": "outbound_menu_neworder_001", "name": "查询", "value": "neworder:Search", "api": "/api/outbound/dndetail/", "method": 0},
            {"id": 632, "menu_id": "outbound_menu_neworder_001", "name": "导出", "value": "neworder:Export", "api": "/api/outbound/dndetail/export_data/", "method": 1},
            # 欠货订单 (backorder)
            {"id": 641, "menu_id": "outbound_menu_backorder_001", "name": "查询", "value": "backorder:Search", "api": "/api/outbound/dndetail/", "method": 0},
            {"id": 642, "menu_id": "outbound_menu_backorder_001", "name": "导出", "value": "backorder:Export", "api": "/api/outbound/dndetail/export_data/", "method": 1},
            {"id": 643, "menu_id": "outbound_menu_backorder_001", "name": "删除", "value": "backorder:Delete", "api": "/api/outbound/dndetail/{id}/", "method": 3},
            # 待拣货 (pickstock)
            {"id": 651, "menu_id": "outbound_menu_pickstock_001", "name": "查询", "value": "pickstock:Search", "api": "/api/outbound/dndetail/", "method": 0},
            {"id": 652, "menu_id": "outbound_menu_pickstock_001", "name": "导出", "value": "pickstock:Export", "api": "/api/outbound/dndetail/export_data/", "method": 1},
            # 已拣货 (pickedstock)
            {"id": 661, "menu_id": "outbound_menu_pickedstock_001", "name": "查询", "value": "pickedstock:Search", "api": "/api/outbound/dndetail/", "method": 0},
            {"id": 662, "menu_id": "outbound_menu_pickedstock_001", "name": "导出", "value": "pickedstock:Export", "api": "/api/outbound/dndetail/export_data/", "method": 1},
            # 拣货单明细 (pickinglist)
            {"id": 671, "menu_id": "outbound_menu_pickinglist_001", "name": "查询", "value": "pickinglist:Search", "api": "/api/outbound/pickinglist/", "method": 0},
            {"id": 672, "menu_id": "outbound_menu_pickinglist_001", "name": "导出", "value": "pickinglist:Export", "api": "/api/outbound/pickinglist/export_data/", "method": 1},
            # 已发货 (shippedstock)
            {"id": 681, "menu_id": "outbound_menu_shippedstock_001", "name": "查询", "value": "shippedstock:Search", "api": "/api/outbound/dndetail/", "method": 0},
            {"id": 682, "menu_id": "outbound_menu_shippedstock_001", "name": "导出", "value": "shippedstock:Export", "api": "/api/outbound/dndetail/export_data/", "method": 1},
            # 签收回单 (pod)
            {"id": 691, "menu_id": "outbound_menu_pod_001", "name": "查询", "value": "pod:Search", "api": "/api/outbound/dndetail/", "method": 0},
            {"id": 692, "menu_id": "outbound_menu_pod_001", "name": "导出", "value": "pod:Export", "api": "/api/outbound/dndetail/export_data/", "method": 1},
            # 波次拣货 (wavepick)
            {"id": 701, "menu_id": "outbound_menu_wavepick_001", "name": "查询", "value": "wavepick:Search", "api": "/api/outbound/wavepick/", "method": 0},
            {"id": 702, "menu_id": "outbound_menu_wavepick_001", "name": "新建波次", "value": "wavepick:Create", "api": "/api/outbound/wavepick/", "method": 1},
            {"id": 703, "menu_id": "outbound_menu_wavepick_001", "name": "智能组波", "value": "wavepick:AutoCreate", "api": "/api/outbound/wavepick/auto_create/", "method": 1},
            {"id": 704, "menu_id": "outbound_menu_wavepick_001", "name": "查看打印", "value": "wavepick:ViewDetail", "api": "/api/outbound/wavepick/{id}/view_detail/", "method": 0},
            {"id": 705, "menu_id": "outbound_menu_wavepick_001", "name": "确认波次拣货", "value": "wavepick:ConfirmPick", "api": "/api/outbound/wavepick/{id}/confirm_pick/", "method": 1},
            {"id": 706, "menu_id": "outbound_menu_wavepick_001", "name": "解散波次", "value": "wavepick:Cancel", "api": "/api/outbound/wavepick/{id}/cancel/", "method": 1},
            {"id": 707, "menu_id": "outbound_menu_wavepick_001", "name": "删除", "value": "wavepick:Delete", "api": "/api/outbound/wavepick/{id}/", "method": 3},
            {"id": 708, "menu_id": "outbound_menu_wavepick_001", "name": "导出", "value": "wavepick:Export", "api": "/api/outbound/wavepick/export_data/", "method": 1},
            # 利润统计(FIFO) (profit)
            {"id": 711, "menu_id": "outbound_menu_profit_001", "name": "查询", "value": "profit:Search", "api": "/api/outbound/profit/summary/", "method": 0},
            {"id": 712, "menu_id": "outbound_menu_profit_001", "name": "导出分摊明细", "value": "profit:Export", "api": "/api/stock/costallocation/export_data/", "method": 1},
        ]
        self.save(MenuButton, self.menu_button_data, "发货管理菜单按钮权限")

    def init_role_permission(self):
        """为管理员角色授权发货管理菜单及按钮权限"""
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
        print("初始化完成【管理员角色发货管理菜单与按钮授权】")

    def run(self):
        self.init_outbound_base_data()
        self.init_menu()
        self.init_menu_button()
        self.init_role_permission()


def main(is_delete=False):
    Initialize(is_delete).run()


if __name__ == "__main__":
    main()
