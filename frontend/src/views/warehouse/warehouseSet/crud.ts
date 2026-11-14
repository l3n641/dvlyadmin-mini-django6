import api, { type Warehouse, type WarehousePublishParams } from "./api"
import type { ApiFn } from "@/types/api"
import type { CrudColumn, CrudConfigOverrides, CrudOptions, CrudRequest } from "@/types/crud"

export interface WarehouseCrudRequest extends CrudRequest<Warehouse> {
    publish: ApiFn<WarehousePublishParams, Warehouse>
}

/**
 * 创建仓库设置CRUD配置
 */
export function createCrudConfig(options: CrudConfigOverrides<Warehouse, WarehouseCrudRequest> = {}): { crudOptions: CrudOptions<Warehouse, WarehouseCrudRequest> } {
    const tableName = "warehouseSetTable"
    const request: WarehouseCrudRequest = {
        add: api.add,
        del: api.del,
        edit: api.edit,
        list: api.list,
        publish: api.publish,
        export: api.export,
        detail: null,
        import: api.import,
        dltemplate: api.downloadTemplate,
        ...(options.request || {})
    }

    const defaultColumns: CrudColumn[] = [
        {
            label: "仓库名称",
            prop: "warehouse_name",
            minWidth: "150"
        },
        {
            label: "所在城市",
            prop: "warehouse_city",
            minWidth: "120"
        },
        {
            label: "地址",
            prop: "warehouse_address",
            minWidth: "200"
        },
        {
            label: "联系方式",
            prop: "warehouse_contact",
            minWidth: "130"
        },
        {
            label: "负责人",
            prop: "warehouse_manager",
            minWidth: "110"
        },
        {
            label: "可用面积",
            prop: "square_measure",
            minWidth: "110"
        },
        {
            label: "发布状态",
            prop: "is_published",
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
