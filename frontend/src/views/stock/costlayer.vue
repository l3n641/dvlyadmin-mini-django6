<template>
    <div class="lycontainer">
        <el-row :gutter="14" class="kpi-row">
            <el-col :xs="12" :sm="6">
                <el-card shadow="hover" class="kpi-card">
                    <div class="kpi-label">结存批次数 / 总批次数</div>
                    <div class="kpi-value">
                        {{ summary.active_batch_count }}
                        <span class="kpi-sub">/ {{ summary.total_batch_count }}</span>
                    </div>
                </el-card>
            </el-col>
            <el-col :xs="12" :sm="6">
                <el-card shadow="hover" class="kpi-card">
                    <div class="kpi-label">累计入库数量</div>
                    <div class="kpi-value">{{ summary.total_in_qty }}</div>
                </el-card>
            </el-col>
            <el-col :xs="12" :sm="6">
                <el-card shadow="hover" class="kpi-card">
                    <div class="kpi-label">当前结存总数量</div>
                    <div class="kpi-value primary">{{ summary.total_remaining_qty }}</div>
                </el-card>
            </el-col>
            <el-col :xs="12" :sm="6">
                <el-card shadow="hover" class="kpi-card">
                    <div class="kpi-label">结存库存总价值</div>
                    <div class="kpi-value success">{{ Number(summary.total_remaining_value || 0).toFixed(2) }}</div>
                </el-card>
            </el-col>
        </el-row>

        <el-card class="tableSelect" shadow="hover">
            <lySearchBar :model="searchForm" @search="handleSearch" @reset="handleReset">
                <el-form-item label="商品编码">
                    <el-input
                        v-model.trim="searchForm.goods_code"
                        placeholder="请输入商品编码"
                        clearable
                        style="width: 155px"
                        @keyup.enter="handleSearch"
                    />
                </el-form-item>
                <el-form-item label="来源类型">
                    <el-select
                        v-model="searchForm.source_type"
                        placeholder="全部来源"
                        clearable
                        style="width: 130px"
                        @change="handleSearch"
                    >
                        <el-option value="ASN" label="采购入库" />
                        <el-option value="OPENING" label="期初库存" />
                        <el-option value="ADJUST_IN" label="盘盈入库" />
                        <el-option value="RETURN" label="退货入库" />
                    </el-select>
                </el-form-item>
                <el-form-item label="来源单号">
                    <el-input
                        v-model.trim="searchForm.source_code"
                        placeholder="ASN单号 / 期初号"
                        clearable
                        style="width: 165px"
                        @keyup.enter="handleSearch"
                    />
                </el-form-item>
                <el-form-item label="供应商">
                    <el-input
                        v-model.trim="searchForm.supplier"
                        placeholder="请输入供应商"
                        clearable
                        style="width: 150px"
                        @keyup.enter="handleSearch"
                    />
                </el-form-item>
                <el-form-item label="仅看有余量">
                    <el-switch v-model="searchForm.only_remaining" @change="handleSearch" />
                </el-form-item>
            </lySearchBar>
        </el-card>

        <el-card class="lytable" shadow="hover">
            <ly-table
                ref="tableref"
                tableName="stockCostLayerTable"
                :apiObj="api.costLayerList"
                :apiExportObj="api.costLayerExport"
                :params="queryParams"
                :column="columns"
                :showSelectable="false"
                :showSequence="true"
                :hideExport="!hasBtnPermission('Export')"
                :hideImport="true"
            >
                <template #topbar>
                    <el-button
                        type="primary"
                        icon="Refresh"
                        :loading="initializing"
                        @click="handleInitOpening"
                        v-auth="'InitOpening'"
                    >
                        初始化期初批次
                    </el-button>
                </template>
                <template #source_type="scope">
                    <el-tag :type="getSourceTagType(scope.row.source_type)" size="small">
                        {{ scope.row.source_type_label || scope.row.source_type }}
                    </el-tag>
                </template>
                <template #unit_cost="scope">
                    {{ Number(scope.row.unit_cost || 0).toFixed(2) }}
                </template>
                <template #remaining_qty="scope">
                    <el-tag :type="scope.row.remaining_qty > 0 ? 'success' : 'info'" size="small">
                        {{ scope.row.remaining_qty }}
                    </el-tag>
                </template>
                <template #remaining_value="scope">
                    {{ Number(scope.row.remaining_value || 0).toFixed(2) }}
                </template>
                <el-table-column label="操作" fixed="right" width="110" align="center">
                    <template #default="{ row }">
                        <span
                            class="table-operate-btn"
                            @click="openAllocations(row)"
                            v-auth="'ViewAllocation'"
                        >
                            消耗明细
                        </span>
                    </template>
                </el-table-column>
            </ly-table>
        </el-card>

        <el-drawer
            v-model="allocDrawerVisible"
            :title="`批次出库分摊明细 - ${activeLayer?.goods_code || ''} (${activeLayer?.source_code || ''})`"
            size="780px"
            destroy-on-close
        >
            <div v-if="activeLayer" class="drawer-meta">
                <span>单位进货成本：<b>{{ Number(activeLayer.unit_cost || 0).toFixed(2) }}</b></span>
                <span>入库数：<b>{{ activeLayer.in_qty }}</b></span>
                <span>已消耗：<b>{{ activeLayer.consumed_qty }}</b></span>
                <span>剩余数：<b>{{ activeLayer.remaining_qty }}</b></span>
            </div>
            <el-table :data="allocList" v-loading="allocLoading" border size="small" style="width: 100%">
                <el-table-column type="index" label="#" width="46" align="center" />
                <el-table-column prop="dn_code" label="发货单号" min-width="150" />
                <el-table-column prop="customer" label="客户" min-width="120" show-overflow-tooltip />
                <el-table-column prop="allocated_qty" label="消耗数量" width="90" align="right" />
                <el-table-column label="FIFO成本" width="95" align="right">
                    <template #default="{ row }">{{ Number(row.total_cost || 0).toFixed(2) }}</template>
                </el-table-column>
                <el-table-column label="销售单价" width="90" align="right">
                    <template #default="{ row }">{{ Number(row.sale_unit_price || 0).toFixed(2) }}</template>
                </el-table-column>
                <el-table-column label="销售金额" width="95" align="right">
                    <template #default="{ row }">{{ Number(row.sale_amount || 0).toFixed(2) }}</template>
                </el-table-column>
                <el-table-column label="毛利" width="90" align="right">
                    <template #default="{ row }">
                        <span :style="{ color: Number(row.gross_profit) >= 0 ? '#67c23a' : '#f56c6c', fontWeight: 600 }">
                            {{ Number(row.gross_profit || 0).toFixed(2) }}
                        </span>
                    </template>
                </el-table-column>
                <el-table-column prop="allocated_datetime" label="出库时间" width="160" />
            </el-table>
        </el-drawer>
    </div>
</template>

<script setup lang="ts" name="costlayer">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import lySearchBar from '@/components/lySearchBar.vue'
import type LyTable from '@/components/lyTable/index.vue'
import type { CrudColumn } from '@/types/crud'
import { useUserState } from '@/store/userState'
import api, {
    type StockCostAllocationItem,
    type StockCostLayerItem,
    type StockCostLayerSummary,
} from './api'

const route = useRoute()
const userState = useUserState()
const hasBtnPermission = (btnCode: string) => userState.hasButtonPermission(route.name as string, btnCode)

const tableref = ref<InstanceType<typeof LyTable> | null>(null)
const initializing = ref(false)
const allocDrawerVisible = ref(false)
const allocLoading = ref(false)
const activeLayer = ref<StockCostLayerItem | null>(null)
const allocList = ref<StockCostAllocationItem[]>([])

const summary = ref<StockCostLayerSummary>({
    total_batch_count: 0,
    active_batch_count: 0,
    total_in_qty: 0,
    total_remaining_qty: 0,
    total_remaining_value: 0,
})

const searchForm = ref<{
    goods_code: string
    source_type: string
    source_code: string
    supplier: string
    only_remaining: boolean
}>({
    goods_code: '',
    source_type: '',
    source_code: '',
    supplier: '',
    only_remaining: false,
})

const queryParams = computed(() => {
    const params: Record<string, unknown> = {}
    if (searchForm.value.goods_code) params.goods_code = searchForm.value.goods_code
    if (searchForm.value.source_type) params.source_type = searchForm.value.source_type
    if (searchForm.value.source_code) params.source_code = searchForm.value.source_code
    if (searchForm.value.supplier) params.supplier = searchForm.value.supplier
    if (searchForm.value.only_remaining) params.only_remaining = true
    return params
})

const columns: CrudColumn[] = [
    { label: '商品编码', prop: 'goods_code', minWidth: 145, fixed: 'left' },
    { label: '商品描述', prop: 'goods_desc', minWidth: 160 },
    { label: '来源类型', prop: 'source_type', width: 105 },
    { label: '来源单号', prop: 'source_code', minWidth: 165 },
    { label: '供应商', prop: 'supplier', minWidth: 135 },
    { label: '单位进货成本', prop: 'unit_cost', width: 115 },
    { label: '入库数量', prop: 'in_qty', width: 95 },
    { label: '已消耗数', prop: 'consumed_qty', width: 95 },
    { label: '剩余库存数', prop: 'remaining_qty', width: 105 },
    { label: '结存价值', prop: 'remaining_value', width: 110 },
    { label: '入库时间', prop: 'in_datetime', width: 168 },
    { label: '操作人', prop: 'creater', width: 100 },
    { label: '备注', prop: 'remark', minWidth: 160 },
]

function getSourceTagType(sourceType: string): 'success' | 'warning' | 'info' | 'primary' {
    if (sourceType === 'ASN') return 'primary'
    if (sourceType === 'OPENING') return 'warning'
    if (sourceType === 'RETURN') return 'success'
    return 'info'
}

async function fetchSummary() {
    const res = await api.costLayerSummary(queryParams.value)
    if (res.code === 2000 && res.data) {
        summary.value = res.data
    }
}

function handleSearch() {
    tableref.value?.reload(queryParams.value)
    fetchSummary()
}

function handleReset() {
    searchForm.value = {
        goods_code: '',
        source_type: '',
        source_code: '',
        supplier: '',
        only_remaining: false,
    }
    tableref.value?.reload({})
    fetchSummary()
}

async function handleInitOpening() {
    try {
        await ElMessageBox.confirm(
            '将对比当前在库良品库存与已有成本批次余量，对未建批次的存量自动补建期初批次（幂等操作，不会重复创建），是否继续？',
            '初始化期初批次',
            { type: 'info' }
        )
    } catch {
        return
    }
    initializing.value = true
    try {
        const res = await api.costLayerInitOpening()
        if (res.code === 2000 && res.data) {
            ElMessage.success(
                `初始化完成：新建 ${res.data.created_layers} 个期初批次（合计 ${res.data.total_qty} 件）`
            )
            handleSearch()
        } else {
            ElMessage.error(res.msg || '初始化失败')
        }
    } finally {
        initializing.value = false
    }
}

async function openAllocations(row: StockCostLayerItem) {
    activeLayer.value = row
    allocDrawerVisible.value = true
    allocLoading.value = true
    allocList.value = []
    try {
        const res = await api.costAllocationList({ cost_layer: row.id, page: 1, limit: 100 })
        if (res.code === 2000 && res.data) {
            allocList.value = res.data.data || []
        }
    } finally {
        allocLoading.value = false
    }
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
    font-size: 22px;
    font-weight: 700;
    color: var(--el-text-color-primary);

    &.primary {
        color: var(--el-color-primary);
    }

    &.success {
        color: var(--el-color-success);
    }
}

.kpi-sub {
    font-size: 14px;
    font-weight: 400;
    color: var(--el-text-color-secondary);
}

.drawer-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 18px;
    margin-bottom: 12px;
    padding: 10px 14px;
    background: var(--el-fill-color-light);
    border-radius: 4px;
    font-size: 13px;

    b {
        color: var(--el-color-primary);
    }
}
</style>
