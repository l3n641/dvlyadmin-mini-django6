import {
    ajaxGet,
    ajaxPost,
    ajaxDelete,
    ajaxPut,
    ajaxDownloadExcel,
} from '@/api/request'
import type { ApiParams, BaseModel, Id, IdParams, PageData, PageQuery } from '@/types/api'

/** ASN 状态选项 */
export const ASN_STATUS_MAP: Record<number, { label: string; type: 'info' | 'warning' | 'primary' | 'success' | 'danger' }> = {
    1: { label: '待到货', type: 'info' },
    2: { label: '待卸货', type: 'warning' },
    3: { label: '待分拣', type: 'primary' },
    4: { label: '已分拣', type: 'warning' },
    5: { label: '收货完成', type: 'success' },
}

/** 到货通知书明细 */
export interface AsnDetailItem extends BaseModel {
    asn_code: string
    asn_status: number
    asn_status_label?: string
    supplier: string
    goods_code: string
    goods_desc: string
    goods_image?: string
    goods_qty: number
    goods_actual_qty: number
    sorted_qty: number
    pending_putaway_qty?: number
    goods_shortage_qty: number
    goods_more_qty: number
    goods_damage_qty: number
    goods_weight: number
    goods_volume: number
    purchase_price?: number
    goods_cost: number
    creater: string
}

/** 到货通知书主表 */
export interface AsnListItem extends BaseModel {
    asn_code: string
    asn_status: number
    asn_status_label?: string
    total_weight: number
    total_volume: number
    total_cost: number
    supplier: string
    creater: string
    bar_code: string
    transportation_fee?: Record<string, unknown>
    details?: AsnDetailItem[]
}

/** 到货通知书新增/编辑产品行 */
export interface AsnProductFormItem {
    goods_code: string
    goods_qty: number
    purchase_price?: number
    goods_image?: string
}

/** 到货通知书新增/编辑参数 */
export interface AsnSavePayload {
    id?: Id
    asn_code?: string
    supplier: string
    items: AsnProductFormItem[]
}

/** 供应商下拉项 */
export interface InboundSupplierOption {
    id: Id
    supplier_name: string
    supplier_city: string
    supplier_level: number
}

/** 商品下拉项 */
export interface InboundGoodsOption {
    id: Id
    goods_code: string
    goods_desc: string
    goods_weight: number
    unit_volume: number
    goods_cost: number
    goods_unit: string
    goods_supplier: string
    goods_image?: string
}

/** 库位已存放商品汇总 */
export interface BinStoredGoodsItem {
    goods_code: string
    goods_desc: string
    total_qty: number
}

/** 库位下拉项 */
export interface InboundBinOption {
    id: Id
    bin_name: string
    bin_size: string
    bin_property: string
    empty_label: boolean
    stored_goods?: BinStoredGoodsItem[]
}

/** 上架混放提示返回数据 */
export interface MoveToBinConflictData {
    require_confirm?: boolean
    bin_name?: string
    current_goods_code?: string
    existing_goods?: BinStoredGoodsItem[]
}

/** 收货管理下拉选项 */
export interface InboundOptionsData {
    supplier_list: InboundSupplierOption[]
    goods_list: InboundGoodsOption[]
    bin_list: InboundBinOption[]
}

/** 到货通知书打印详情 */
export interface AsnViewPrintData {
    asn: AsnListItem
    asn_detail: AsnDetailItem[]
    supplier_detail: {
        supplier_name: string
        supplier_city: string
        supplier_address: string
        supplier_contact: string
    }
    warehouse_detail: {
        warehouse_name: string
        warehouse_city: string
        warehouse_address: string
        warehouse_contact: string
    }
}

const api = {
    // 到货通知书主表
    asnList: (params?: PageQuery) => ajaxGet<PageData<AsnListItem>>({ url: `/api/inbound/asnlist/`, params }),
    asnAdd: (params: AsnSavePayload) => ajaxPost<AsnListItem>({ url: `/api/inbound/asnlist/`, params }),
    asnEdit: (params: AsnSavePayload) => ajaxPut<AsnListItem>({ url: `/api/inbound/asnlist/`, params }),
    asnDel: (params: IdParams) => ajaxDelete({ url: `/api/inbound/asnlist/`, params }),
    asnExport: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/inbound/asnlist/export_data/`, queryParams, params }),

    // ASN 状态流转与查看打印
    asnViewPrint: (id: Id) => ajaxGet<AsnViewPrintData>({ url: `/api/inbound/asnlist/${id}/view_print/` }),
    asnPreload: (id: Id) => ajaxPost<AsnListItem>({ url: `/api/inbound/asnlist/${id}/preload/` }),
    asnPresort: (id: Id) => ajaxPost<AsnListItem>({ url: `/api/inbound/asnlist/${id}/presort/` }),
    asnSorted: (id: Id, goodsData: Array<{ goods_code: string; goods_actual_qty: number }>) =>
        ajaxPost<AsnListItem>({ url: `/api/inbound/asnlist/${id}/sorted/`, params: { goodsData } }),

    // 到货通知书明细（待到货/待卸货/待分拣/已分拣/短少/多到货/收货明细）
    asnDetailList: (params?: PageQuery) => ajaxGet<PageData<AsnDetailItem>>({ url: `/api/inbound/asndetail/`, params }),
    asnDetailExport: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/inbound/asndetail/export_data/`, queryParams, params }),
    moveToBin: (id: Id, params: { bin_name: string; qty: number; confirm_merge?: boolean }) =>
        ajaxPost<AsnDetailItem & MoveToBinConflictData>({ url: `/api/inbound/asndetail/${id}/movetobin/`, params }),

    // 下拉选项（供应商、商品、库位）与商品动态搜索
    inboundOptions: (params?: { include_suppliers?: number; include_goods?: number; include_bins?: number; goods_limit?: number }) =>
        ajaxGet<InboundOptionsData>({ url: `/api/inbound/inbound_options/`, params }),
    goodsSearch: (params?: { keyword?: string; goods_codes?: string; limit?: number }) =>
        ajaxGet<InboundGoodsOption[]>({ url: `/api/inbound/goods_search/`, params }),
}

export default api
