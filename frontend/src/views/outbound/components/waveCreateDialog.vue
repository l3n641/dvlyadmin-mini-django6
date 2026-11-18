<template>
    <LyDialog
        v-model="visible"
        title="组建波次拣货单"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        :bodyPadding="10"
        width="880px"
        @closed="handleDialogClosed"
        @onChangeFullScreen="handleChangeFullScreen"
    >
        <el-tabs v-model="activeTab" class="wave-tabs">
            <!-- Tab 1: 手动勾选发货单组波 -->
            <el-tab-pane label="手动勾选发货单组波" name="manual">
                <div class="filter-bar">
                    <el-input
                        v-model.trim="filterForm.keyword"
                        placeholder="搜索发货单号"
                        clearable
                        size="small"
                        style="width: 170px"
                        @keyup.enter="loadCandidates"
                        @clear="loadCandidates"
                    />
                    <el-input
                        v-model.trim="filterForm.customer"
                        placeholder="筛选客户名称"
                        clearable
                        size="small"
                        style="width: 160px"
                        @keyup.enter="loadCandidates"
                        @clear="loadCandidates"
                    />
                    <el-select
                        v-model="filterForm.dn_status"
                        clearable
                        placeholder="全部可组波状态"
                        size="small"
                        style="width: 145px"
                        @change="loadCandidates"
                    >
                        <el-option :value="2" label="新发货单(自动配库)" />
                        <el-option :value="3" label="待拣货(已配库)" />
                    </el-select>
                    <el-button type="primary" plain size="small" icon="Search" @click="loadCandidates">查询</el-button>
                </div>

                <el-table
                    ref="candidateTableRef"
                    v-loading="loadingCandidates"
                    :data="candidateList"
                    border
                    size="small"
                    style="width: 100%"
                    max-height="310"
                    @selection-change="onSelectionChange"
                >
                    <el-table-column type="selection" width="44" align="center" />
                    <el-table-column prop="dn_code" label="发货单号" min-width="155" />
                    <el-table-column label="状态" width="125" align="center">
                        <template #default="{ row }">
                            <el-tag :type="row.dn_status === 3 ? 'warning' : 'primary'" size="small">
                                {{ row.dn_status === 3 ? '待拣货' : '新发货单' }}
                            </el-tag>
                            <el-tag v-if="row.back_order_label" type="danger" effect="plain" size="small" style="margin-left: 4px">
                                欠货
                            </el-tag>
                        </template>
                    </el-table-column>
                    <el-table-column prop="customer" label="客户" min-width="140" show-overflow-tooltip />
                    <el-table-column prop="sku_count" label="SKU种数" width="85" align="center" />
                    <el-table-column prop="total_goods_qty" label="订单总件数" width="95" align="right" />
                    <el-table-column prop="total_weight" label="重量(kg)" width="95" align="right">
                        <template #default="{ row }">
                            {{ Number(row.total_weight || 0).toFixed(2) }}
                        </template>
                    </el-table-column>
                    <el-table-column prop="create_datetime" label="创建时间" width="155" />
                </el-table>

                <div class="manual-footer">
                    <div class="selection-summary">
                        已选 <b>{{ selectedDns.length }}</b> 张发货单，合计 <b>{{ selectedTotalQty }}</b> 件商品
                    </div>
                    <el-input
                        v-model.trim="manualRemark"
                        placeholder="选填：波次备注（如 A区上午第一波）"
                        size="small"
                        clearable
                        style="width: 280px"
                    />
                </div>
            </el-tab-pane>

            <!-- Tab 2: 按策略智能组波 -->
            <el-tab-pane label="按策略智能组波" name="auto">
                <el-alert
                    title="智能组波会自动筛选尚未加入波次的【待拣货】与【新发货单】，将相同库位、相同商品自动聚合成一张波次总拣单。"
                    type="info"
                    :closable="false"
                    show-icon
                    style="margin-bottom: 16px"
                />
                <el-form :model="autoForm" label-width="135px" style="max-width: 560px">
                    <el-form-item label="单波次最大单数">
                        <el-input-number
                            v-model="autoForm.max_orders"
                            :min="1"
                            :max="100"
                            :precision="0"
                            controls-position="right"
                            style="width: 180px"
                        />
                        <span class="form-tip">建议按一辆拣货推车容量设置（如 5 ~ 20 单）</span>
                    </el-form-item>
                    <el-form-item label="订单结构类型">
                        <el-radio-group v-model="autoForm.order_type">
                            <el-radio-button value="all">全部订单</el-radio-button>
                            <el-radio-button value="single_sku">一单一品（爆款快拣）</el-radio-button>
                            <el-radio-button value="multi_sku">一单多品（综合播种）</el-radio-button>
                        </el-radio-group>
                    </el-form-item>
                    <el-form-item label="指定客户">
                        <el-select
                            v-model="autoForm.customer"
                            filterable
                            clearable
                            placeholder="不限客户（留空则合并所有客户）"
                            style="width: 100%"
                        >
                            <el-option
                                v-for="item in customerList"
                                :key="item.id"
                                :label="item.customer_name"
                                :value="item.customer_name"
                            />
                        </el-select>
                    </el-form-item>
                    <el-form-item label="自动释放新发货单">
                        <el-switch v-model="autoForm.include_new_orders" />
                        <span class="form-tip">开启后将自动为【新发货单】匹配库位库存并编入波次</span>
                    </el-form-item>
                    <el-form-item label="波次备注">
                        <el-input
                            v-model.trim="autoForm.remark"
                            placeholder="选填：如 爆款单品波次 / 华南客户专波"
                            clearable
                        />
                    </el-form-item>
                </el-form>
            </el-tab-pane>
        </el-tabs>

        <template #footer>
            <el-button @click="visible = false" :disabled="submitting">取消</el-button>
            <el-button type="primary" :loading="submitting" @click="handleSubmit">
                {{ activeTab === 'manual' ? '确认组建波次' : '一键智能组波' }}
            </el-button>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import LyDialog from '@/components/dialog/dialog.vue'
import { useSiteThemeStore } from '@/store/siteTheme'
import api, {
    type OutboundCustomerOption,
    type WaveCandidateDnItem,
} from '../api'

const siteThemeStore = useSiteThemeStore()
const emit = defineEmits(['refresh', 'closed'])

const visible = ref(false)
const isFullScreen = ref(false)
const activeTab = ref<'manual' | 'auto'>('manual')
const loadingCandidates = ref(false)
const submitting = ref(false)

const candidateList = ref<WaveCandidateDnItem[]>([])
const selectedDns = ref<WaveCandidateDnItem[]>([])
const customerList = ref<OutboundCustomerOption[]>([])
const manualRemark = ref('')

const filterForm = ref<{
    keyword?: string
    customer?: string
    dn_status?: number
}>({})

const autoForm = ref<{
    max_orders: number
    order_type: 'all' | 'single_sku' | 'multi_sku'
    customer: string
    include_new_orders: boolean
    remark: string
}>({
    max_orders: 10,
    order_type: 'all',
    customer: '',
    include_new_orders: true,
    remark: '',
})

const ismobile = computed(() => siteThemeStore.ismobile)

const selectedTotalQty = computed(() =>
    selectedDns.value.reduce((sum, item) => sum + (Number(item.total_goods_qty) || 0), 0)
)

function handleChangeFullScreen(fullscreen: boolean) {
    isFullScreen.value = fullscreen
}

const onSelectionChange = (rows: WaveCandidateDnItem[]) => {
    selectedDns.value = rows
}

const loadCandidates = async () => {
    loadingCandidates.value = true
    try {
        const res = await api.waveCandidates(filterForm.value)
        if (res.code === 2000 && Array.isArray(res.data)) {
            candidateList.value = res.data
        }
    } finally {
        loadingCandidates.value = false
    }
}

const loadCustomers = async () => {
    const res = await api.outboundOptions({ include_drivers: 0, include_goods: 0 })
    if (res.code === 2000 && res.data) {
        customerList.value = res.data.customer_list || []
    }
}

const open = async (defaultTab: 'manual' | 'auto' = 'manual') => {
    activeTab.value = defaultTab
    manualRemark.value = ''
    selectedDns.value = []
    filterForm.value = {}
    visible.value = true
    await Promise.all([loadCandidates(), loadCustomers()])
}

const handleSubmit = async () => {
    if (activeTab.value === 'manual') {
        if (selectedDns.value.length === 0) {
            ElMessage.warning('请至少勾选一张需要加入波次的发货单')
            return
        }
        try {
            submitting.value = true
            const res = await api.waveCreate({
                dn_ids: selectedDns.value.map((d) => d.id),
                remark: manualRemark.value,
            })
            if (res.code === 2000) {
                ElMessage.success(res.msg || '波次创建成功')
                visible.value = false
                emit('refresh', res.data)
            } else {
                ElMessage.error(res.msg || '创建波次失败')
            }
        } finally {
            submitting.value = false
        }
    } else {
        try {
            submitting.value = true
            const res = await api.waveAutoCreate({
                max_orders: autoForm.value.max_orders,
                order_type: autoForm.value.order_type,
                customer: autoForm.value.customer || undefined,
                include_new_orders: autoForm.value.include_new_orders,
                remark: autoForm.value.remark,
            })
            if (res.code === 2000) {
                ElMessage.success(res.msg || '智能组波成功')
                visible.value = false
                emit('refresh', res.data)
            } else {
                ElMessage.error(res.msg || '智能组波失败')
            }
        } finally {
            submitting.value = false
        }
    }
}

const handleDialogClosed = () => {
    emit('closed')
}

defineExpose({
    open,
})
</script>

<style lang="scss" scoped>
.filter-bar {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 10px;
}

.manual-footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 12px;
    padding: 8px 12px;
    background: var(--el-fill-color-light);
    border-radius: 4px;
    font-size: 13px;

    b {
        color: var(--el-color-primary);
    }
}

.form-tip {
    margin-left: 10px;
    font-size: 12px;
    color: var(--el-text-color-secondary);
}
</style>
