import api, { type GoodsClass } from "./api"
import type { CrudColumn, CrudConfigOverrides, CrudOptions, CrudRequest } from "@/types/crud"

/**
 * 创建商品类别CRUD配置（支持无限级父子分类树形展示）
 */
export function createCrudConfig(options: CrudConfigOverrides<GoodsClass> = {}): { crudOptions: CrudOptions<GoodsClass> } {
    const tableName = "goodsClassTable"
    const request: CrudRequest<GoodsClass> = {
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
            label: "商品类别",
            prop: "goods_class",
            minWidth: "220"
        },
        {
            label: "上级类别",
            prop: "parent_name",
            minWidth: "150"
        },
        {
            label: "排序",
            prop: "sort",
            width: "90"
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
                hidePagination: true,
                ...(options.pagination || {})
            },
            rowHandle: {
                width: 210,
                fixed: "right",
                ...(options.rowHandle || {})
            },
            table: {
                tableName: tableName,
                pageSize: 999,
                rowKey: "id",
                lazy: false,
                isTree: true,
                treeProps: { children: "children", hasChildren: "hasChildren" },
                defaultExpandAll: true,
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
