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

/** 商品规格 */
export interface GoodsSpecs extends BaseModel {
    goods_specs: string
}

const api = {
    // 商品规格 -- 列表
    list: (params?: PageQuery) => ajaxGet<PageData<GoodsSpecs>>({ url: `/api/goods/goodsspecs/`, params }),
    // 商品规格 -- 新增
    add: (params?: Partial<GoodsSpecs>) => ajaxPost<GoodsSpecs>({ url: `/api/goods/goodsspecs/`, params }),
    // 商品规格 -- 编辑
    edit: (params?: Partial<GoodsSpecs>) => ajaxPut<GoodsSpecs>({ url: `/api/goods/goodsspecs/`, params }),
    // 商品规格 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/goods/goodsspecs/`, params }),
    // 商品规格 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/goods/goodsspecs/export_data/`, queryParams, params }),
    // 商品规格 -- 导入
    import: (params: { formData: FormData }) => uploadFileParams({ url: `/api/goods/goodsspecs/import_data/`, params }),
    // 商品规格 -- 下载导入模板
    downloadTemplate: (params?: ApiParams) => downloadFile({ url: `/api/goods/goodsspecs/download_template/`, params }),
}

export default api
