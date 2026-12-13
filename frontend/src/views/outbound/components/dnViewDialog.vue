<template>
    <LyDialog
        v-model="visible"
        title="查看和打印发货单"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        :bodyPadding="10"
        width="1040px"
        @closed="handleDialogClosed"
        @onChangeFullScreen="handleChangeFullScreen"
    >
        <div v-loading="loading" class="print-area">
            <div v-if="viewData" class="dn-print-sheet">
                <div class="sheet-header">
                    <div>
                        <div class="sheet-title">发货单 (DN)</div>
                        <div class="sheet-code">单号：{{ viewData.dn.dn_code }}</div>
                    </div>
                    <div style="display: flex; gap: 8px; align-items: center">
                        <el-tag v-if="viewData.dn.back_order_label" type="danger" size="large">欠货单</el-tag>
                        <el-tag :type="statusTag.type" size="large">{{ statusTag.label }}</el-tag>
                    </div>
                </div>

                <el-descriptions :column="2" border size="small" class="info-desc">
                    <el-descriptions-item label="发货方(仓库)">{{ viewData.warehouse_detail.warehouse_name || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="收货方(客户)">{{ viewData.customer_detail.customer_name || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="发货地址">
                        {{ [viewData.warehouse_detail.warehouse_city, viewData.warehouse_detail.warehouse_address].filter(Boolean).join(' ') || '-' }}
                    </el-descriptions-item>
                    <el-descriptions-item label="客户地址">
                        {{ [viewData.customer_detail.customer_city, viewData.customer_detail.customer_address].filter(Boolean).join(' ') || '-' }}
                    </el-descriptions-item>
                    <el-descriptions-item label="仓库电话">{{ viewData.warehouse_detail.warehouse_contact || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="客户电话">{{ viewData.customer_detail.customer_contact || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="总重量(kg)">{{ Number(viewData.dn.total_weight || 0).toFixed(4) }}</el-descriptions-item>
                    <el-descriptions-item label="总体积(m³)">{{ Number(viewData.dn.total_volume || 0).toFixed(4) }}</el-descriptions-item>
                    <el-descriptions-item label="销售总金额">{{ Number(viewData.dn.total_cost || 0).toFixed(2) }}</el-descriptions-item>
                    <el-descriptions-item label="FIFO总成本 / 总毛利">
                        <template v-if="viewData.dn.dn_status >= 5">
                            {{ Number(viewData.dn.total_fifo_cost || 0).toFixed(2) }} /
                            <span :style="{ color: Number(viewData.dn.total_gross_profit || 0) >= 0 ? '#67c23a' : '#f56c6c', fontWeight: 600 }">
                                {{ Number(viewData.dn.total_gross_profit || 0).toFixed(2) }}
                            </span>
                        </template>
                        <span v-else style="color: #909399;">发货后核算</span>
                    </el-descriptions-item>
                    <el-descriptions-item v-if="viewData.dispatch_detail?.driver_name" label="派送司机">
                        {{ viewData.dispatch_detail.driver_name }} {{ viewData.dispatch_detail.contact ? `(${viewData.dispatch_detail.contact})` : '' }}
                    </el-descriptions-item>
                    <el-descriptions-item v-if="viewData.dispatch_detail?.create_datetime" label="发车时间">
                        {{ viewData.dispatch_detail.create_datetime }}
                    </el-descriptions-item>
                    <el-descriptions-item label="创建人">{{ viewData.dn.creater || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="创建时间">{{ viewData.dn.create_datetime || '-' }}</el-descriptions-item>
                </el-descriptions>

                <el-table :data="viewData.dn_detail" border size="small" style="width: 100%; margin-top: 14px">
                    <el-table-column type="index" label="#" width="44" align="center" />
                    <el-table-column prop="goods_code" label="商品编码" min-width="135" />
                    <el-table-column label="商品主图" width="76" align="center">
                        <template #default="{ row }">
                            <ly-image
                                v-if="row.goods_image"
                                :src="row.goods_image"
                                :preview-src-list="[row.goods_image]"
                                fit="cover"
                                preview-teleported
                                hide-on-click-modal
                                style="width: 38px; height: 38px; border-radius: 4px; display: inline-block;"
                            />
                            <span v-else style="color: #909399; font-size: 12px;">暂无</span>
                        </template>
                    </el-table-column>
                    <el-table-column prop="goods_desc" label="商品描述" min-width="140" show-overflow-tooltip />
                    <el-table-column label="销售单价" width="88" align="right">
                        <template #default="{ row }">{{ Number(row.sale_price || 0).toFixed(2) }}</template>
                    </el-table-column>
                    <el-table-column prop="goods_qty" label="订单数量" width="82" align="right" />
                    <el-table-column prop="picked_qty" label="已拣数量" width="82" align="right" />
                    <el-table-column label="销售金额" width="90" align="right">
                        <template #default="{ row }">{{ Number(row.goods_cost || 0).toFixed(2) }}</template>
                    </el-table-column>
                    <el-table-column label="FIFO成本" width="90" align="right">
                        <template #default="{ row }">
                            <span v-if="row.dn_status >= 5">{{ Number(row.fifo_cost || 0).toFixed(2) }}</span>
                            <span v-else style="color: #909399;">-</span>
                        </template>
                    </el-table-column>
                    <el-table-column label="毛利" width="85" align="right">
                        <template #default="{ row }">
                            <span
                                v-if="row.dn_status >= 5"
                                :style="{ color: Number(row.gross_profit || 0) >= 0 ? '#67c23a' : '#f56c6c', fontWeight: 600 }"
                            >
                                {{ Number(row.gross_profit || 0).toFixed(2) }}
                            </span>
                            <span v-else style="color: #909399;">-</span>
                        </template>
                    </el-table-column>
                    <el-table-column prop="intransit_qty" label="在途数量" width="85" align="right" />
                    <el-table-column prop="delivery_actual_qty" label="实到数量" width="85" align="right" />
                    <el-table-column prop="delivery_shortage_qty" label="短少" width="70" align="right" />
                    <el-table-column prop="delivery_more_qty" label="多到" width="70" align="right" />
                    <el-table-column prop="delivery_damage_qty" label="破损" width="70" align="right" />
                    <el-table-column prop="goods_weight" label="重量(kg)" width="90" align="right" />
                    <el-table-column prop="goods_volume" label="体积(m³)" width="90" align="right" />
                </el-table>
            </div>
        </div>

        <template #footer>
            <el-button @click="visible = false">关闭</el-button>
            <el-button type="primary" icon="Printer" @click="handlePrint">打印</el-button>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import LyDialog from '@/components/dialog/dialog.vue'
import { useSiteThemeStore } from '@/store/siteTheme'
import type { Id } from '@/types/api'
import api, { DN_STATUS_MAP, type DnViewPrintData } from '../api'

const siteThemeStore = useSiteThemeStore()
const emit = defineEmits(['closed'])

const visible = ref(false)
const loading = ref(false)
const isFullScreen = ref(false)
const viewData = ref<DnViewPrintData | null>(null)

const ismobile = computed(() => siteThemeStore.ismobile)

const statusTag = computed(() => {
    const status = viewData.value?.dn?.dn_status || 1
    return DN_STATUS_MAP[status] || { label: '未知', type: 'info' as const }
})

function handleChangeFullScreen(fullscreen: boolean) {
    isFullScreen.value = fullscreen
}

const open = async (id: Id) => {
    visible.value = true
    loading.value = true
    viewData.value = null
    try {
        const res = await api.dnViewPrint(id)
        if (res.code === 2000) {
            viewData.value = res.data
        } else {
            ElMessage.error(res.msg || '获取详情失败')
        }
    } finally {
        loading.value = false
    }
}

const handlePrint = () => {
    window.print()
}

const handleDialogClosed = () => {
    emit('closed')
}

defineExpose({
    open,
})
</script>

<style lang="scss" scoped>
.sheet-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
}

.sheet-title {
    font-size: 18px;
    font-weight: 700;
}

.sheet-code {
    font-size: 13px;
    color: var(--el-text-color-secondary);
    margin-top: 2px;
}
</style>
