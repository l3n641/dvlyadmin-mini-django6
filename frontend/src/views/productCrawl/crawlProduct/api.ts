import {
    ajaxGet,
    ajaxPost,
    ajaxDelete,
    ajaxPut,
    ajaxDownloadExcel,
} from '@/api/request'
import type { ApiParams, BaseModel, Id, IdParams, PageData, PageQuery } from '@/types/api'
import type { GalleryImageItem, GoodsClassOption, GoodsOptionsData } from '@/views/goods/goodsList/api'

export type { GalleryImageItem, GoodsClassOption, GoodsOptionsData }

/** 采集商品变体 SKU 明细 */
export interface CrawlProductSku {
    id?: Id
    sku_code: string
    spec_attrs: Record<string, string>
    goods_barcode?: string
    sku_image?: string
    sku_images?: string[]
    goods_cost: number
    goods_price: number
    stock_qty: number
    safety_stock: number
    goods_weight: number
    goods_w: number
    goods_d: number
    goods_h: number
    unit_volume?: number
    linked_goods_id?: string
    sort?: number
}

/** 阶梯批发价 */
export interface PriceRangeItem {
    min_qty: number
    price: number
}

/** 产品自定义扩展参数 */
export interface CustomAttributeItem {
    name: string
    value: string
}

/** SPU 变体属性维度定义 */
export interface SpecDefinitionItem {
    name: string
    values: string[]
}

/** 采集商品主记录 (SPU) */
export interface CrawlProduct extends BaseModel {
    spider_name: string
    platform_label?: string
    supplier_platform?: number
    spider_url: string
    source_product_id?: string
    collection_type?: string
    spu: string
    title: string
    supplier_name: string
    supplier_site?: string
    shop_address?: string
    shop_contact?: string
    goods_class: string
    goods_brand: string
    goods_unit: string
    goods_origin: string
    goods_shape: string
    goods_suppliers?: string[]
    min_order_qty: number
    price_ranges?: PriceRangeItem[]
    cost: number
    cost_premium?: number
    default_price: number
    custom_attributes?: CustomAttributeItem[]
    size_chart_content?: Array<{ option_key: string; values: string }>
    main_image?: string
    extra_images?: string[]
    spec_definitions?: SpecDefinitionItem[]
    short_desc?: string
    description?: string
    detail_images?: string[]
    weight: number
    default_w: number
    default_d: number
    default_h: number
    crawl_status: number
    save_image?: boolean
    claimed_count?: number
    sku_count?: number
    sku_list?: CrawlProductSku[]
    skus?: CrawlProductSku[]
    creator_name?: string
}

export interface ClaimResultData {
    total_products: number
    created_goods_count: number
    updated_goods_count: number
}

export interface GenerateSkusResult {
    prefix: string
    sku_codes: string[]
}

const api = {
    // 采集商品列表
    list: (params?: PageQuery) => ajaxGet<PageData<CrawlProduct>>({ url: `/api/product_crawl/product/`, params }),
    // 采集商品详情
    detail: (params?: { id?: Id }) => ajaxGet<CrawlProduct>({ url: `/api/product_crawl/product/${params?.id}/` }),
    // 新增采集商品
    add: (params?: Partial<CrawlProduct>) => ajaxPost<CrawlProduct>({ url: `/api/product_crawl/product/`, params }),
    // 编辑采集商品
    edit: (params?: Partial<CrawlProduct>) => ajaxPut<CrawlProduct>({ url: `/api/product_crawl/product/`, params }),
    // 删除采集商品
    del: (params?: IdParams) => ajaxDelete({ url: `/api/product_crawl/product/`, params }),
    // 一键认领入库至商品管理 (Goods)
    claim: (params?: { ids: Id[] }) => ajaxPost<ClaimResultData>({ url: `/api/product_crawl/product/claim/`, params }),
    // 一键生成不重复 SKU 编码（前缀-5位随机数）
    generateSkus: (params: { prefix: string; count: number; exclude_codes?: string[] }) =>
        ajaxPost<GenerateSkusResult>({ url: `/api/product_crawl/product/generate_skus/`, params }),
    // 复用商品管理字典下拉选项（单位、类别、颜色、品牌、形状、规格、产地、供应商）
    options: (params?: ApiParams) => ajaxGet<GoodsOptionsData>({ url: `/api/goods/options/`, params }),
    // 复用系统商品图册
    imageGallery: (params?: { keyword?: string }) => ajaxGet<{ list: GalleryImageItem[] }>({ url: `/api/goods/image_gallery/`, params }),
    // 导出采集商品
    export: (queryParams?: ApiParams, params?: ApiParams) =>
        ajaxDownloadExcel({ url: `/api/product_crawl/product/export_data/`, queryParams, params }),
}

export default api
