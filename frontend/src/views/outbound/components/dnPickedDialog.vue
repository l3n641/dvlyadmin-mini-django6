<template>
    <LyDialog
        v-model="visible"
        title="确认拣货完成"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        :bodyPadding="10"
        width="780px"
        @closed="handleDialogClosed"
        @onChangeFullScreen="handleChangeFullScreen"
    >
        <div v-loading="loadingData">
            <div class="picked-header">
                <span>发货单号：<b>{{ dnInfo?.dn_code }}</b></span>
                <span>客户：<b>{{ dnInfo?.customer }}</b></span>
                <el-button type="primary" link size="small" @click="fillExpectedQty">全部按待拣数量填充</el-button>
            </div>

            <el-table :data="pickingRows" border size="small" style="width: 100%" max-height="360">
                <el-table-column type="index" label="#" width="46" align="center" />
                <el-table-column prop="bin_name" label="拣货库位" width="130" align="center">
                    <template #default="{ row }">
                        <el-tag type="primary" effect="plain" size="small">{{ row.bin_name }}</el-tag>
                    </template>
                </el-table-column>
                <el-table-column prop="goods_code" label="商品编码" min-width="140" />
                <el-table-column prop="goods_desc" label="商品描述" min-width="150" show-overflow-tooltip />
                <el-table-column prop="pick_qty" label="待拣货数量" width="105" align="right" />
                <el-table-column label="实际拣货数量" width="160" align="center">
                    <template #default="{ row }">
                        <el-input-number
                            v-model="row.picked_qty"
                            :min="0"
                            :max="row.pick_qty"
                            :precision="0"
                            controls-position="right"
                            size="small"
                            style="width: 130px"
                        />
                    </template>
                </el-table-column>
                <el-table-column label="状态" width="110" align="center">
                    <template #default="{ row }">
                        <el-tag v-if="row.picked_qty === row.pick_qty" type="success" size="small">全额拣出</el-tag>
                        <el-tag v-else-if="row.picked_qty > 0" type="warning" size="small">
                            少拣 {{ row.pick_qty - row.picked_qty }}
                        </el-tag>
                        <el-tag v-else type="info" size="small">未拣货</el-tag>
                    </template>
                </el-table-column>
            </el-table>
        </div>

        <template #footer>
            <el-button @click="visible = false" :disabled="submitting">取消</el-button>
            <el-button type="primary" @click="handleSubmit" :loading="submitting" :disabled="pickingRows.length === 0">
                确认拣货完成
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
import api, { type DnListItem } from '../api'

interface PickRow {
    id: Id
    t_code: string
    bin_name: string
    goods_code: string
    goods_desc: string
    pick_qty: number
    picked_qty: number
}

const siteThemeStore = useSiteThemeStore()
const emit = defineEmits(['refresh', 'closed'])

const visible = ref(false)
const loadingData = ref(false)
const submitting = ref(false)
const isFullScreen = ref(false)
const dnInfo = ref<DnListItem | null>(null)
const pickingRows = ref<PickRow[]>([])

const ismobile = computed(() => siteThemeStore.ismobile)

function handleChangeFullScreen(fullscreen: boolean) {
    isFullScreen.value = fullscreen
}

const open = async (row: DnListItem) => {
    dnInfo.value = row
    visible.value = true
    loadingData.value = true
    pickingRows.value = []
    try {
        const res = await api.dnPickingList(row.id)
        if (res.code === 2000 && res.data) {
            pickingRows.value = (res.data.picking_list || [])
                .filter((p) => p.picking_status === 0)
                .map((p) => ({
                    id: p.id,
                    t_code: p.t_code || '',
                    bin_name: p.bin_name,
                    goods_code: p.goods_code,
                    goods_desc: p.goods_desc || '',
                    pick_qty: p.pick_qty,
                    picked_qty: p.pick_qty,
                }))
        } else {
            ElMessage.error(res.msg || '获取拣货单明细失败')
        }
    } finally {
        loadingData.value = false
    }
}

const fillExpectedQty = () => {
    pickingRows.value.forEach((r) => {
        r.picked_qty = r.pick_qty
    })
}

const handleSubmit = async () => {
    if (!dnInfo.value) return
    for (const r of pickingRows.value) {
        if (r.picked_qty < 0 || r.picked_qty > r.pick_qty) {
            ElMessage.warning(`库位 ${r.bin_name} 商品 ${r.goods_code} 的拣货数量需在 0 ~ ${r.pick_qty} 之间`)
            return
        }
    }
    try {
        submitting.value = true
        const payload = pickingRows.value.map((r) => ({
            id: r.id,
            t_code: r.t_code,
            bin_name: r.bin_name,
            goods_code: r.goods_code,
            picked_qty: Number(r.picked_qty ?? 0),
        }))
        const res = await api.dnPicked(dnInfo.value.id, payload)
        if (res.code === 2000) {
            ElMessage.success(res.msg || '确认拣货完成')
            visible.value = false
            emit('refresh')
        } else {
            ElMessage.error(res.msg || '拣货确认失败')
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
.picked-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
    font-size: 13px;
}
</style>
