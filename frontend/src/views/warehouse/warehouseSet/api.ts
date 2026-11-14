import {
    ajaxGet,
    ajaxPost,
    ajaxDelete,
    ajaxPut,
    ajaxDownloadExcel,
    uploadFileParams,
    downloadFile
} from '@/api/request'
import type { ApiParams, BaseModel, Id, IdParams, PageData, PageQuery } from '@/types/api'

/** 仓库设置 */
export interface Warehouse extends BaseModel {
    warehouse_name: string
    warehouse_city: string
    warehouse_address: string
    warehouse_contact: string
    warehouse_manager: string
    square_measure?: string
    is_published?: boolean
}

export interface WarehousePublishParams {
    id: Id
    is_published: boolean
    square_measure?: string
}

const api = {
    // 仓库设置 -- 列表
    list: (params?: PageQuery) => ajaxGet<PageData<Warehouse>>({ url: `/api/warehouse/warehouse/`, params }),
    // 仓库设置 -- 新增
    add: (params?: Partial<Warehouse>) => ajaxPost<Warehouse>({ url: `/api/warehouse/warehouse/`, params }),
    // 仓库设置 -- 编辑
    edit: (params?: Partial<Warehouse>) => ajaxPut<Warehouse>({ url: `/api/warehouse/warehouse/`, params }),
    // 仓库设置 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/warehouse/warehouse/`, params }),
    // 仓库设置 -- 发布/撤回仓库
    publish: (params?: WarehousePublishParams) => ajaxPost<Warehouse>({ url: `/api/warehouse/warehouse/publish/`, params }),
    // 仓库设置 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/warehouse/warehouse/export_data/`, queryParams, params }),
    // 仓库设置 -- 导入
    import: (params: { formData: FormData }) => uploadFileParams({ url: `/api/warehouse/warehouse/import_data/`, params }),
    // 仓库设置 -- 下载导入模板
    downloadTemplate: (params?: ApiParams) => downloadFile({ url: `/api/warehouse/warehouse/download_template/`, params }),
}

export default api
