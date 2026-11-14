import api, { type Supplier } from "./api"
import type { CrudColumn, CrudConfigOverrides, CrudOptions, CrudRequest } from "@/types/crud"

/**
 * 创建供应商CRUD配置
 */
export function createCrudConfig(options: CrudConfigOverrides<Supplier> = {}): { crudOptions: CrudOptions<Supplier> } {
    const tableName = "supplierTable"
    const request: CrudRequest<Supplier> = {
        add: api.add,
        del: api.del,
        edit: api.edit,
        list: api.list,
        export: api.export,
        detail: null,
        import: api.import,
        dltemplate: api.downloadTemplate,
        ...(options.request || {})
    }

    const defaultColumns: CrudColumn[] = [
        {
            label: "供应商名称",
            prop: "supplier_name",
            minWidth: "160"
        },
        {
            label: "所在城市",
            prop: "supplier_city",
            minWidth: "120"
        },
        {
            label: "地址",
            prop: "supplier_address",
            minWidth: "200"
        },
        {
            label: "联系方式",
            prop: "supplier_contact",
            minWidth: "140"
        },
        {
            label: "负责人",
            prop: "supplier_manager",
            minWidth: "120"
        },
        {
            label: "供应商等级",
            prop: "supplier_level",
            width: "110"
        },
        {
            label: "创建人",
            prop: "creator_name",
            width: "110"
        },
        {
            label: "创建时间",
            prop: "create_datetime",
            minWidth: "170"
        },
        {
            label: "更新时间",
            prop: "update_datetime",
            minWidth: "170"
        }
    ]

    return {
        crudOptions: {
            request: request,
            searchBar: {
                showSearchBar: true,
                ...(options.searchBar || {})
            },
            pagination: {
                hidePagination: false,
                ...(options.pagination || {})
            },
            rowHandle: {
                width: 150,
                fixed: "right",
                ...(options.rowHandle || {})
            },
            table: {
                tableName: tableName,
                pageSize: 20,
                rowKey: "id",
                lazy: false,
                isTree: false,
                border: true,
                showSelectable: true,
                hideImport: false,
                hideExport: false,
                ...(options.table || {})
            },
            columns: options.columns || defaultColumns
        }
    }
}
