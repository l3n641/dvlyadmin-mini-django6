import {
    ajaxDelete,
    ajaxGet,
    ajaxPost,
    ajaxPut,
} from '@/api/request'
import type { ApiParams, BaseModel, Id, PageData, PageQuery } from '@/types/api'

export type PlatformType = 'MERCADO' | 'SHOPEE' | 'AMAZON'
export type ShopType = 1 | 2 | 3
export type ShopAuthStatus = 'PENDING' | 'AUTHORIZED' | 'EXPIRED'
export type TargetType = 'SINGLE' | 'BUNDLE'
export type ListingStatus = 'DRAFT' | 'PUBLISHED' | 'FAILED'
export type DynamicFieldType = 'text' | 'select' | 'multi_select' | 'number_unit' | 'boolean'

export interface NormalizedFieldOption {
    id: string
    name: string
}

export interface NormalizedField {
    id: string
    name: string
    type: DynamicFieldType
    options: NormalizedFieldOption[]
    units: NormalizedFieldOption[]
    is_required: boolean
}

export interface NormalizedSchema {
    platform: PlatformType
    category_id: string
    required_fields: NormalizedField[]
    variation_fields: NormalizedField[]
    optional_fields: NormalizedField[]
}

export interface BomComponentItem {
    child_sku: string
    quantity: number
    unit_weight_g: number
    available_stock: number
    max_sets: number
}

export interface ProfileBomItem {
    goods_id?: string
    goods_code: string
    child_sku?: string
    spu?: string
    goods_desc?: string
    goods_image?: string
    goods_images?: string[]
    goods_cost?: number
    goods_weight?: number
    available_stock?: number
    quantity: number
}

export interface GoodsSearchItem {
    id: string
    goods_code: string
    spu: string
    goods_desc: string
    goods_brand: string
    goods_barcode: string
    goods_weight: number
    goods_w: number
    goods_d: number
    goods_h: number
    goods_cost: number
    goods_price: number
    goods_image: string
    goods_images: string[]
    available_stock: number
}

export interface MasterProductProfile extends BaseModel {
    target_type: TargetType
    target_sku: string
    standard_title: string
    brand_name: string
    gtin_ean: string
    retail_price?: number | string
    purchase_cost?: number | string
    weight_g: number
    length_cm: number | string
    width_cm: number | string
    height_cm: number | string
    images: string[]
    description_plain: string
    common_attributes: Record<string, unknown>
    bom_items?: ProfileBomItem[]
    updated_at?: string
    max_sellable_qty: number
    bom_calculated_weight_g: number
    bom_calculated_cost?: number
    bom_components?: BomComponentItem[]
}

export interface ChannelShopConfig extends BaseModel {
    shop_type: ShopType
    shop_type_display?: string
    platform: PlatformType
    site: string
    site_name?: string
    shop_id: string
    shop_name: string
    sync_platform_warehouse_order: boolean
    auth_status: ShopAuthStatus
    auth_status_display?: string
    auth_expires_at?: string | null
    meli_user_id?: string
    meli_nickname?: string
    has_oauth_token?: boolean
    has_refresh_token?: boolean
    credentials?: Record<string, unknown>
    is_active: boolean
}

export interface MeliOAuthConfig {
    app_id: string
    has_client_secret: boolean
    client_secret_masked: string
    redirect_uri: string
    custom_redirect_uri: string
    default_redirect_uri: string
    use_pkce: boolean
    is_configured: boolean
    source: 'system_config' | 'env' | 'unconfigured'
}

export interface MeliAuthorizeUrlResponse {
    authorize_url: string
    state: string
    site: string
    redirect_uri: string
    use_pkce: boolean
    expires_in: number
    shop: ChannelShopConfig
}

export interface MeliExchangeResponse {
    shop: ChannelShopConfig
    meli_user_id: string
    nickname: string
}

export interface ShopSiteOption {
    code: string
    name: string
}

export interface ShopTypeMetaItem {
    value: ShopType
    platform: PlatformType
    label: string
    count: number
    sites: ShopSiteOption[]
}

export interface ShopMetaResponse {
    total: number
    shop_types: ShopTypeMetaItem[]
    auth_statuses: Array<{ value: ShopAuthStatus; label: string }>
}

export interface ChannelAttributeMapping extends BaseModel {
    platform: PlatformType
    category_id: string
    local_field_key: string
    platform_attr_id: string
    value_mapping: Record<string, unknown>
    default_value: unknown
}

export interface ChannelListingAttribute {
    id: string
    name?: string
    value_id?: string
    value_name?: string
    value_unit?: string
    value_struct?: {
        number: number
        unit: string
    }
    values?: Array<{ id?: string; name?: string }>
}

export interface ChannelListingVariant {
    id?: string
    master_profile?: string | null
    master_profile_title?: string
    target_type: TargetType
    target_sku: string
    seller_sku: string
    variant_attributes: ChannelListingAttribute[]
    price: number | string
    available_quantity: number
    reference_stock?: number
    picture_url: string
    platform_variation_id?: string
    create_datetime?: string
    update_datetime?: string
}

export interface ChannelListing extends BaseModel {
    shop: string
    shop_name?: string
    shop_code?: string
    platform: PlatformType
    category_id: string
    title: string
    description: string
    pictures: string[]
    has_variations: boolean
    spu_attributes: ChannelListingAttribute[]
    extra_config: Record<string, unknown>
    platform_item_id?: string
    status: ListingStatus
    error_message?: string
    updated_at?: string
    variant_count?: number
    variants: ChannelListingVariant[]
}

export interface CategoryPredictionItem {
    category_id: string
    category_name: string
    domain_id?: string
    domain_name?: string
    attributes?: unknown[]
}

export interface CategoryPredictResponse {
    platform: PlatformType
    query: string
    categories: CategoryPredictionItem[]
}

export interface CategorySchemaResponse {
    platform: PlatformType
    category_id: string
    category_name: string
    from_cache: boolean
    synced_at: string | null
    normalized_schema: NormalizedSchema
    prefilled_values: Record<string, unknown>
}

export interface PublishResultData {
    listing_id: string
    platform: PlatformType
    platform_item_id: string
    status: ListingStatus
    variant_ids: Record<string, string>
    sku_mappings_synced: number
    listing?: ChannelListing
}

export interface SplitToSinglesResponse {
    source_listing_id: string
    source_deleted: boolean
    created_count: number
    listings: ChannelListing[]
}

export const PLATFORM_OPTIONS: Array<{ value: PlatformType; label: string; titleLimit: number }> = [
    { value: 'MERCADO', label: 'Mercado Libre (巴西 MLB)', titleLimit: 60 },
    { value: 'SHOPEE', label: 'Shopee (巴西 BR)', titleLimit: 120 },
    { value: 'AMAZON', label: 'Amazon (巴西 BR · 二期预留)', titleLimit: 200 },
]

export interface ShopTypeOption {
    value: ShopType
    platform: PlatformType
    label: string
    shortLabel: string
    badgeText: string
    accentBg: string
    accentText: string
    notice: string
    authHint: string
    helpContent: string
    tutorialSteps: string[]
}

export const SHOP_TYPE_OPTIONS: ShopTypeOption[] = [
    {
        value: 1,
        platform: 'MERCADO',
        label: 'Mercado Libre',
        shortLabel: 'Mercado',
        badgeText: 'ML',
        accentBg: '#ffe600',
        accentText: '#2d3277',
        notice: '暂不支持跨境店铺及店铺子账号授权，请使用店铺主账号。如何确认主账号？',
        authHint: '点击“授权”按钮，你将跳转到 Mercado Libre 进行登录和授权',
        helpContent:
            '请登录 Mercado Libre 卖家后台，点击右上角账号头像进入“我的资料”，主账号具备完整的 API 应用授权权限；子账号（Collaborator）无法完成 OAuth 授权。',
        tutorialSteps: [
            '1. 选择店铺类型「Mercado Libre」与对应国家站点，填写便于识别的自定义店铺名称。',
            '2. 按需开启「平台仓订单同步」（同步 Mercado Envios Full 仓订单）。',
            '3. 点击「授权」按钮完成保存；如需立即对接线上 API，可在高级配置中补充 OAuth 凭证。',
        ],
    },
    {
        value: 2,
        platform: 'SHOPEE',
        label: 'Shopee',
        shortLabel: 'Shopee',
        badgeText: 'SP',
        accentBg: '#ee4d2d',
        accentText: '#ffffff',
        notice: '暂不支持无权限子账号直接授权，请使用 Shopee 主账号（Main Account）进行授权。如何确认主账号？',
        authHint: '点击“授权”按钮，你将跳转到 Shopee 进行登录和授权',
        helpContent:
            'Shopee 主账号通常以 :main 结尾或在卖家中心「子账号平台」中角色为 Admin/Owner，支持一次性绑定并授权名下多个站点店铺。',
        tutorialSteps: [
            '1. 选择店铺类型「Shopee」与对应站点（如巴西 BR / 墨西哥 MX 等），填写店铺名称。',
            '2. 按需开启「平台仓订单同步」（同步 Shopee 官方仓 / SBS 订单）。',
            '3. 点击「授权」按钮完成保存；后续可在编辑中补充 partner_id、partner_key 与 access_token。',
        ],
    },
    {
        value: 3,
        platform: 'AMAZON',
        label: 'Amazon',
        shortLabel: 'Amazon',
        badgeText: 'AZ',
        accentBg: '#232f3e',
        accentText: '#ff9900',
        notice: '请使用 Amazon Seller Central 主账号进行 SP-API 授权，子账号可能缺少应用授权权限。如何确认主账号？',
        authHint: '点击“授权”按钮，你将跳转到 Amazon Seller Central 进行登录和授权',
        helpContent:
            '登录 Amazon Seller Central，进入「设置 -> 用户权限」，具备「主要用户 / Primary User」标识的账号即可完成 SP-API 授权。',
        tutorialSteps: [
            '1. 选择店铺类型「Amazon」与对应站点（如巴西 BR / 美国 US 等），填写店铺名称。',
            '2. 按需开启「平台仓订单同步」（同步 Amazon FBA 仓订单）。',
            '3. 点击「授权」按钮完成店铺创建与授权状态登记。',
        ],
    },
]

export const SHOP_SITES_MAP: Record<ShopType, ShopSiteOption[]> = {
    1: [
        { code: 'MLA', name: '阿根廷' },
        { code: 'MLB', name: '巴西' },
        { code: 'MLM', name: '墨西哥' },
        { code: 'MLC', name: '智利' },
        { code: 'MCO', name: '哥伦比亚' },
        { code: 'MPE', name: '秘鲁' },
        { code: 'MLU', name: '乌拉圭' },
    ],
    2: [
        { code: 'BR', name: '巴西' },
        { code: 'MX', name: '墨西哥' },
        { code: 'CO', name: '哥伦比亚' },
        { code: 'CL', name: '智利' },
        { code: 'SG', name: '新加坡' },
        { code: 'MY', name: '马来西亚' },
        { code: 'TH', name: '泰国' },
        { code: 'VN', name: '越南' },
        { code: 'PH', name: '菲律宾' },
        { code: 'TW', name: '台湾' },
    ],
    3: [
        { code: 'BR', name: '巴西' },
        { code: 'US', name: '美国' },
        { code: 'MX', name: '墨西哥' },
        { code: 'CA', name: '加拿大' },
        { code: 'UK', name: '英国' },
        { code: 'DE', name: '德国' },
        { code: 'JP', name: '日本' },
    ],
}

export const SHOP_AUTH_STATUS_OPTIONS: Array<{
    value: ShopAuthStatus
    label: string
    tagType: 'success' | 'warning' | 'danger'
}> = [
    { value: 'AUTHORIZED', label: '已授权', tagType: 'success' },
    { value: 'PENDING', label: '待授权', tagType: 'warning' },
    { value: 'EXPIRED', label: '已过期', tagType: 'danger' },
]

export function getShopTypeOption(shopType?: number | null): ShopTypeOption {
    return SHOP_TYPE_OPTIONS.find((item) => item.value === Number(shopType)) || SHOP_TYPE_OPTIONS[0]
}

export function getShopSiteLabel(shopType: number | undefined, siteCode?: string): string {
    if (!siteCode) return '-'
    const sites = SHOP_SITES_MAP[(Number(shopType) as ShopType) || 1] || []
    const matched = sites.find((s) => s.code === siteCode)
    return matched ? `${matched.name} (${matched.code})` : siteCode
}

export const MELI_EMPTY_GTIN_ATTR = {
    id: 'EMPTY_GTIN_REASON',
    value_id: '17055160',
} as const

const pimApi = {
    // 母档案管理
    listProfiles: (params?: PageQuery & ApiParams) =>
        ajaxGet<PageData<MasterProductProfile>>({ url: '/api/pim/profiles/', params }),
    getProfileDetail: (id: Id) =>
        ajaxGet<MasterProductProfile>({ url: `/api/pim/profiles/${id}/` }),
    createProfile: (params: Partial<MasterProductProfile>) =>
        ajaxPost<MasterProductProfile>({ url: '/api/pim/profiles/', params }),
    updateProfile: (params: Partial<MasterProductProfile> & { id: Id }) =>
        ajaxPut<MasterProductProfile>({ url: '/api/pim/profiles/', params }),
    deleteProfile: (id: Id) =>
        ajaxDelete({ url: '/api/pim/profiles/', params: { id } }),
    searchGoodsForProfile: (params?: {
        search_field?: 'all' | 'sku' | 'spu' | 'title'
        keyword?: string
        page?: number
        limit?: number
    }) => ajaxGet<PageData<GoodsSearchItem>>({ url: '/api/pim/profiles/goods-search/', params }),

    // 店铺配置与授权管理
    listShops: (params?: PageQuery & ApiParams) =>
        ajaxGet<PageData<ChannelShopConfig>>({ url: '/api/pim/shops/', params }),
    getShopMeta: () =>
        ajaxGet<ShopMetaResponse>({ url: '/api/pim/shops/meta/' }),
    createShop: (params: Partial<ChannelShopConfig>) =>
        ajaxPost<ChannelShopConfig>({ url: '/api/pim/shops/', params }),
    updateShop: (params: Partial<ChannelShopConfig> & { id: Id }) =>
        ajaxPut<ChannelShopConfig>({ url: '/api/pim/shops/', params }),
    deleteShop: (id: Id) =>
        ajaxDelete({ url: '/api/pim/shops/', params: { id } }),
    reauthorizeShop: (id: Id) =>
        ajaxPost<ChannelShopConfig>({ url: `/api/pim/shops/${id}/reauthorize/` }),
    refreshShopToken: (id: Id) =>
        ajaxPost<ChannelShopConfig>({ url: `/api/pim/shops/${id}/refresh-token/` }),
    toggleShopSync: (id: Id, sync_platform_warehouse_order?: boolean) =>
        ajaxPost<ChannelShopConfig>({
            url: `/api/pim/shops/${id}/toggle-sync/`,
            params:
                sync_platform_warehouse_order === undefined
                    ? {}
                    : { sync_platform_warehouse_order },
        }),

    // Mercado Libre OAuth 2.0 授权流程
    getMeliOAuthConfig: () =>
        ajaxGet<MeliOAuthConfig>({ url: '/api/pim/oauth/mercado/config/' }),
    saveMeliOAuthConfig: (params: {
        app_id: string
        client_secret?: string
        redirect_uri?: string
        use_pkce?: boolean
    }) => ajaxPut<MeliOAuthConfig>({ url: '/api/pim/oauth/mercado/config/', params }),
    createMeliAuthorizeUrl: (params: {
        shop_pk?: Id
        site?: string
        shop_name?: string
        shop_id?: string
        sync_platform_warehouse_order?: boolean
        frontend_origin?: string
    }) => ajaxPost<MeliAuthorizeUrlResponse>({ url: '/api/pim/oauth/mercado/authorize-url/', params }),
    exchangeMeliOAuthCode: (params: { code?: string; callback_url?: string; state?: string }) =>
        ajaxPost<MeliExchangeResponse>({ url: '/api/pim/oauth/mercado/exchange/', params }),

    // 标准属性 -> 平台属性映射
    listAttributeMappings: (params?: PageQuery & ApiParams) =>
        ajaxGet<PageData<ChannelAttributeMapping>>({ url: '/api/pim/attribute-mappings/', params }),
    createAttributeMapping: (params: Partial<ChannelAttributeMapping>) =>
        ajaxPost<ChannelAttributeMapping>({ url: '/api/pim/attribute-mappings/', params }),
    updateAttributeMapping: (params: Partial<ChannelAttributeMapping> & { id: Id }) =>
        ajaxPut<ChannelAttributeMapping>({ url: '/api/pim/attribute-mappings/', params }),
    deleteAttributeMapping: (id: Id) =>
        ajaxDelete({ url: '/api/pim/attribute-mappings/', params: { id } }),

    // 类目预测 & 类目 Schema（含 7 天缓存与自动预填）
    predictCategories: (params: { platform: PlatformType; q: string; shop_id?: string }) =>
        ajaxGet<CategoryPredictResponse>({ url: '/api/pim/categories/predict/', params }),
    getCategorySchema: (params: {
        platform: PlatformType
        category_id: string
        profile_id?: string
        shop_id?: string
        refresh?: boolean
    }) => ajaxGet<CategorySchemaResponse>({ url: '/api/pim/categories/schema/', params }),

    // 刊登草稿嵌套 CRUD
    listListings: (params?: PageQuery & ApiParams) =>
        ajaxGet<PageData<ChannelListing>>({ url: '/api/pim/listings/', params }),
    getListingDetail: (id: Id) =>
        ajaxGet<ChannelListing>({ url: `/api/pim/listings/${id}/` }),
    createListing: (params: Partial<ChannelListing>) =>
        ajaxPost<ChannelListing>({ url: '/api/pim/listings/', params }),
    updateListing: (params: Partial<ChannelListing> & { id: Id }) =>
        ajaxPut<ChannelListing>({ url: '/api/pim/listings/', params }),
    deleteListing: (id: Id) =>
        ajaxDelete({ url: '/api/pim/listings/', params: { id } }),

    // 一键发布与美客多防呆拆分
    publishListing: (id: Id) =>
        ajaxPost<PublishResultData>({ url: `/api/pim/listings/${id}/publish/` }),
    splitListingToSingles: (id: Id, params?: { delete_source?: boolean }) =>
        ajaxPost<SplitToSinglesResponse>({
            url: `/api/pim/listings/${id}/split-to-singles/`,
            params: params || {},
        }),
}

export default pimApi
