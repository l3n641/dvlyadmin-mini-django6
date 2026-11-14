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

/** 商品品牌 */
export interface GoodsBrand extends BaseModel {
    goods_brand: string
}

const api = {
    // 商品品牌 -- 列表
    list: (params?: PageQuery) => ajaxGet<PageData<GoodsBrand>>({ url: `/api/goods/goodsbrand/`, params }),
    // 商品品牌 -- 新增
    add: (params?: Partial<GoodsBrand>) => ajaxPost<GoodsBrand>({ url: `/api/goods/goodsbrand/`, params }),
    // 商品品牌 -- 编辑
    edit: (params?: Partial<GoodsBrand>) => ajaxPut<GoodsBrand>({ url: `/api/goods/goodsbrand/`, params }),
    // 商品品牌 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/goods/goodsbrand/`, params }),
    // 商品品牌 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/goods/goodsbrand/export_data/`, queryParams, params }),
    // 商品品牌 -- 导入
    import: (params: { formData: FormData }) => uploadFileParams({ url: `/api/goods/goodsbrand/import_data/`, params }),
    // 商品品牌 -- 下载导入模板
    downloadTemplate: (params?: ApiParams) => downloadFile({ url: `/api/goods/goodsbrand/download_template/`, params }),
}

export default api
