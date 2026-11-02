import api from "./api"
import type { ApiFn, IdParams } from "@/types/api"
import type { CrudColumn, CrudConfigOverrides, CrudOptions, CrudRequest } from "@/types/crud"
import type { ResetPassParams, SysUser } from "@/types/system"

export interface UserCrudRequest extends CrudRequest<SysUser> {
    setStatus: ApiFn<IdParams>
    resetPass: ApiFn<ResetPassParams>
}

/**
 * 创建CRUD配置,支持覆盖配置
 * @param options - 自定义配置选项
 * @returns CRUD配置对象
 */
export function createCrudConfig(options: CrudConfigOverrides<SysUser, UserCrudRequest> = {}): { crudOptions: CrudOptions<SysUser, UserCrudRequest> } {
    const tableName = "buserManageTable"
    // crud请求方法配置
    const request: UserCrudRequest = {
        add: api.add,
        del: api.del,
        edit: api.edit,
        list: api.list,
        export: api.export,
        detail: null,
        import: api.import,
        dltemplate: api.downloadTemplate,
        setStatus: api.setStatus,
        resetPass: api.resetPass,
        ...(options.request || {}) // 允许覆盖请求方法
    }
    // table列配置
    const defaultColumns: CrudColumn[] = [
        {
            label: "账号",
            prop: "username",
            minWidth: "130"
        },
        {
            label: "姓名",
            prop: "name",
            minWidth: "90",
        },
        {
            label: "头像",
            prop: "avatar",
            minWidth: "90"
        },
        {
            label: "邮箱",
            prop: "email",
            minWidth: "170"
        },
        {
            label: "联系电话",
            prop: "mobile",
            minWidth: "150"
        },
        {
            label: "部门",
            prop: "dept",
            exportField: "deptName",
            minWidth: "120"
        },
        {
            label: "角色",
            prop: "role",
            exportField: "roleNames",
            minWidth: "130"
        },
        {
            label: "状态",
            prop: "is_active",
            width: "100"
        },
        {
            label: "创建时间",
            prop: "create_datetime",
            minWidth: "180"
        }
    ]

    return {
        crudOptions: {
            // 接口配置
            request: request,
            // 搜索栏目配置
            searchBar: {
                showSearchBar: true, // 显示搜索栏目
                ...(options.searchBar || {})
            },
            // 分页
            pagination: {
                hidePagination: false,
                ...(options.pagination || {})
            },
            // crud按钮配置
            rowHandle: {
                width: 210, // 操作列宽度,0表示不显示表格操作列
                fixed: "right", // 固定操作列在右侧
                ...(options.rowHandle || {})
            },
            // table属性
            table: {
                tableName: tableName,
                pageSize: 10,
				rowKey: 'id',
				lazy: false,
                isTree: false,
				treeProps: { children: 'children', hasChildren: 'hasChildren' },
                border: true,
                defaultExpandAll: true,
                showSelectable: true, // 表格显示复选项框
                hideImport: false,
                hideExport: false,
                ...(options.table || {})
			},
            // table列字段
            columns: options.columns || defaultColumns
        }
    }
}
