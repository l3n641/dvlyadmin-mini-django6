import api, { type GoodsOrigin } from "./api"
import type { CrudColumn, CrudConfigOverrides, CrudOptions, CrudRequest } from "@/types/crud"

/**
 * 创建商品产地CRUD配置
 */
export function createCrudConfig(options: CrudConfigOverrides<GoodsOrigin> = {}): { crudOptions: CrudOptions<GoodsOrigin> } {
    const tableName = "goodsOriginTable"
    const request: CrudRequest<GoodsOrigin> = {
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
            label: "商品产地",
            prop: "goods_origin",
            minWidth: "200"
        },
        {
            label: "创建人",
            prop: "creator_name",
            width: "120"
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
