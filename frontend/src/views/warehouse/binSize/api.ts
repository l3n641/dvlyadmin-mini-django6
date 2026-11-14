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

/** 库位尺寸 */
export interface BinSize extends BaseModel {
    bin_size: string
    bin_size_w: number
    bin_size_d: number
    bin_size_h: number
}

const api = {
    // 库位尺寸 -- 列表
    list: (params?: PageQuery) => ajaxGet<PageData<BinSize>>({ url: `/api/warehouse/binsize/`, params }),
    // 库位尺寸 -- 新增
    add: (params?: Partial<BinSize>) => ajaxPost<BinSize>({ url: `/api/warehouse/binsize/`, params }),
    // 库位尺寸 -- 编辑
    edit: (params?: Partial<BinSize>) => ajaxPut<BinSize>({ url: `/api/warehouse/binsize/`, params }),
    // 库位尺寸 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/warehouse/binsize/`, params }),
    // 库位尺寸 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/warehouse/binsize/export_data/`, queryParams, params }),
    // 库位尺寸 -- 导入
    import: (params: { formData: FormData }) => uploadFileParams({ url: `/api/warehouse/binsize/import_data/`, params }),
    // 库位尺寸 -- 下载导入模板
    downloadTemplate: (params?: ApiParams) => downloadFile({ url: `/api/warehouse/binsize/download_template/`, params }),
}

export default api
