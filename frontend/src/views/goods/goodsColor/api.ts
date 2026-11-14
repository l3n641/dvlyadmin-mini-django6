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

/** 商品颜色 */
export interface GoodsColor extends BaseModel {
    goods_color: string
}

const api = {
    // 商品颜色 -- 列表
    list: (params?: PageQuery) => ajaxGet<PageData<GoodsColor>>({ url: `/api/goods/goodscolor/`, params }),
    // 商品颜色 -- 新增
    add: (params?: Partial<GoodsColor>) => ajaxPost<GoodsColor>({ url: `/api/goods/goodscolor/`, params }),
    // 商品颜色 -- 编辑
    edit: (params?: Partial<GoodsColor>) => ajaxPut<GoodsColor>({ url: `/api/goods/goodscolor/`, params }),
    // 商品颜色 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/goods/goodscolor/`, params }),
    // 商品颜色 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/goods/goodscolor/export_data/`, queryParams, params }),
    // 商品颜色 -- 导入
    import: (params: { formData: FormData }) => uploadFileParams({ url: `/api/goods/goodscolor/import_data/`, params }),
    // 商品颜色 -- 下载导入模板
    downloadTemplate: (params?: ApiParams) => downloadFile({ url: `/api/goods/goodscolor/download_template/`, params }),
}

export default api
