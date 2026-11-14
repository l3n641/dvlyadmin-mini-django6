import api, { type BinSet, type BinSetOptionsData } from "./api"
import type { ApiFn, ApiParams } from "@/types/api"
import type { CrudColumn, CrudConfigOverrides, CrudOptions, CrudRequest } from "@/types/crud"

export interface BinSetCrudRequest extends CrudRequest<BinSet> {
    options: ApiFn<ApiParams, BinSetOptionsData>
}

/**
 * 创建库位设置CRUD配置
 */
export function createCrudConfig(options: CrudConfigOverrides<BinSet, BinSetCrudRequest> = {}): { crudOptions: CrudOptions<BinSet, BinSetCrudRequest> } {
    const tableName = "binSetTable"
    const request: BinSetCrudRequest = {
        add: api.add,
        del: api.del,
        edit: api.edit,
        list: api.list,
        options: api.options,
        export: api.export,
        detail: null,
        import: api.import,
        dltemplate: api.downloadTemplate,
        ...(options.request || {})
    }

    const defaultColumns: CrudColumn[] = [
        {
            label: "所属仓库",
            prop: "warehouse_name",
            minWidth: "150"
        },
        {
            label: "库位名称",
            prop: "bin_name",
            minWidth: "150"
        },
        {
            label: "库位尺寸",
            prop: "bin_size",
            minWidth: "140"
        },
        {
            label: "库位属性",
            prop: "bin_property",
            minWidth: "130"
        },
        {
            label: "空库位标识",
            prop: "empty_label",
            width: "120"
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
                width: 210,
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
