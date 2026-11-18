<template>
    <LyDialog
        v-model="visible"
        title="确认波次拣货完成（汇总总拣 + 自动分播）"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        :bodyPadding="10"
        width="920px"
        @closed="handleDialogClosed"
        @onChangeFullScreen="handleChangeFullScreen"
    >
        <div v-loading="loadingData">
            <div class="confirm-header">
                <div>
                    <span>波次单号：<b>{{ waveInfo?.wave_code }}</b></span>
                    &nbsp;&nbsp;|&nbsp;&nbsp;
                    <span>关联订单：<b>{{ waveInfo?.dn_count }}</b> 单</span>
                    &nbsp;&nbsp;|&nbsp;&nbsp;
                    <span>总待拣：<b>{{ waveInfo?.total_pick_qty }}</b> 件</span>
                </div>
                <el-button type="primary" link size="small" @click="fillAllExpected">
                    全部按汇总待拣数量填充
                </el-button>
            </div>

            <el-alert
                title="提示：修改【汇总实拣数量】会自动按订单顺序分摊到各发货单；您也可以点击行首展开箭头 ▶ 手动微调每张发货单的分播数量。"
                type="info"
                :closable="false"
                show-icon
                style="margin-bottom: 10px"
            />

            <el-table
                :data="summaryRows"
                border
                size="small"
                row-key="rowKey"
                style="width: 100%"
                max-height="380"
            >
                <el-table-column type="expand" width="44">
                    <template #default="{ row }">
                        <div class="alloc-expand-box">
                            <div class="alloc-title">该库位商品对应的发货单分播明细：</div>
                            <el-table :data="row.allocations" border size="small" style="width: 100%">
                                <el-table-column prop="dn_code" label="发货单号" min-width="150" />
                                <el-table-column prop="customer" label="客户" min-width="140" />
                                <el-table-column prop="pick_qty" label="订单待拣数" width="110" align="right" />
                                <el-table-column label="分播实拣数" width="160" align="center">
                                    <template #default="{ row: alloc }">
                                        <el-input-number
                                            v-model="alloc.picked_qty"
                                            :min="0"
                                            :max="alloc.pick_qty"
                                            :precision="0"
                                            controls-position="right"
                                            size="small"
                                            style="width: 125px"
                                            @change="onAllocQtyChange(row)"
                                        />
                                    </template>
                                </el-table-column>
                                <el-table-column label="分播状态" width="110" align="center">
                                    <template #default="{ row: alloc }">
                                        <el-tag v-if="alloc.picked_qty === alloc.pick_qty" type="success" size="small">全额分播</el-tag>
                                        <el-tag v-else-if="alloc.picked_qty > 0" type="warning" size="small">
                                            少拣 {{ alloc.pick_qty - alloc.picked_qty }}
                                        </el-tag>
                                        <el-tag v-else type="info" size="small">未分播</el-tag>
                                    </template>
                                </el-table-column>
                            </el-table>
                        </div>
                    </template>
                </el-table-column>
                <el-table-column type="index" label="#" width="44" align="center" />
                <el-table-column prop="bin_name" label="拣货库位" width="125" align="center">
                    <template #default="{ row }">
                        <el-tag type="primary" effect="plain" size="small">{{ row.bin_name }}</el-tag>
                    </template>
                </el-table-column>
                <el-table-column prop="goods_code" label="商品编码" width="145" />
                <el-table-column prop="goods_desc" label="商品描述" min-width="140" show-overflow-tooltip />
                <el-table-column label="关联单数" width="85" align="center">
                    <template #default="{ row }">
                        <el-tag type="info" size="small">{{ row.allocations.length }} 单</el-tag>
                    </template>
                </el-table-column>
                <el-table-column prop="total_pick_qty" label="汇总待拣数" width="100" align="right">
                    <template #default="{ row }">
                        <b>{{ row.total_pick_qty }}</b>
                    </template>
                </el-table-column>
                <el-table-column label="汇总实拣数量" width="155" align="center">
                    <template #default="{ row }">
                        <el-input-number
                            v-model="row.picked_qty"
                            :min="0"
                            :max="row.total_pick_qty"
                            :precision="0"
                            controls-position="right"
                            size="small"
                            style="width: 128px"
                            @change="onSummaryQtyChange(row)"
                        />
                    </template>
                </el-table-column>
                <el-table-column label="状态" width="105" align="center">
                    <template #default="{ row }">
                        <el-tag v-if="row.picked_qty === row.total_pick_qty" type="success" size="small">全额拣出</el-tag>
                        <el-tag v-else-if="row.picked_qty > 0" type="warning" size="small">
                            少拣 {{ row.total_pick_qty - row.picked_qty }}
                        </el-tag>
                        <el-tag v-else type="info" size="small">未拣货</el-tag>
                    </template>
                </el-table-column>
            </el-table>
        </div>

        <template #footer>
            <el-button @click="visible = false" :disabled="submitting">取消</el-button>
            <el-button
                type="primary"
                :loading="submitting"
                :disabled="summaryRows.length === 0"
                @click="handleSubmit"
            >
                确认波次拣货完成
            </el-button>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import LyDialog from '@/components/dialog/dialog.vue'
import { useSiteThemeStore } from '@/store/siteTheme'
import type { Id } from '@/types/api'
import api, { type WavePickItem, type WaveSummaryAllocationItem } from '../api'

interface EditableSummaryRow {
    rowKey: string
    bin_name: string
    goods_code: string
    goods_desc: string
    total_pick_qty: number
    picked_qty: number
    allocations: WaveSummaryAllocationItem[]
}

const siteThemeStore = useSiteThemeStore()
const emit = defineEmits(['refresh', 'closed'])

const visible = ref(false)
const loadingData = ref(false)
const submitting = ref(false)
const isFullScreen = ref(false)
const waveInfo = ref<WavePickItem | null>(null)
const summaryRows = ref<EditableSummaryRow[]>([])

const ismobile = computed(() => siteThemeStore.ismobile)

function handleChangeFullScreen(fullscreen: boolean) {
    isFullScreen.value = fullscreen
}

const open = async (row: WavePickItem) => {
    waveInfo.value = row
    visible.value = true
    loadingData.value = true
    summaryRows.value = []
    try {
        const res = await api.waveViewDetail(row.id)
        if (res.code === 2000 && res.data) {
            waveInfo.value = res.data.wave
            summaryRows.value = (res.data.summary_list || [])
                .filter((s) => s.picking_status === 0)
                .map((s) => ({
                    rowKey: `${s.bin_name}__${s.goods_code}`,
                    bin_name: s.bin_name,
                    goods_code: s.goods_code,
                    goods_desc: s.goods_desc || '',
                    total_pick_qty: s.total_pick_qty,
                    picked_qty: s.total_pick_qty,
                    allocations: (s.allocations || [])
                        .filter((a) => a.picking_status === 0)
                        .map((a) => ({
                            ...a,
                            picked_qty: a.pick_qty,
                        })),
                }))
        } else {
            ElMessage.error(res.msg || '获取波次拣货明细失败')
        }
    } finally {
        loadingData.value = false
    }
}

const onSummaryQtyChange = (row: EditableSummaryRow) => {
    let rem = Number(row.picked_qty || 0)
    for (const alloc of row.allocations) {
        const take = Math.min(rem, alloc.pick_qty)
        alloc.picked_qty = take
        rem -= take
    }
}

const onAllocQtyChange = (row: EditableSummaryRow) => {
    row.picked_qty = row.allocations.reduce((sum, a) => sum + (Number(a.picked_qty) || 0), 0)
}

const fillAllExpected = () => {
    summaryRows.value.forEach((row) => {
        row.picked_qty = row.total_pick_qty
        row.allocations.forEach((a) => {
            a.picked_qty = a.pick_qty
        })
    })
}

const handleSubmit = async () => {
    if (!waveInfo.value) return
    const pickingData: Array<{ id: Id; picked_qty: number }> = []
    const summaryData: Array<{ bin_name: string; goods_code: string; picked_qty: number }> = []

    for (const row of summaryRows.value) {
        if (row.picked_qty < 0 || row.picked_qty > row.total_pick_qty) {
            ElMessage.warning(`库位 ${row.bin_name} 商品 ${row.goods_code} 的实拣数量需在 0 ~ ${row.total_pick_qty} 之间`)
            return
        }
        summaryData.push({
            bin_name: row.bin_name,
            goods_code: row.goods_code,
            picked_qty: Number(row.picked_qty ?? 0),
        })
        for (const alloc of row.allocations) {
            pickingData.push({
                id: alloc.id,
                picked_qty: Number(alloc.picked_qty ?? 0),
            })
        }
    }

    try {
        submitting.value = true
        const res = await api.waveConfirmPick(waveInfo.value.id, {
            summaryData,
            pickingData,
        })
        if (res.code === 2000) {
            ElMessage.success(res.msg || '波次确认拣货完成')
            visible.value = false
            emit('refresh')
        } else {
            ElMessage.error(res.msg || '波次确认拣货失败')
        }
    } finally {
        submitting.value = false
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
.confirm-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
    font-size: 13px;

    b {
        color: var(--el-color-primary);
    }
}

.alloc-expand-box {
    padding: 10px 20px;
    background: var(--el-fill-color-lighter);
}

.alloc-title {
    font-size: 12px;
    font-weight: 600;
    margin-bottom: 6px;
    color: var(--el-text-color-regular);
}
</style>
