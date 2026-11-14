import {
    ajaxGet,
    ajaxPost,
    ajaxDelete,
    ajaxPut,
    ajaxDownloadExcel,
    uploadFileParams,
    downloadFile
} from '@/api/request'
import type { ApiParams, BaseModel, IdParams, PageData, PageQuery } from '@/types/api'

/** 供应商 */
export interface Supplier extends BaseModel {
    supplier_name: string
    supplier_city: string
    supplier_address: string
    supplier_contact: string
    supplier_manager: string
    supplier_level: number
}

const api = {
    // 供应商 -- 列表
    list: (params?: PageQuery) => ajaxGet<PageData<Supplier>>({ url: `/api/goods/supplier/`, params }),
    // 供应商 -- 新增
    add: (params?: Partial<Supplier>) => ajaxPost<Supplier>({ url: `/api/goods/supplier/`, params }),
    // 供应商 -- 编辑
    edit: (params?: Partial<Supplier>) => ajaxPut<Supplier>({ url: `/api/goods/supplier/`, params }),
    // 供应商 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/goods/supplier/`, params }),
    // 供应商 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/goods/supplier/export_data/`, queryParams, params }),
    // 供应商 -- 导入
    import: (params: { formData: FormData }) => uploadFileParams({ url: `/api/goods/supplier/import_data/`, params }),
    // 供应商 -- 下载导入模板
    downloadTemplate: (params?: ApiParams) => downloadFile({ url: `/api/goods/supplier/download_template/`, params }),
}

export default api
