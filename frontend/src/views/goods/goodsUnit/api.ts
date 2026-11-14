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

/** 商品单位 */
export interface GoodsUnit extends BaseModel {
    goods_unit: string
}

const api = {
    // 商品单位 -- 列表
    list: (params?: PageQuery) => ajaxGet<PageData<GoodsUnit>>({ url: `/api/goods/goodsunit/`, params }),
    // 商品单位 -- 新增
    add: (params?: Partial<GoodsUnit>) => ajaxPost<GoodsUnit>({ url: `/api/goods/goodsunit/`, params }),
    // 商品单位 -- 编辑
    edit: (params?: Partial<GoodsUnit>) => ajaxPut<GoodsUnit>({ url: `/api/goods/goodsunit/`, params }),
    // 商品单位 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/goods/goodsunit/`, params }),
    // 商品单位 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/goods/goodsunit/export_data/`, queryParams, params }),
    // 商品单位 -- 导入
    import: (params: { formData: FormData }) => uploadFileParams({ url: `/api/goods/goodsunit/import_data/`, params }),
    // 商品单位 -- 下载导入模板
    downloadTemplate: (params?: ApiParams) => downloadFile({ url: `/api/goods/goodsunit/download_template/`, params }),
}

export default api
