/** 支持采集的平台标识（同时作为 spider_name 发给后端） */
export type PlatformKey = '1688' | 'yiwugo_cn'

/** SKU 属性键值项 */
export interface SkuAttributeItem {
  key: string
  value: string
}

/** 采集出的单条 SKU 结构 */
export interface CollectedSkuItem {
  attributes: SkuAttributeItem[]
  picture: string
  price: number | string
  goods_w: number | string
  goods_d: number | string
  goods_h: number | string
  goods_weight: number | string
}

/** 采集出的供应商结构 */
export interface CollectedSupplier {
  name?: string
  site?: string
  telephone?: string
  shopTags?: string[]
  mainProduct?: string
  address?: string
}

/** 采集出的商品主体结构 */
export interface CollectedProduct {
  title: string
  description?: string
  picture?: string
  spuGallery: string[]
  skuList: CollectedSkuItem[]
  price?: number | string
  spuId?: string | number
}

/** 采集脚本从页面上抓取到的原始商品数据 */
export interface ProductData extends Record<string, unknown> {
  url?: string
  supplier: CollectedSupplier
  product: CollectedProduct
}

/** 页面采集脚本的返回结果 */
export type CollectResult =
  | { ok: true; cmd: PlatformKey; data: ProductData }
  | { ok: false; error: string }

/** 发送到后端的完整采集数据 */
export interface ProductPayload extends ProductData {
  user: string
  password: string
  spider_url: string
  spider_name: PlatformKey
  supplier_platform: number
  category_id?: number | string
}

/** 商品分类树节点 */
export interface CategoryNode {
  id: number | string
  name: string
  children?: CategoryNode[]
}
