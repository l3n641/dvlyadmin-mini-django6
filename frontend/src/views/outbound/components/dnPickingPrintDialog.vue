<template>
    <LyDialog
        v-model="visible"
        title="打印拣货单"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        :bodyPadding="10"
        width="820px"
        @closed="handleDialogClosed"
        @onChangeFullScreen="handleChangeFullScreen"
    >
        <div v-loading="loading" class="print-area">
            <div v-if="plData" class="pl-print-sheet">
                <div class="sheet-header">
                    <div>
                        <div class="sheet-title">拣货单 (Picking List)</div>
                        <div class="sheet-code">
                            发货单号：<b>{{ plData.dn.dn_code }}</b>
                            &nbsp;&nbsp;|&nbsp;&nbsp;
                            客户：<b>{{ plData.dn.customer }}</b>
                        </div>
                    </div>
                    <el-tag :type="statusTag.type" size="large">{{ statusTag.label }}</el-tag>
                </div>

                <el-table :data="plData.picking_list" border size="small" style="width: 100%; margin-top: 12px">
                    <el-table-column type="index" label="#" width="46" align="center" />
                    <el-table-column prop="dn_code" label="发货单号" min-width="150" />
                    <el-table-column prop="bin_name" label="库位名称" min-width="120" align="center">
                        <template #default="{ row }">
                            <el-tag type="primary" effect="plain" size="small">{{ row.bin_name }}</el-tag>
                        </template>
                    </el-table-column>
                    <el-table-column prop="goods_code" label="商品编码" min-width="140" />
                    <el-table-column prop="goods_desc" label="商品描述" min-width="150" show-overflow-tooltip />
                    <el-table-column prop="pick_qty" label="待拣货数量" width="105" align="right" />
                    <el-table-column label="已拣货数量" width="105" align="right">
                        <template #default="{ row }">
                            <span v-if="hasPickedAny">{{ row.picked_qty }}</span>
                            <span v-else style="color: #909399;">______</span>
                        </template>
                    </el-table-column>
                    <el-table-column label="拣货状态" width="95" align="center">
                        <template #default="{ row }">
                            <el-tag :type="row.picking_status === 1 ? 'success' : 'warning'" size="small">
                                {{ row.picking_status === 1 ? '已拣货' : '待拣货' }}
                            </el-tag>
                        </template>
                    </el-table-column>
                    <el-table-column label="备注" width="100" align="center">
                        <template #default>
                            <span></span>
                        </template>
                    </el-table-column>
                </el-table>
            </div>
        </div>

        <template #footer>
            <el-button @click="visible = false">关闭</el-button>
            <el-button type="primary" icon="Printer" @click="handlePrint">打印拣货单</el-button>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import LyDialog from '@/components/dialog/dialog.vue'
import { useSiteThemeStore } from '@/store/siteTheme'
import type { Id } from '@/types/api'
import api, { DN_STATUS_MAP, type DnPickingListData } from '../api'

const siteThemeStore = useSiteThemeStore()
const emit = defineEmits(['closed'])

const visible = ref(false)
const loading = ref(false)
const isFullScreen = ref(false)
const plData = ref<DnPickingListData | null>(null)

const ismobile = computed(() => siteThemeStore.ismobile)

const statusTag = computed(() => {
    const status = plData.value?.dn?.dn_status || 3
    return DN_STATUS_MAP[status] || { label: '未知', type: 'info' as const }
})

const hasPickedAny = computed(() => {
    return (plData.value?.picking_list || []).some((item) => (item.picked_qty || 0) > 0 || item.picking_status === 1)
})

function handleChangeFullScreen(fullscreen: boolean) {
    isFullScreen.value = fullscreen
}

const open = async (id: Id) => {
    visible.value = true
    loading.value = true
    plData.value = null
    try {
        const res = await api.dnPickingList(id)
        if (res.code === 2000) {
            plData.value = res.data
        } else {
            ElMessage.error(res.msg || '获取拣货单失败')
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
</style>
