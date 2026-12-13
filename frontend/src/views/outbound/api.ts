import {
    ajaxGet,
    ajaxPost,
    ajaxDelete,
    ajaxPut,
    ajaxDownloadExcel,
} from '@/api/request'
import type { ApiParams, BaseModel, Id, IdParams, PageData, PageQuery } from '@/types/api'

/** DN 发货单状态映射 */
export const DN_STATUS_MAP: Record<number, { label: string; type: 'info' | 'warning' | 'primary' | 'success' | 'danger' }> = {
    1: { label: '预发货单', type: 'info' },
    2: { label: '新发货单', type: 'primary' },
    3: { label: '待拣货', type: 'warning' },
    4: { label: '已拣货', type: 'warning' },
    5: { label: '已发货', type: 'primary' },
    6: { label: '已签收', type: 'success' },
}

/** 拣货单状态映射 */
export const PICKING_STATUS_MAP: Record<number, { label: string; type: 'info' | 'warning' | 'primary' | 'success' | 'danger' }> = {
    0: { label: '待拣货', type: 'warning' },
    1: { label: '已拣货', type: 'success' },
}

/** 波次拣货状态映射 */
export const WAVE_STATUS_MAP: Record<number, { label: string; type: 'info' | 'warning' | 'primary' | 'success' | 'danger' }> = {
    1: { label: '待拣货', type: 'warning' },
    2: { label: '已完成', type: 'success' },
    3: { label: '已取消', type: 'info' },
}

/** 发货单明细 */
export interface DnDetailItem extends BaseModel {
    dn_code: string
    dn_status: number
    dn_status_label?: string
    customer: string
    goods_code: string
    goods_desc: string
    goods_image?: string
    goods_qty: number
    pick_qty: number
    picked_qty: number
    intransit_qty: number
    delivery_actual_qty: number
    delivery_shortage_qty: number
    delivery_more_qty: number
    delivery_damage_qty: number
    goods_weight: number
    goods_volume: number
    sale_price?: number
    goods_cost: number
    fifo_cost?: number
    gross_profit?: number
    creater: string
    back_order_label: boolean
    back_order_label_text?: string
}

/** 发货单主表 */
export interface DnListItem extends BaseModel {
    dn_code: string
    dn_status: number
    dn_status_label?: string
    total_weight: number
    total_volume: number
    total_cost: number
    total_fifo_cost?: number
    total_gross_profit?: number
    customer: string
    creater: string
    bar_code: string
    back_order_label: boolean
    back_order_label_text?: string
    wave_code?: string
    transportation_fee?: Record<string, unknown>
    details?: DnDetailItem[]
}

/** 拣货单明细 */
export interface PickingListItem extends BaseModel {
    dn_code: string
    wave_code?: string
    bin_name: string
    goods_code: string
    goods_desc: string
    picking_status: number
    picking_status_label?: string
    pick_qty: number
    picked_qty: number
    creater: string
    t_code: string
}

/** 波次拣货主表 */
export interface WavePickItem extends BaseModel {
    wave_code: string
    wave_status: number
    wave_status_label?: string
    dn_count: number
    sku_count: number
    total_pick_qty: number
    total_picked_qty: number
    customer_summary: string
    dn_codes_summary: string
    remark: string
    creater: string
}

/** 波次候选发货单项 */
export interface WaveCandidateDnItem extends DnListItem {
    sku_count: number
    total_goods_qty: number
}

/** 波次库位汇总中的单笔发货单分配项 */
export interface WaveSummaryAllocationItem {
    id: Id
    dn_code: string
    customer: string
    pick_qty: number
    picked_qty: number
    picking_status: number
    t_code: string
}

/** 波次按【库位+商品】汇总项（总拣单视图） */
export interface WaveSummaryItem {
    bin_name: string
    goods_code: string
    goods_desc: string
    goods_image?: string
    total_pick_qty: number
    total_picked_qty: number
    picking_status: number
    allocations: WaveSummaryAllocationItem[]
}

/** 波次按【发货单】分组项（播种分货单视图） */
export interface WaveSeedingOrderItem {
    dn_id: Id
    dn_code: string
    customer: string
    dn_status: number
    total_pick_qty: number
    total_picked_qty: number
    items: Array<{
        id: Id
        bin_name: string
        goods_code: string
        goods_desc: string
        goods_image?: string
        pick_qty: number
        picked_qty: number
        picking_status: number
    }>
}

/** 波次详情与打印数据 */
export interface WaveViewDetailData {
    wave: WavePickItem
    dn_list: DnListItem[]
    summary_list: WaveSummaryItem[]
    seeding_list: WaveSeedingOrderItem[]
    picking_list: PickingListItem[]
    warehouse_detail: {
        warehouse_name: string
        warehouse_city: string
        warehouse_address: string
        warehouse_contact: string
    }
}

/** 发货单新增/编辑产品行 */
export interface DnProductFormItem {
    goods_code: string
    goods_qty: number
    sale_price?: number
    goods_image?: string
}

/** FIFO 利润统计汇总指标 */
export interface ProfitSummaryMetrics {
    order_count: number
    sku_count: number
    total_shipped_qty: number
    total_revenue: number
    total_fifo_cost: number
    total_gross_profit: number
    gross_margin_rate: number
}

/** FIFO 利润统计分组行 */
export interface ProfitGroupItem {
    group_key: string
    dn_code: string
    goods_code: string
    goods_desc: string
    customer: string
    order_count: number
    sku_count: number
    shipped_qty: number
    revenue: number
    fifo_cost: number
    gross_profit: number
    gross_margin_rate: number
    latest_datetime: string
}

/** FIFO 利润统计响应 */
export interface ProfitSummaryData {
    summary: ProfitSummaryMetrics
    items: ProfitGroupItem[]
}

/** 发货单新增/编辑参数 */
export interface DnSavePayload {
    id?: Id
    dn_code?: string
    customer: string
    items: DnProductFormItem[]
}

/** 客户下拉项 */
export interface OutboundCustomerOption {
    id: Id
    customer_name: string
    customer_city: string
    customer_address: string
    customer_contact: string
    customer_manager: string
    customer_level: number
}

/** 司机下拉项 */
export interface OutboundDriverOption {
    id: Id
    driver_name: string
    license_plate: string
    contact: string
}

/** 商品下拉项 */
export interface OutboundGoodsOption {
    id: Id
    goods_code: string
    goods_desc: string
    goods_weight: number
    unit_volume: number
    goods_cost: number
    goods_price: number
    goods_unit: string
    goods_supplier: string
    goods_image?: string
    on_hand_stock?: number
    can_order_stock?: number
}

/** 发货管理公共下拉选项 */
export interface OutboundOptionsData {
    customer_list: OutboundCustomerOption[]
    driver_list: OutboundDriverOption[]
    goods_list: OutboundGoodsOption[]
}

/** 发货单查看与打印详情 */
export interface DnViewPrintData {
    dn: DnListItem
    dn_detail: DnDetailItem[]
    picking_list: PickingListItem[]
    customer_detail: {
        customer_name: string
        customer_city: string
        customer_address: string
        customer_contact: string
        customer_manager?: string
    }
    warehouse_detail: {
        warehouse_name: string
        warehouse_city: string
        warehouse_address: string
        warehouse_contact: string
    }
    dispatch_detail: {
        driver_name: string
        contact: string
        create_datetime: string
    }
}

/** 拣货单打印及待拣数据 */
export interface DnPickingListData {
    dn: DnListItem
    picking_list: PickingListItem[]
}

const api = {
    // 发货单主表
    dnList: (params?: PageQuery) => ajaxGet<PageData<DnListItem>>({ url: `/api/outbound/dnlist/`, params }),
    dnAdd: (params: DnSavePayload) => ajaxPost<DnListItem>({ url: `/api/outbound/dnlist/`, params }),
    dnEdit: (params: DnSavePayload) => ajaxPut<DnListItem>({ url: `/api/outbound/dnlist/`, params }),
    dnDel: (params: IdParams) => ajaxDelete({ url: `/api/outbound/dnlist/`, params }),
    dnExport: (queryParams?: ApiParams, params?: ApiParams) =>
        ajaxDownloadExcel({ url: `/api/outbound/dnlist/export_data/`, queryParams, params }),

    // 发货单状态流转与打印
    dnViewPrint: (id: Id) => ajaxGet<DnViewPrintData>({ url: `/api/outbound/dnlist/${id}/view_print/` }),
    dnNewOrder: (id: Id) => ajaxPost<DnListItem>({ url: `/api/outbound/dnlist/${id}/neworder/` }),
    dnOrderReleaseAll: () =>
        ajaxPost<{ released_count: number; back_order_codes: string[] }>({ url: `/api/outbound/dnlist/orderrelease/` }),
    dnOrderRelease: (id: Id) =>
        ajaxPost<{ dn: DnListItem; released: boolean; back_order_dn_code: string | null }>({
            url: `/api/outbound/dnlist/${id}/orderrelease/`,
        }),
    dnPickingList: (id: Id) => ajaxGet<DnPickingListData>({ url: `/api/outbound/dnlist/${id}/pickinglist/` }),
    dnPicked: (
        id: Id,
        goodsData: Array<{
            id?: Id
            t_code?: string
            bin_name: string
            goods_code: string
            picked_qty: number
        }>
    ) => ajaxPost<DnListItem>({ url: `/api/outbound/dnlist/${id}/picked/`, params: { goodsData } }),
    dnDispatch: (id: Id, driver: string) =>
        ajaxPost<DnListItem>({ url: `/api/outbound/dnlist/${id}/dispatch/`, params: { driver } }),
    dnPod: (
        id: Id,
        goodsData: Array<{
            goods_code: string
            delivery_actual_qty: number
            delivery_damage_qty: number
        }>
    ) => ajaxPost<DnListItem>({ url: `/api/outbound/dnlist/${id}/pod/`, params: { goodsData } }),

    // 发货单明细（预发货单/新发货单/欠货订单/待拣货/已拣货/已发货/签收回单）
    dnDetailList: (params?: PageQuery) => ajaxGet<PageData<DnDetailItem>>({ url: `/api/outbound/dndetail/`, params }),
    dnDetailDel: (params: IdParams) => ajaxDelete({ url: `/api/outbound/dndetail/`, params }),
    dnDetailExport: (queryParams?: ApiParams, params?: ApiParams) =>
        ajaxDownloadExcel({ url: `/api/outbound/dndetail/export_data/`, queryParams, params }),

    // 拣货单明细
    pickingList: (params?: PageQuery) => ajaxGet<PageData<PickingListItem>>({ url: `/api/outbound/pickinglist/`, params }),
    pickingListExport: (queryParams?: ApiParams, params?: ApiParams) =>
        ajaxDownloadExcel({ url: `/api/outbound/pickinglist/export_data/`, queryParams, params }),

    // 波次拣货
    waveList: (params?: PageQuery) => ajaxGet<PageData<WavePickItem>>({ url: `/api/outbound/wavepick/`, params }),
    waveCreate: (params: { dn_ids?: Id[]; dn_codes?: string[]; remark?: string }) =>
        ajaxPost<WavePickItem>({ url: `/api/outbound/wavepick/`, params }),
    waveAutoCreate: (params: {
        max_orders?: number
        customer?: string
        order_type?: 'all' | 'single_sku' | 'multi_sku'
        include_new_orders?: boolean
        remark?: string
    }) => ajaxPost<WavePickItem>({ url: `/api/outbound/wavepick/auto_create/`, params }),
    waveCandidates: (params?: { dn_status?: number; customer?: string; keyword?: string }) =>
        ajaxGet<WaveCandidateDnItem[]>({ url: `/api/outbound/wavepick/candidates/`, params }),
    waveViewDetail: (id: Id) => ajaxGet<WaveViewDetailData>({ url: `/api/outbound/wavepick/${id}/view_detail/` }),
    waveConfirmPick: (
        id: Id,
        params: {
            summaryData?: Array<{ bin_name: string; goods_code: string; picked_qty: number }>
            pickingData?: Array<{ id: Id; picked_qty: number }>
        }
    ) => ajaxPost<WavePickItem>({ url: `/api/outbound/wavepick/${id}/confirm_pick/`, params }),
    waveCancel: (id: Id) => ajaxPost<WavePickItem>({ url: `/api/outbound/wavepick/${id}/cancel/` }),
    waveDel: (params: IdParams) => ajaxDelete({ url: `/api/outbound/wavepick/`, params }),
    waveExport: (queryParams?: ApiParams, params?: ApiParams) =>
        ajaxDownloadExcel({ url: `/api/outbound/wavepick/export_data/`, queryParams, params }),

    // 下拉选项（客户、司机、商品）与商品动态搜索
    outboundOptions: (params?: {
        include_customers?: number
        include_drivers?: number
        include_goods?: number
        goods_limit?: number
    }) => ajaxGet<OutboundOptionsData>({ url: `/api/outbound/outbound_options/`, params }),
    goodsSearch: (params?: { keyword?: string; goods_codes?: string; limit?: number }) =>
        ajaxGet<OutboundGoodsOption[]>({ url: `/api/outbound/goods_search/`, params }),

    // FIFO 利润统计
    profitSummary: (params?: {
        group_by?: 'order' | 'sku' | 'customer'
        dn_code?: string
        goods_code?: string
        customer?: string
        source_code?: string
        start_date?: string
        end_date?: string
    }) => ajaxGet<ProfitSummaryData>({ url: `/api/outbound/profit/summary/`, params }),
}

export default api
