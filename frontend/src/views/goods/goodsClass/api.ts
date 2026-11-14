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

/** 商品类别 */
export interface GoodsClass extends BaseModel {
    goods_class: string
    parent?: Id | null
    parent_name?: string
    sort?: number
    children?: GoodsClass[]
    hasChildren?: boolean
    disabled?: boolean
}

const api = {
    // 商品类别 -- 列表
    list: (params?: PageQuery) => ajaxGet<PageData<GoodsClass>>({ url: `/api/goods/goodsclass/`, params }),
    // 商品类别 -- 新增
    add: (params?: Partial<GoodsClass>) => ajaxPost<GoodsClass>({ url: `/api/goods/goodsclass/`, params }),
    // 商品类别 -- 编辑
    edit: (params?: Partial<GoodsClass>) => ajaxPut<GoodsClass>({ url: `/api/goods/goodsclass/`, params }),
    // 商品类别 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/goods/goodsclass/`, params }),
    // 商品类别 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/goods/goodsclass/export_data/`, queryParams, params }),
    // 商品类别 -- 导入
    import: (params: { formData: FormData }) => uploadFileParams({ url: `/api/goods/goodsclass/import_data/`, params }),
    // 商品类别 -- 下载导入模板
    downloadTemplate: (params?: ApiParams) => downloadFile({ url: `/api/goods/goodsclass/download_template/`, params }),
}

export default api
