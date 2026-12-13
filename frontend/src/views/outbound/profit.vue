<template>
    <div class="lycontainer">
        <el-row :gutter="14" class="kpi-row">
            <el-col :xs="12" :sm="4">
                <el-card shadow="hover" class="kpi-card">
                    <div class="kpi-label">已核算发货单 / SKU</div>
                    <div class="kpi-value">
                        {{ metrics.order_count }}
                        <span class="kpi-sub">/ {{ metrics.sku_count }}</span>
                    </div>
                </el-card>
            </el-col>
            <el-col :xs="12" :sm="4">
                <el-card shadow="hover" class="kpi-card">
                    <div class="kpi-label">出库总件数</div>
                    <div class="kpi-value">{{ metrics.total_shipped_qty }}</div>
                </el-card>
            </el-col>
            <el-col :xs="12" :sm="4">
                <el-card shadow="hover" class="kpi-card">
                    <div class="kpi-label">总销售收入</div>
                    <div class="kpi-value primary">{{ Number(metrics.total_revenue || 0).toFixed(2) }}</div>
                </el-card>
            </el-col>
            <el-col :xs="12" :sm="4">
                <el-card shadow="hover" class="kpi-card">
                    <div class="kpi-label">FIFO 总成本</div>
                    <div class="kpi-value warning">{{ Number(metrics.total_fifo_cost || 0).toFixed(2) }}</div>
                </el-card>
            </el-col>
            <el-col :xs="12" :sm="4">
                <el-card shadow="hover" class="kpi-card">
                    <div class="kpi-label">总毛利</div>
                    <div class="kpi-value" :class="metrics.total_gross_profit >= 0 ? 'success' : 'danger'">
                        {{ Number(metrics.total_gross_profit || 0).toFixed(2) }}
                    </div>
                </el-card>
            </el-col>
            <el-col :xs="12" :sm="4">
                <el-card shadow="hover" class="kpi-card">
                    <div class="kpi-label">综合毛利率</div>
                    <div class="kpi-value" :class="metrics.gross_margin_rate >= 0 ? 'success' : 'danger'">
                        {{ Number(metrics.gross_margin_rate || 0).toFixed(2) }}%
                    </div>
                </el-card>
            </el-col>
        </el-row>

        <el-card class="tableSelect" shadow="hover">
            <lySearchBar :model="searchForm" @search="handleSearch" @reset="handleReset">
                <el-form-item label="发货单号">
                    <el-input
                        v-model.trim="searchForm.dn_code"
                        placeholder="请输入发货单号"
                        clearable
                        style="width: 155px"
                        @keyup.enter="handleSearch"
                    />
                </el-form-item>
                <el-form-item label="商品编码">
                    <el-input
                        v-model.trim="searchForm.goods_code"
                        placeholder="请输入商品编码"
                        clearable
                        style="width: 150px"
                        @keyup.enter="handleSearch"
                    />
                </el-form-item>
                <el-form-item label="客户">
                    <el-input
                        v-model.trim="searchForm.customer"
                        placeholder="请输入客户名称"
                        clearable
                        style="width: 145px"
                        @keyup.enter="handleSearch"
                    />
                </el-form-item>
                <el-form-item label="来源批次号">
                    <el-input
                        v-model.trim="searchForm.source_code"
                        placeholder="ASN单号 / 期初号"
                        clearable
                        style="width: 160px"
                        @keyup.enter="handleSearch"
                    />
                </el-form-item>
                <el-form-item label="出库日期">
                    <el-date-picker
                        v-model="dateRange"
                        type="daterange"
                        value-format="YYYY-MM-DD"
                        range-separator="至"
                        start-placeholder="开始日期"
                        end-placeholder="结束日期"
                        style="width: 240px"
                        @change="handleSearch"
                    />
                </el-form-item>
            </lySearchBar>
        </el-card>

        <el-card class="lytable" shadow="hover">
            <div class="tab-toolbar">
                <el-tabs v-model="activeTab" @tab-change="handleTabChange" class="profit-tabs">
                    <el-tab-pane label="按发货单统计" name="order" />
                    <el-tab-pane label="按商品(SKU)统计" name="sku" />
                    <el-tab-pane label="按客户统计" name="customer" />
                    <el-tab-pane label="FIFO 批次分摊明细" name="allocation" />
                </el-tabs>
                <div class="tab-actions">
                    <el-button type="primary" plain size="small" icon="Refresh" @click="handleSearch">刷新</el-button>
                    <el-button
                        type="success"
                        plain
                        size="small"
                        icon="Download"
                        @click="handleExportAllocations"
                        v-auth="'Export'"
                    >
                        导出分摊明细
                    </el-button>
                </div>
            </div>

            <el-table
                v-if="activeTab !== 'allocation'"
                :data="groupItems"
                v-loading="summaryLoading"
                border
                stripe
                size="small"
                style="width: 100%"
            >
                <el-table-column type="index" label="#" width="50" align="center" />
                <el-table-column v-if="activeTab === 'order'" prop="dn_code" label="发货单号" min-width="165" />
                <el-table-column v-if="activeTab === 'sku'" prop="goods_code" label="商品编码" min-width="150" />
                <el-table-column v-if="activeTab === 'sku'" prop="goods_desc" label="商品描述" min-width="170" show-overflow-tooltip />
                <el-table-column v-if="activeTab === 'order' || activeTab === 'customer'" prop="customer" label="客户" min-width="145" />
                <el-table-column v-if="activeTab !== 'order'" prop="order_count" label="订单数" width="85" align="right" />
                <el-table-column v-if="activeTab !== 'sku'" prop="sku_count" label="SKU数" width="85" align="right" />
                <el-table-column prop="shipped_qty" label="出库数量" width="95" align="right" />
                <el-table-column label="销售收入" width="115" align="right">
                    <template #default="{ row }">{{ Number(row.revenue || 0).toFixed(2) }}</template>
                </el-table-column>
                <el-table-column label="FIFO 成本" width="115" align="right">
                    <template #default="{ row }">{{ Number(row.fifo_cost || 0).toFixed(2) }}</template>
                </el-table-column>
                <el-table-column label="毛利" width="115" align="right">
                    <template #default="{ row }">
                        <span :style="{ color: Number(row.gross_profit || 0) >= 0 ? '#67c23a' : '#f56c6c', fontWeight: 600 }">
                            {{ Number(row.gross_profit || 0).toFixed(2) }}
                        </span>
                    </template>
                </el-table-column>
                <el-table-column label="毛利率" width="100" align="right">
                    <template #default="{ row }">
                        <el-tag :type="Number(row.gross_margin_rate || 0) >= 0 ? 'success' : 'danger'" size="small">
                            {{ Number(row.gross_margin_rate || 0).toFixed(2) }}%
                        </el-tag>
                    </template>
                </el-table-column>
                <el-table-column prop="latest_datetime" label="最近出库时间" width="168" />
            </el-table>

            <ly-table
                v-else
                ref="allocTableRef"
                tableName="profitAllocationTable"
                :apiObj="stockApi.costAllocationList"
                :apiExportObj="stockApi.costAllocationExport"
                :params="filterParams"
                :column="allocationColumns"
                :showSelectable="false"
                :showSequence="true"
                :hideExport="true"
                :hideImport="true"
            >
                <template #unit_cost="scope">{{ Number(scope.row.unit_cost || 0).toFixed(2) }}</template>
                <template #total_cost="scope">{{ Number(scope.row.total_cost || 0).toFixed(2) }}</template>
                <template #sale_unit_price="scope">{{ Number(scope.row.sale_unit_price || 0).toFixed(2) }}</template>
                <template #sale_amount="scope">{{ Number(scope.row.sale_amount || 0).toFixed(2) }}</template>
                <template #gross_profit="scope">
                    <span :style="{ color: Number(scope.row.gross_profit || 0) >= 0 ? '#67c23a' : '#f56c6c', fontWeight: 600 }">
                        {{ Number(scope.row.gross_profit || 0).toFixed(2) }}
                    </span>
                </template>
                <template #gross_margin_rate="scope">
                    {{ Number(scope.row.gross_margin_rate || 0).toFixed(2) }}%
                </template>
            </ly-table>
        </el-card>
    </div>
</template>

<script setup lang="ts" name="profit">
import { computed, nextTick, onMounted, ref } from 'vue'
import lySearchBar from '@/components/lySearchBar.vue'
import type LyTable from '@/components/lyTable/index.vue'
import type { CrudColumn } from '@/types/crud'
import stockApi from '@/views/stock/api'
import outboundApi, { type ProfitGroupItem, type ProfitSummaryMetrics } from './api'

type ProfitTab = 'order' | 'sku' | 'customer' | 'allocation'

const activeTab = ref<ProfitTab>('order')
const summaryLoading = ref(false)
const allocTableRef = ref<InstanceType<typeof LyTable> | null>(null)
const dateRange = ref<[string, string] | undefined>(undefined)

const searchForm = ref({
    dn_code: '',
    goods_code: '',
    customer: '',
    source_code: '',
})

const metrics = ref<ProfitSummaryMetrics>({
    order_count: 0,
    sku_count: 0,
    total_shipped_qty: 0,
    total_revenue: 0,
    total_fifo_cost: 0,
    total_gross_profit: 0,
    gross_margin_rate: 0,
})

const groupItems = ref<ProfitGroupItem[]>([])

const filterParams = computed(() => {
    const params: Record<string, string> = {}
    if (searchForm.value.dn_code) params.dn_code = searchForm.value.dn_code
    if (searchForm.value.goods_code) params.goods_code = searchForm.value.goods_code
    if (searchForm.value.customer) params.customer = searchForm.value.customer
    if (searchForm.value.source_code) params.source_code = searchForm.value.source_code
    if (dateRange.value && dateRange.value.length === 2) {
        params.start_date = dateRange.value[0]
        params.end_date = dateRange.value[1]
    }
    return params
})

const allocationColumns: CrudColumn[] = [
    { label: '发货单号', prop: 'dn_code', minWidth: 160, fixed: 'left' },
    { label: '客户', prop: 'customer', minWidth: 130 },
    { label: '商品编码', prop: 'goods_code', minWidth: 140 },
    { label: '商品描述', prop: 'goods_desc', minWidth: 150 },
    { label: '批次来源', prop: 'source_type_label', width: 95 },
    { label: '来源批次号', prop: 'source_code', minWidth: 155 },
    { label: '消耗数量', prop: 'allocated_qty', width: 90 },
    { label: '批次进货价', prop: 'unit_cost', width: 100 },
    { label: 'FIFO成本', prop: 'total_cost', width: 100 },
    { label: '销售单价', prop: 'sale_unit_price', width: 95 },
    { label: '销售金额', prop: 'sale_amount', width: 100 },
    { label: '毛利', prop: 'gross_profit', width: 95 },
    { label: '毛利率', prop: 'gross_margin_rate', width: 90 },
    { label: '出库时间', prop: 'allocated_datetime', width: 165 },
]

async function fetchSummary() {
    summaryLoading.value = true
    try {
        const groupBy: 'order' | 'sku' | 'customer' =
            activeTab.value === 'allocation' ? 'order' : activeTab.value
        const res = await outboundApi.profitSummary({
            ...filterParams.value,
            group_by: groupBy,
        })
        if (res.code === 2000 && res.data) {
            metrics.value = res.data.summary
            groupItems.value = res.data.items || []
        }
    } finally {
        summaryLoading.value = false
    }
}

function handleSearch() {
    fetchSummary()
    if (activeTab.value === 'allocation') {
        nextTick(() => {
            allocTableRef.value?.reload(filterParams.value)
        })
    }
}

function handleReset() {
    searchForm.value = { dn_code: '', goods_code: '', customer: '', source_code: '' }
    dateRange.value = undefined
    handleSearch()
}

function handleTabChange() {
    if (activeTab.value === 'allocation') {
        nextTick(() => {
            allocTableRef.value?.reload(filterParams.value)
        })
    } else {
        fetchSummary()
    }
}

function handleExportAllocations() {
    stockApi.costAllocationExport(filterParams.value, {})
}

onMounted(() => {
    fetchSummary()
})
</script>

<style lang="scss" scoped>
.kpi-row {
    margin-bottom: 12px;
}

.kpi-card {
    :deep(.el-card__body) {
        padding: 14px 16px;
    }
}

.kpi-label {
    font-size: 12px;
    color: var(--el-text-color-secondary);
    margin-bottom: 6px;
}

.kpi-value {
    font-size: 20px;
    font-weight: 700;
    color: var(--el-text-color-primary);

    &.primary {
        color: var(--el-color-primary);
    }

    &.warning {
        color: var(--el-color-warning);
    }

    &.success {
        color: var(--el-color-success);
    }

    &.danger {
        color: var(--el-color-danger);
    }
}

.kpi-sub {
    font-size: 13px;
    font-weight: 400;
    color: var(--el-text-color-secondary);
}

.tab-toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
    flex-wrap: wrap;
    gap: 8px;
}

.profit-tabs {
    :deep(.el-tabs__header) {
        margin-bottom: 0;
    }
}

.tab-actions {
    display: flex;
    gap: 8px;
}
</style>
