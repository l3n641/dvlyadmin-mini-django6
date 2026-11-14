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

/** 库位设置 */
export interface BinSet extends BaseModel {
    warehouse: Id
    warehouse_name?: string
    bin_name: string
    bin_size: string
    bin_property: string
    empty_label: boolean
    bar_code?: string
}

/** 库位下拉选项 */
export interface BinSetOptionsData {
    warehouse_list?: Array<{ id: Id; warehouse_name: string }>
    bin_size_list?: Array<{ id: Id; bin_size: string; bin_size_w: number; bin_size_d: number; bin_size_h: number }>
    bin_property_list?: Array<{ id: Id; bin_property: string }>
}

const api = {
    // 库位设置 -- 列表
    list: (params?: PageQuery) => ajaxGet<PageData<BinSet>>({ url: `/api/warehouse/binset/`, params }),
    // 库位设置 -- 新增
    add: (params?: Partial<BinSet>) => ajaxPost<BinSet>({ url: `/api/warehouse/binset/`, params }),
    // 库位设置 -- 编辑
    edit: (params?: Partial<BinSet>) => ajaxPut<BinSet>({ url: `/api/warehouse/binset/`, params }),
    // 库位设置 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/warehouse/binset/`, params }),
    // 库位设置 -- 获取下拉选项（仓库列表、库位尺寸列表、库位属性列表）
    options: (params?: ApiParams) => ajaxGet<BinSetOptionsData>({ url: `/api/warehouse/options/`, params }),
    // 库位设置 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/warehouse/binset/export_data/`, queryParams, params }),
    // 库位设置 -- 导入
    import: (params: { formData: FormData }) => uploadFileParams({ url: `/api/warehouse/binset/import_data/`, params }),
    // 库位设置 -- 下载导入模板
    downloadTemplate: (params?: ApiParams) => downloadFile({ url: `/api/warehouse/binset/download_template/`, params }),
}

export default api
