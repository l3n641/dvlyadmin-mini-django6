import {
    ajaxGet,
    ajaxPost,
    ajaxDelete,
    ajaxPut,
    ajaxDownloadExcel
} from '@/api/request'
import type { ApiParams, BaseModel, IdParams, PageData, PageQuery } from '@/types/api'

/** 库位属性 */
export interface BinProperty extends BaseModel {
    bin_property: string
    bin_property_code?: string
    is_default?: boolean
    remark?: string
}

const api = {
    // 库位属性 -- 列表
    list: (params?: PageQuery) => ajaxGet<PageData<BinProperty>>({ url: `/api/warehouse/binproperty/`, params }),
    // 库位属性 -- 新增
    add: (params?: Partial<BinProperty>) => ajaxPost<BinProperty>({ url: `/api/warehouse/binproperty/`, params }),
    // 库位属性 -- 编辑
    edit: (params?: Partial<BinProperty>) => ajaxPut<BinProperty>({ url: `/api/warehouse/binproperty/`, params }),
    // 库位属性 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/warehouse/binproperty/`, params }),
    // 库位属性 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/warehouse/binproperty/export_data/`, queryParams, params }),
}

export default api
