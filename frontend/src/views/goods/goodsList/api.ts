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

/** 商品 */
export interface Goods extends BaseModel {
    goods_code: string
    spu: string
    goods_desc: string
    goods_supplier: string
    goods_suppliers?: string[]
    goods_weight: number
    goods_w: number
    goods_d: number
    goods_h: number
    unit_volume?: number
    goods_unit: string
    goods_class: string
    goods_brand: string
    goods_color: string
    goods_shape: string
    goods_specs: string
    spec_attrs?: Record<string, string>
    goods_origin: string
    safety_stock: number
    goods_cost: number
    goods_price: number
    goods_barcode?: string
    goods_image?: string
    goods_images?: string[]
    bar_code?: string
}

/** 商品类别树节点（选项） */
export interface GoodsClassOption {
    id: Id
    goods_class: string
    parent?: Id | null
    children?: GoodsClassOption[]
}

/** 商品图册图片项 */
export interface GalleryImageItem {
    url: string
    name: string
    update_time?: string
}

/** 商品下拉选项 */
export interface GoodsOptionsData {
    goods_unit_list?: Array<{ id: Id; goods_unit: string }>
    goods_class_list?: GoodsClassOption[]
    goods_color_list?: Array<{ id: Id; goods_color: string }>
    goods_brand_list?: Array<{ id: Id; goods_brand: string }>
    goods_shape_list?: Array<{ id: Id; goods_shape: string }>
    goods_specs_list?: Array<{ id: Id; goods_specs: string }>
    goods_origin_list?: Array<{ id: Id; goods_origin: string }>
    supplier_list?: Array<{ id: Id; supplier_name: string }>
}

const api = {
    // 商品列表 -- 列表
    list: (params?: PageQuery) => ajaxGet<PageData<Goods>>({ url: `/api/goods/goods/`, params }),
    // 商品列表 -- 新增
    add: (params?: Partial<Goods>) => ajaxPost<Goods>({ url: `/api/goods/goods/`, params }),
    // 商品列表 -- 编辑
    edit: (params?: Partial<Goods>) => ajaxPut<Goods>({ url: `/api/goods/goods/`, params }),
    // 商品列表 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/goods/goods/`, params }),
    // 商品列表 -- 获取下拉选项（单位、类别、颜色、品牌、形状、规格、产地、供应商）
    options: (params?: ApiParams) => ajaxGet<GoodsOptionsData>({ url: `/api/goods/options/`, params }),
    // 商品列表 -- 获取已上传图册
    imageGallery: (params?: { keyword?: string }) => ajaxGet<{ list: GalleryImageItem[] }>({ url: `/api/goods/image_gallery/`, params }),
    // 商品列表 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/goods/goods/export_data/`, queryParams, params }),
    // 商品列表 -- 导入
    import: (params: { formData: FormData }) => uploadFileParams({ url: `/api/goods/goods/import_data/`, params }),
    // 商品列表 -- 下载导入模板
    downloadTemplate: (params?: ApiParams) => downloadFile({ url: `/api/goods/goods/download_template/`, params }),
}

export default api
