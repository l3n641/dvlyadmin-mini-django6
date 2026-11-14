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

/** 商品形状 */
export interface GoodsShape extends BaseModel {
    goods_shape: string
}

const api = {
    // 商品形状 -- 列表
    list: (params?: PageQuery) => ajaxGet<PageData<GoodsShape>>({ url: `/api/goods/goodsshape/`, params }),
    // 商品形状 -- 新增
    add: (params?: Partial<GoodsShape>) => ajaxPost<GoodsShape>({ url: `/api/goods/goodsshape/`, params }),
    // 商品形状 -- 编辑
    edit: (params?: Partial<GoodsShape>) => ajaxPut<GoodsShape>({ url: `/api/goods/goodsshape/`, params }),
    // 商品形状 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/goods/goodsshape/`, params }),
    // 商品形状 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/goods/goodsshape/export_data/`, queryParams, params }),
    // 商品形状 -- 导入
    import: (params: { formData: FormData }) => uploadFileParams({ url: `/api/goods/goodsshape/import_data/`, params }),
    // 商品形状 -- 下载导入模板
    downloadTemplate: (params?: ApiParams) => downloadFile({ url: `/api/goods/goodsshape/download_template/`, params }),
}

export default api
