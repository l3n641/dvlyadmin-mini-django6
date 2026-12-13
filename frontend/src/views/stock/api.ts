import { ajaxDownloadExcel, ajaxGet, ajaxPost } from '@/api/request'
import type { ApiParams, PageData, PageQuery } from '@/types/api'

export interface StockListItem {
    id: string
    goods_code: string
    goods_desc: string
    goods_qty: number
    on_hand_stock: number
    can_order_stock: number
    ordered_stock: number
    inspect_stock: number
    hold_stock: number
    damage_stock: number
    asn_stock: number
    dn_stock: number
    pre_load_stock: number
    pre_sort_stock: number
    sorted_stock: number
    pick_stock: number
    picked_stock: number
    back_order_stock: number
    supplier: string
    creater: string
    create_datetime?: string
    update_datetime?: string
}

export interface StockBinItem {
    id: string
    bin_name: string
    goods_code: string
    goods_desc: string
    goods_qty: number
    pick_qty: number
    picked_qty: number
    available_qty: number
    bin_size: string
    bin_property: string
    asn_code: string
    t_code: string
    creater: string
    create_datetime?: string
    update_datetime?: string
}

export interface BinStoredGoodsSummary {
    goods_code: string
    goods_desc: string
    qty: number
}

export interface BinStockStatusItem {
    id: string
    bin_name: string
    bin_size: string
    bin_property: string
    empty_label: boolean
    creater: string
    stored_goods: BinStoredGoodsSummary[]
    total_goods_qty: number
    create_datetime?: string
    update_datetime?: string
}

export interface CyclecountItem {
    id: string
    creater: string
    cyclecount_status: number
    bin_name: string
    goods_code: string
    goods_qty: number
    physical_inventory: number
    difference: number
    t_code: string
    count_date: string
    create_datetime?: string
    update_datetime?: string
}

export interface StockGoodsOption {
    goods_code: string
    goods_desc: string
    total_qty: number
    bin_count: number
}

export interface TargetBinOption {
    id: string
    bin_name: string
    bin_size: string
    bin_property: string
    empty_label: boolean
    stored_goods: Array<{ goods_code: string; total_qty: number }>
}

export interface StockCostLayerItem {
    id: string
    goods_code: string
    goods_desc: string
    source_type: string
    source_type_label: string
    source_code: string
    source_detail_id: string
    supplier: string
    unit_cost: number
    in_qty: number
    consumed_qty: number
    remaining_qty: number
    remaining_value: number
    in_datetime: string
    creater: string
    remark: string
    create_datetime?: string
    update_datetime?: string
}

export interface StockCostLayerSummary {
    total_batch_count: number
    active_batch_count: number
    total_in_qty: number
    total_remaining_qty: number
    total_remaining_value: number
}

export interface StockCostAllocationItem {
    id: string
    dn_code: string
    dn_detail_id: string
    goods_code: string
    goods_desc: string
    customer: string
    cost_layer: string
    source_type: string
    source_type_label: string
    source_code: string
    allocated_qty: number
    unit_cost: number
    total_cost: number
    sale_unit_price: number
    sale_amount: number
    gross_profit: number
    gross_margin_rate: number
    allocated_datetime: string
    creater: string
    create_datetime?: string
}

export function getBinPropertyTagType(prop?: string): 'success' | 'danger' | 'warning' | 'info' {
    const val = (prop || '').trim().toLowerCase()
    if (val.includes('damage') || val.includes('破损') || val.includes('残次')) {
        return 'danger'
    }
    if (val.includes('inspect') || val.includes('质检')) {
        return 'warning'
    }
    if (val.includes('hold') || val.includes('锁货')) {
        return 'info'
    }
    return 'success'
}

export function stocklistList(params?: PageQuery) {
    return ajaxGet<PageData<StockListItem>>({ url: '/api/stock/stocklist/', params })
}

export function stocklistExport(queryParams?: ApiParams, params?: ApiParams) {
    return ajaxDownloadExcel({ url: '/api/stock/stocklist/export_data/', queryParams, params })
}

export function stocklistSync() {
    return ajaxPost<{ created_bins: number; synced_goods: number }>({
        url: '/api/stock/stocklist/sync/',
        params: {},
    })
}

export function stockbinlistList(params?: PageQuery) {
    return ajaxGet<PageData<StockBinItem>>({ url: '/api/stock/stockbinlist/', params })
}

export function stockbinlistExport(queryParams?: ApiParams, params?: ApiParams) {
    return ajaxDownloadExcel({ url: '/api/stock/stockbinlist/export_data/', queryParams, params })
}

export function stockbinMoveToBin(id: string, params: { bin_name: string; move_qty: number }) {
    return ajaxPost<{ source_bin: string; target_bin: string; goods_code: string; move_qty: number }>({
        url: `/api/stock/stockbinlist/${id}/movetobin/`,
        params,
    })
}

export function emptybinList(params?: PageQuery) {
    return ajaxGet<PageData<BinStockStatusItem>>({ url: '/api/stock/emptybin/', params })
}

export function emptybinExport(queryParams?: ApiParams, params?: ApiParams) {
    return ajaxDownloadExcel({ url: '/api/stock/emptybin/export_data/', queryParams, params })
}

export function occupiedbinList(params?: PageQuery) {
    return ajaxGet<PageData<BinStockStatusItem>>({ url: '/api/stock/occupiedbin/', params })
}

export function occupiedbinExport(queryParams?: ApiParams, params?: ApiParams) {
    return ajaxDownloadExcel({ url: '/api/stock/occupiedbin/export_data/', queryParams, params })
}

export function cyclecountList(params?: PageQuery) {
    return ajaxGet<PageData<CyclecountItem>>({ url: '/api/stock/cyclecount/', params })
}

export function cyclecountGenerate() {
    return ajaxPost<CyclecountItem[]>({ url: '/api/stock/cyclecount/generate/', params: {} })
}

export function cyclecountConfirm(items: Array<{ id: string; physical_inventory: number }>) {
    return ajaxPost<CyclecountItem[]>({ url: '/api/stock/cyclecount/confirm/', params: { items } })
}

export function cyclecountReset(id: string) {
    return ajaxPost<CyclecountItem>({ url: `/api/stock/cyclecount/${id}/reset/`, params: {} })
}

export function cyclecountExport(queryParams?: ApiParams, params?: ApiParams) {
    return ajaxDownloadExcel({ url: '/api/stock/cyclecount/export_data/', queryParams, params })
}

export function cyclecountRecorderList(params?: PageQuery) {
    return ajaxGet<PageData<CyclecountItem>>({ url: '/api/stock/cyclecountrecorder/', params })
}

export function cyclecountRecorderExport(queryParams?: ApiParams, params?: ApiParams) {
    return ajaxDownloadExcel({ url: '/api/stock/cyclecountrecorder/export_data/', queryParams, params })
}

export function handcountList(params?: PageQuery) {
    return ajaxGet<PageData<CyclecountItem>>({ url: '/api/stock/handcount/', params })
}

export function handcountGenerate(goods_code: string) {
    return ajaxPost<CyclecountItem[]>({ url: '/api/stock/handcount/generate/', params: { goods_code } })
}

export function handcountConfirm(items: Array<{ id: string; physical_inventory: number }>) {
    return ajaxPost<CyclecountItem[]>({ url: '/api/stock/handcount/confirm/', params: { items } })
}

export function handcountReset(id: string) {
    return ajaxPost<CyclecountItem>({ url: `/api/stock/handcount/${id}/reset/`, params: {} })
}

export function handcountExport(queryParams?: ApiParams, params?: ApiParams) {
    return ajaxDownloadExcel({ url: '/api/stock/handcount/export_data/', queryParams, params })
}

export function handcountRecorderList(params?: PageQuery) {
    return ajaxGet<PageData<CyclecountItem>>({ url: '/api/stock/handcountrecorder/', params })
}

export function handcountRecorderExport(queryParams?: ApiParams, params?: ApiParams) {
    return ajaxDownloadExcel({ url: '/api/stock/handcountrecorder/export_data/', queryParams, params })
}

export function searchStockGoods(q = '') {
    return ajaxGet<StockGoodsOption[]>({ url: '/api/stock/goods_search/', params: { q } })
}

export function searchTargetBins(params: { q?: string; exclude_bin?: string }) {
    return ajaxGet<TargetBinOption[]>({ url: '/api/stock/bin_options/', params })
}

export function costLayerList(params?: PageQuery) {
    return ajaxGet<PageData<StockCostLayerItem>>({ url: '/api/stock/costlayer/', params })
}

export function costLayerExport(queryParams?: ApiParams, params?: ApiParams) {
    return ajaxDownloadExcel({ url: '/api/stock/costlayer/export_data/', queryParams, params })
}

export function costLayerSummary(params?: ApiParams) {
    return ajaxGet<StockCostLayerSummary>({ url: '/api/stock/costlayer/summary/', params })
}

export function costLayerInitOpening() {
    return ajaxPost<{ created_layers: number; total_qty: number; skipped_goods: number }>({
        url: '/api/stock/costlayer/init_opening/',
        params: {},
    })
}

export function costAllocationList(params?: PageQuery) {
    return ajaxGet<PageData<StockCostAllocationItem>>({ url: '/api/stock/costallocation/', params })
}

export function costAllocationExport(queryParams?: ApiParams, params?: ApiParams) {
    return ajaxDownloadExcel({ url: '/api/stock/costallocation/export_data/', queryParams, params })
}

export default {
    stocklistList,
    stocklistExport,
    stocklistSync,
    stockbinlistList,
    stockbinlistExport,
    stockbinMoveToBin,
    emptybinList,
    emptybinExport,
    occupiedbinList,
    occupiedbinExport,
    cyclecountList,
    cyclecountGenerate,
    cyclecountConfirm,
    cyclecountReset,
    cyclecountExport,
    cyclecountRecorderList,
    cyclecountRecorderExport,
    handcountList,
    handcountGenerate,
    handcountConfirm,
    handcountReset,
    handcountExport,
    handcountRecorderList,
    handcountRecorderExport,
    searchStockGoods,
    searchTargetBins,
    costLayerList,
    costLayerExport,
    costLayerSummary,
    costLayerInitOpening,
    costAllocationList,
    costAllocationExport,
}
