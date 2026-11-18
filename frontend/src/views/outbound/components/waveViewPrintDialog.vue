<template>
    <LyDialog
        v-model="visible"
        title="查看与打印波次拣货单（总拣单 / 播种分货单）"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        :bodyPadding="10"
        width="940px"
        @closed="handleDialogClosed"
        @onChangeFullScreen="handleChangeFullScreen"
    >
        <div v-loading="loading" class="print-area">
            <div v-if="detailData" class="wave-print-sheet">
                <div class="sheet-header">
                    <div>
                        <div class="sheet-title">波次拣货单 (Wave Picking Sheet)</div>
                        <div class="sheet-code">
                            波次号：<b>{{ detailData.wave.wave_code }}</b>
                            &nbsp;&nbsp;|&nbsp;&nbsp;
                            订单数：<b>{{ detailData.wave.dn_count }}</b> 单
                            &nbsp;&nbsp;|&nbsp;&nbsp;
                            SKU种数：<b>{{ detailData.wave.sku_count }}</b> 种
                            &nbsp;&nbsp;|&nbsp;&nbsp;
                            总应拣：<b>{{ detailData.wave.total_pick_qty }}</b> 件
                        </div>
                    </div>
                    <el-tag :type="statusTag.type" size="large">{{ statusTag.label }}</el-tag>
                </div>

                <el-descriptions :column="3" border size="small" style="margin-bottom: 12px">
                    <el-descriptions-item label="发货仓库">{{ detailData.warehouse_detail.warehouse_name || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="关联客户">{{ detailData.wave.customer_summary || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="创建人 / 时间">
                        {{ detailData.wave.creater || '-' }} / {{ detailData.wave.create_datetime || '-' }}
                    </el-descriptions-item>
                    <el-descriptions-item label="关联发货单" :span="2">
                        <div style="display: flex; flex-wrap: wrap; gap: 4px">
                            <el-tag
                                v-for="code in (detailData.wave.dn_codes_summary || '').split(',').filter(Boolean)"
                                :key="code"
                                size="small"
                                effect="plain"
                            >
                                {{ code }}
                            </el-tag>
                        </div>
                    </el-descriptions-item>
                    <el-descriptions-item label="备注">{{ detailData.wave.remark || '-' }}</el-descriptions-item>
                </el-descriptions>

                <el-tabs v-model="activeView">
                    <!-- 视图 1：按库位+商品汇总总拣单 -->
                    <el-tab-pane label="① 库位汇总总拣单（按库位路径排序）" name="summary">
                        <el-table :data="detailData.summary_list" border size="small" style="width: 100%">
                            <el-table-column type="index" label="#" width="44" align="center" />
                            <el-table-column prop="bin_name" label="库位名称" width="130" align="center">
                                <template #default="{ row }">
                                    <el-tag type="primary" effect="plain" size="small">{{ row.bin_name }}</el-tag>
                                </template>
                            </el-table-column>
                            <el-table-column prop="goods_code" label="商品编码" width="145" />
                            <el-table-column label="主图" width="70" align="center">
                                <template #default="{ row }">
                                    <ly-image
                                        v-if="row.goods_image"
                                        :src="row.goods_image"
                                        :preview-src-list="[row.goods_image]"
                                        fit="cover"
                                        preview-teleported
                                        hide-on-click-modal
                                        style="width: 36px; height: 36px; border-radius: 4px; display: inline-block;"
                                    />
                                    <span v-else style="color: #909399; font-size: 12px;">-</span>
                                </template>
                            </el-table-column>
                            <el-table-column prop="goods_desc" label="商品描述" min-width="140" show-overflow-tooltip />
                            <el-table-column prop="total_pick_qty" label="汇总应拣数" width="100" align="right">
                                <template #default="{ row }">
                                    <b style="color: var(--el-color-primary); font-size: 14px">{{ row.total_pick_qty }}</b>
                                </template>
                            </el-table-column>
                            <el-table-column label="汇总已拣数" width="100" align="right">
                                <template #default="{ row }">
                                    <span v-if="row.picking_status === 1 || row.total_picked_qty > 0">{{ row.total_picked_qty }}</span>
                                    <span v-else style="color: #909399;">______</span>
                                </template>
                            </el-table-column>
                            <el-table-column label="分播订单分布（单号:数量）" min-width="230">
                                <template #default="{ row }">
                                    <div style="display: flex; flex-wrap: wrap; gap: 4px">
                                        <el-tag
                                            v-for="alloc in row.allocations"
                                            :key="alloc.id"
                                            size="small"
                                            type="info"
                                            effect="plain"
                                        >
                                            {{ alloc.dn_code }}: <b>{{ alloc.pick_qty }}</b>
                                        </el-tag>
                                    </div>
                                </template>
                            </el-table-column>
                        </el-table>
                    </el-tab-pane>

                    <!-- 视图 2：按订单分组播种分货单 -->
                    <el-tab-pane label="② 订单播种分货单（按客户订单分箱）" name="seeding">
                        <div
                            v-for="(order, idx) in detailData.seeding_list"
                            :key="order.dn_code"
                            class="seeding-card"
                        >
                            <div class="seeding-card-header">
                                <span>
                                    <b>#{{ idx + 1 }} 播种箱位</b>
                                    &nbsp;&nbsp;|&nbsp;&nbsp;
                                    发货单号：<b>{{ order.dn_code }}</b>
                                    &nbsp;&nbsp;|&nbsp;&nbsp;
                                    客户：<b>{{ order.customer }}</b>
                                </span>
                                <span>
                                    应分播合计：<b>{{ order.total_pick_qty }}</b> 件
                                    <template v-if="order.total_picked_qty > 0">
                                        （已拣：<b>{{ order.total_picked_qty }}</b> 件）
                                    </template>
                                </span>
                            </div>
                            <el-table :data="order.items" border size="small" style="width: 100%">
                                <el-table-column type="index" label="#" width="44" align="center" />
                                <el-table-column prop="goods_code" label="商品编码" width="150" />
                                <el-table-column prop="goods_desc" label="商品描述" min-width="160" show-overflow-tooltip />
                                <el-table-column prop="bin_name" label="来源库位" width="130" align="center" />
                                <el-table-column prop="pick_qty" label="应分播数量" width="110" align="right" />
                                <el-table-column label="实分播数量" width="110" align="right">
                                    <template #default="{ row }">
                                        <span v-if="row.picking_status === 1 || row.picked_qty > 0">{{ row.picked_qty }}</span>
                                        <span v-else style="color: #909399;">______</span>
                                    </template>
                                </el-table-column>
                                <el-table-column label="状态" width="95" align="center">
                                    <template #default="{ row }">
                                        <el-tag :type="row.picking_status === 1 ? 'success' : 'warning'" size="small">
                                            {{ row.picking_status === 1 ? '已拣货' : '待拣货' }}
                                        </el-tag>
                                    </template>
                                </el-table-column>
                            </el-table>
                        </div>
                    </el-tab-pane>
                </el-tabs>
            </div>
        </div>

        <template #footer>
            <el-button @click="visible = false">关闭</el-button>
            <el-button type="primary" icon="Printer" @click="handlePrint">打印当前单据</el-button>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import LyDialog from '@/components/dialog/dialog.vue'
import { useSiteThemeStore } from '@/store/siteTheme'
import type { Id } from '@/types/api'
import api, { WAVE_STATUS_MAP, type WaveViewDetailData } from '../api'

const siteThemeStore = useSiteThemeStore()
const emit = defineEmits(['closed'])

const visible = ref(false)
const loading = ref(false)
const isFullScreen = ref(false)
const activeView = ref<'summary' | 'seeding'>('summary')
const detailData = ref<WaveViewDetailData | null>(null)

const ismobile = computed(() => siteThemeStore.ismobile)

const statusTag = computed(() => {
    const status = detailData.value?.wave?.wave_status || 1
    return WAVE_STATUS_MAP[status] || { label: '未知', type: 'info' as const }
})

function handleChangeFullScreen(fullscreen: boolean) {
    isFullScreen.value = fullscreen
}

const open = async (id: Id, defaultView: 'summary' | 'seeding' = 'summary') => {
    activeView.value = defaultView
    visible.value = true
    loading.value = true
    detailData.value = null
    try {
        const res = await api.waveViewDetail(id)
        if (res.code === 2000) {
            detailData.value = res.data
        } else {
            ElMessage.error(res.msg || '获取波次详情失败')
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
    margin-top: 4px;
}

.seeding-card {
    margin-bottom: 14px;
    padding: 10px 12px;
    border: 1px solid var(--el-border-color-light);
    border-radius: 6px;
    background: var(--el-fill-color-blank);
}

.seeding-card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
    font-size: 13px;

    b {
        color: var(--el-color-primary);
    }
}
</style>
