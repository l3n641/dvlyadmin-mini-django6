import api, { type BinSize } from "./api"
import type { CrudColumn, CrudConfigOverrides, CrudOptions, CrudRequest } from "@/types/crud"

/**
 * 创建库位尺寸CRUD配置
 */
export function createCrudConfig(options: CrudConfigOverrides<BinSize> = {}): { crudOptions: CrudOptions<BinSize> } {
    const tableName = "binSizeTable"
    const request: CrudRequest<BinSize> = {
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
            label: "库位尺寸",
            prop: "bin_size",
            minWidth: "150"
        },
        {
            label: "库位长度(单位:毫米)",
            prop: "bin_size_w",
            minWidth: "160"
        },
        {
            label: "库位宽度(单位:毫米)",
            prop: "bin_size_d",
            minWidth: "160"
        },
        {
            label: "库位高度(单位:毫米)",
            prop: "bin_size_h",
            minWidth: "160"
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
