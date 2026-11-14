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

/** 商品产地 */
export interface GoodsOrigin extends BaseModel {
    goods_origin: string
}

const api = {
    // 商品产地 -- 列表
    list: (params?: PageQuery) => ajaxGet<PageData<GoodsOrigin>>({ url: `/api/goods/goodsorigin/`, params }),
    // 商品产地 -- 新增
    add: (params?: Partial<GoodsOrigin>) => ajaxPost<GoodsOrigin>({ url: `/api/goods/goodsorigin/`, params }),
    // 商品产地 -- 编辑
    edit: (params?: Partial<GoodsOrigin>) => ajaxPut<GoodsOrigin>({ url: `/api/goods/goodsorigin/`, params }),
    // 商品产地 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/goods/goodsorigin/`, params }),
    // 商品产地 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/goods/goodsorigin/export_data/`, queryParams, params }),
    // 商品产地 -- 导入
    import: (params: { formData: FormData }) => uploadFileParams({ url: `/api/goods/goodsorigin/import_data/`, params }),
    // 商品产地 -- 下载导入模板
    downloadTemplate: (params?: ApiParams) => downloadFile({ url: `/api/goods/goodsorigin/download_template/`, params }),
}

export default api
