<template>
    <LyDialog
        v-model="visible"
        title="确认分拣完成"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        bodyPadding="16px"
        width="760px"
        @closed="handleDialogClosed"
        @onChangeFullScreen="handleChangeFullScreen"
    >
        <div class="sorted-header">
            <span>ASN单号：<b>{{ asnInfo?.asn_code }}</b></span>
            <span>供应商：<b>{{ asnInfo?.supplier }}</b></span>
            <el-button type="primary" link size="small" @click="fillExpectedQty">全部按应收数量填充</el-button>
        </div>

        <el-table :data="sortedRows" border size="small" style="width: 100%" max-height="360">
            <el-table-column type="index" label="#" width="46" align="center" />
            <el-table-column prop="goods_code" label="商品编码" min-width="150" />
            <el-table-column label="商品主图" width="84" align="center">
                <template #default="{ row }">
                    <ly-image
                        v-if="row.goods_image"
                        :src="row.goods_image"
                        :preview-src-list="[row.goods_image]"
                        fit="cover"
                        preview-teleported
                        hide-on-click-modal
                        style="width: 40px; height: 40px; border-radius: 4px; display: inline-block;"
                    />
                    <span v-else style="color: #909399; font-size: 12px;">暂无</span>
                </template>
            </el-table-column>
            <el-table-column prop="goods_desc" label="商品描述" min-width="160" show-overflow-tooltip />
            <el-table-column prop="goods_qty" label="通知数量" width="100" align="right" />
            <el-table-column label="实际到货数量" width="160" align="center">
                <template #default="{ row }">
                    <el-input-number
                        v-model="row.goods_actual_qty"
                        :min="0"
                        :max="9999999"
                        :precision="0"
                        controls-position="right"
                        size="small"
                        style="width: 130px"
                    />
                </template>
            </el-table-column>
            <el-table-column label="差异(短少/多到)" width="130" align="center">
                <template #default="{ row }">
                    <el-tag v-if="row.goods_actual_qty === row.goods_qty" type="success" size="small">一致</el-tag>
                    <el-tag v-else-if="row.goods_actual_qty < row.goods_qty" type="danger" size="small">
                        短少 {{ row.goods_qty - row.goods_actual_qty }}
                    </el-tag>
                    <el-tag v-else type="warning" size="small">
                        多到 {{ row.goods_actual_qty - row.goods_qty }}
                    </el-tag>
                </template>
            </el-table-column>
        </el-table>

        <template #footer>
            <el-button @click="visible = false" :disabled="loading">取消</el-button>
            <el-button type="primary" @click="handleSubmit" :loading="loading">确认分拣</el-button>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import LyDialog from '@/components/dialog/dialog.vue'
import { useSiteThemeStore } from '@/store/siteTheme'
import api, { type AsnListItem } from '../api'

interface SortedRow {
    goods_code: string
    goods_desc: string
    goods_image?: string
    goods_qty: number
    goods_actual_qty: number
}

const siteThemeStore = useSiteThemeStore()
const emit = defineEmits(['refresh', 'closed'])

const visible = ref(false)
const loading = ref(false)
const isFullScreen = ref(false)
const asnInfo = ref<AsnListItem | null>(null)
const sortedRows = ref<SortedRow[]>([])

const ismobile = computed(() => siteThemeStore.ismobile)

function handleChangeFullScreen(fullscreen: boolean) {
    isFullScreen.value = fullscreen
}

const open = (row: AsnListItem) => {
    asnInfo.value = row
    sortedRows.value = (row.details || []).map((d) => ({
        goods_code: d.goods_code,
        goods_desc: d.goods_desc,
        goods_image: d.goods_image || '',
        goods_qty: d.goods_qty,
        goods_actual_qty: d.goods_qty,
    }))
    visible.value = true
}

const fillExpectedQty = () => {
    sortedRows.value.forEach((r) => {
        r.goods_actual_qty = r.goods_qty
    })
}

const handleSubmit = async () => {
    if (!asnInfo.value) return
    try {
        loading.value = true
        const payload = sortedRows.value.map((r) => ({
            goods_code: r.goods_code,
            goods_actual_qty: Number(r.goods_actual_qty ?? 0),
        }))
        const res = await api.asnSorted(asnInfo.value.id, payload)
        if (res.code === 2000) {
            ElMessage.success(res.msg || '确认分拣完成')
            visible.value = false
            emit('refresh')
        } else {
            ElMessage.error(res.msg || '分拣操作失败')
        }
    } finally {
        loading.value = false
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
.sorted-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
    font-size: 13px;
}
</style>
