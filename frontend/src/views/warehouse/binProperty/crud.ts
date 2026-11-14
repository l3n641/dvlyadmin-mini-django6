import api, { type BinProperty } from "./api"
import type { CrudColumn, CrudConfigOverrides, CrudOptions, CrudRequest } from "@/types/crud"

/**
 * 创建库位属性CRUD配置
 */
export function createCrudConfig(options: CrudConfigOverrides<BinProperty> = {}): { crudOptions: CrudOptions<BinProperty> } {
    const tableName = "binPropertyTable"
    const request: CrudRequest<BinProperty> = {
        add: api.add,
        del: api.del,
        edit: api.edit,
        list: api.list,
        export: api.export,
        detail: null,
        import: null,
        ...(options.request || {})
    }

    const defaultColumns: CrudColumn[] = [
        {
            label: "库位属性",
            prop: "bin_property",
            minWidth: "150"
        },
        {
            label: "属性编码",
            prop: "bin_property_code",
            minWidth: "140"
        },
        {
            label: "属性类型",
            prop: "is_default",
            width: "120"
        },
        {
            label: "备注",
            prop: "remark",
            minWidth: "200"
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
                hideImport: true,
                hideExport: false,
                ...(options.table || {})
            },
            columns: options.columns || defaultColumns
        }
    }
}
