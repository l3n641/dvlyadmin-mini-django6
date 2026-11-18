<template>
    <div :class="{ 'ly-is-full': isFull }" class="lycontainer">
        <el-card class="tableSelect" shadow="hover">
            <lySearchBar :model="formInline" @search="search" @reset="handleReset">
                <template #default>
                    <el-form-item label="波次单号">
                        <el-input v-model.trim="formInline.wave_code" maxlength="60" clearable style="width: 165px" placeholder="请输入波次单号" />
                    </el-form-item>
                    <el-form-item label="关联发货单">
                        <el-input v-model.trim="formInline.dn_code" maxlength="60" clearable style="width: 165px" placeholder="请输入发货单号" />
                    </el-form-item>
                    <el-form-item label="客户">
                        <el-input v-model.trim="formInline.customer" maxlength="60" clearable style="width: 150px" placeholder="请输入客户名称" />
                    </el-form-item>
                    <el-form-item label="波次状态">
                        <el-select v-model="formInline.wave_status" clearable placeholder="全部状态" style="width: 120px" @change="search">
                            <el-option :value="1" label="待拣货" />
                            <el-option :value="2" label="已完成" />
                            <el-option :value="3" label="已取消" />
                        </el-select>
                    </el-form-item>
                    <el-form-item label="创建人">
                        <el-input v-model.trim="formInline.creater" maxlength="60" clearable style="width: 120px" placeholder="请输入创建人" />
                    </el-form-item>
                </template>
            </lySearchBar>
        </el-card>
        <el-card class="lytable" shadow="hover">
            <ly-table v-bind="tableBindProps" ref="tableref" @selection-change="selectionChange">
                <template v-slot:topbar>
                    <el-button type="primary" icon="Plus" @click="handleOpenCreate('manual')" v-auth="'Create'">
                        新建波次拣货
                    </el-button>
                    <el-button type="success" plain icon="MagicStick" @click="handleOpenCreate('auto')" v-auth="'AutoCreate'">
                        智能组波
                    </el-button>
                    <el-button type="primary" plain icon="Refresh" @click="getData">刷新</el-button>
                    <el-button
                        type="danger"
                        plain
                        icon="Delete"
                        :disabled="selection.length === 0"
                        title="批量删除"
                        @click="batchDel"
                        v-auth="'Delete'"
                    />
                </template>
                <template #wave_status="scope">
                    <el-tag :type="getStatusInfo(scope.row.wave_status).type" size="small">
                        {{ getStatusInfo(scope.row.wave_status).label }}
                    </el-tag>
                </template>
                <template #dn_codes_summary="scope">
                    <div style="display: flex; flex-wrap: wrap; gap: 4px">
                        <el-tag
                            v-for="code in (scope.row.dn_codes_summary || '').split(',').filter(Boolean)"
                            :key="code"
                            size="small"
                            effect="plain"
                        >
                            {{ code }}
                        </el-tag>
                    </div>
                </template>
                <el-table-column label="操作" fixed="right" width="265">
                    <template #header>
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div>操作</div>
                            <div @click="setFull">
                                <el-tooltip content="全屏" placement="bottom">
                                    <el-icon style="cursor: pointer;"><full-screen /></el-icon>
                                </el-tooltip>
                            </div>
                        </div>
                    </template>
                    <template #default="scope">
                        <span class="table-operate-btn" @click="handleViewDetail(scope.row, 'summary')" v-auth="'ViewDetail'">
                            总拣单
                        </span>
                        <span class="table-operate-btn" @click="handleViewDetail(scope.row, 'seeding')" v-auth="'ViewDetail'">
                            播种单
                        </span>
                        <span
                            v-if="scope.row.wave_status === 1"
                            class="table-operate-btn"
                            @click="handleConfirmPick(scope.row)"
                            v-auth="'ConfirmPick'"
                        >
                            确认拣货
                        </span>
                        <span
                            v-if="scope.row.wave_status === 1"
                            class="table-operate-btn delete"
                            @click="handleCancelWave(scope.row)"
                            v-auth="'Cancel'"
                        >
                            解散
                        </span>
                        <span
                            v-if="scope.row.wave_status !== 2"
                            class="table-operate-btn delete"
                            @click="handleDelete(scope.row)"
                            v-auth="'Delete'"
                        >
                            删除
                        </span>
                    </template>
                </el-table-column>
            </ly-table>
        </el-card>

        <waveCreateDialog ref="createDialogRef" v-if="isCreateVisible" @refresh="getData" @closed="isCreateVisible = false" />
        <waveViewPrintDialog ref="viewDialogRef" v-if="isViewVisible" @closed="isViewVisible = false" />
        <waveConfirmPickDialog ref="confirmDialogRef" v-if="isConfirmVisible" @refresh="getData" @closed="isConfirmVisible = false" />
    </div>
</template>

<script setup lang="ts" name="wavepick">
import { ref, nextTick, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import lySearchBar from '@/components/lySearchBar.vue'
import type LyTable from '@/components/lyTable/index.vue'
import type { CrudColumn } from '@/types/crud'
import { useUserState } from '@/store/userState'
import { useRoute } from 'vue-router'
import api, { WAVE_STATUS_MAP, type WavePickItem } from './api'
import { useOutboundAutoRefresh } from './useOutboundAutoRefresh'
import waveCreateDialog from './components/waveCreateDialog.vue'
import waveViewPrintDialog from './components/waveViewPrintDialog.vue'
import waveConfirmPickDialog from './components/waveConfirmPickDialog.vue'

const route = useRoute()
const userState = useUserState()
const hasBtnPermission = (btnCode: string) => userState.hasButtonPermission(route.name as string, btnCode)

const isFull = ref(false)
const isCreateVisible = ref(false)
const isViewVisible = ref(false)
const isConfirmVisible = ref(false)

const tableref = ref<InstanceType<typeof LyTable> | null>(null)
const createDialogRef = ref<InstanceType<typeof waveCreateDialog> | null>(null)
const viewDialogRef = ref<InstanceType<typeof waveViewPrintDialog> | null>(null)
const confirmDialogRef = ref<InstanceType<typeof waveConfirmPickDialog> | null>(null)
const selection = ref<WavePickItem[]>([])

const formInline = ref<{
    wave_code?: string
    dn_code?: string
    customer?: string
    wave_status?: number
    creater?: string
}>({})

const columns: CrudColumn[] = [
    { label: '波次单号', prop: 'wave_code', minWidth: '165', fixed: 'left' },
    { label: '状态', prop: 'wave_status', width: '100' },
    { label: '发货单数', prop: 'dn_count', width: '95' },
    { label: 'SKU种数', prop: 'sku_count', width: '95' },
    { label: '总待拣数', prop: 'total_pick_qty', width: '100' },
    { label: '总已拣数', prop: 'total_picked_qty', width: '100' },
    { label: '关联发货单号', prop: 'dn_codes_summary', minWidth: '210' },
    { label: '关联客户', prop: 'customer_summary', minWidth: '150' },
    { label: '备注', prop: 'remark', minWidth: '140' },
    { label: '创建人', prop: 'creater', width: '105' },
    { label: '创建时间', prop: 'create_datetime', width: '170' },
    { label: '更新时间', prop: 'update_datetime', width: '170' },
]

const getStatusInfo = (status: number) => WAVE_STATUS_MAP[status] || { label: '未知', type: 'info' as const }

const selectionChange = (rows: WavePickItem[]) => {
    selection.value = rows
}

const tableBindProps = computed(() => ({
    tableName: 'wavePickTable',
    rowKey: 'id',
    hideSelection: false,
    hideIndex: false,
    showPagination: true,
    pageSizes: [10, 20, 30, 50, 100],
    apiObj: api.waveList,
    apiExportObj: api.waveExport,
    params: formInline.value,
    column: columns,
    hideExport: !hasBtnPermission('Export'),
    hideImport: true,
}))

const setFull = () => {
    isFull.value = !isFull.value
    window.dispatchEvent(new Event('resize'))
}

const search = () => {
    tableref.value?.reload(formInline.value)
}

const getData = () => {
    tableref.value?.getData()
}

useOutboundAutoRefresh(getData)

const handleReset = () => {
    formInline.value = {}
    search()
}

const handleOpenCreate = (tab: 'manual' | 'auto') => {
    isCreateVisible.value = true
    nextTick(() => {
        createDialogRef.value?.open(tab)
    })
}

const handleViewDetail = (row: WavePickItem, viewType: 'summary' | 'seeding' = 'summary') => {
    isViewVisible.value = true
    nextTick(() => {
        viewDialogRef.value?.open(row.id, viewType)
    })
}

const handleConfirmPick = (row: WavePickItem) => {
    isConfirmVisible.value = true
    nextTick(() => {
        confirmDialogRef.value?.open(row)
    })
}

const handleCancelWave = (row: WavePickItem) => {
    ElMessageBox.confirm(
        `确定解散波次【${row.wave_code}】吗？解散后关联的 ${row.dn_count} 张发货单将恢复为独立待拣货状态。`,
        '解散波次',
        { type: 'warning' }
    ).then(async () => {
        const res = await api.waveCancel(row.id)
        if (res.code === 2000) {
            ElMessage.success(res.msg || '波次已解散')
            getData()
        } else {
            ElMessage.error(res.msg || '解散波次失败')
        }
    }).catch(() => {})
}

const handleDelete = (row: WavePickItem) => {
    ElMessageBox.confirm(`确定删除波次【${row.wave_code}】吗？`, '警告', {
        type: 'warning',
    }).then(async () => {
        const res = await api.waveDel({ id: row.id })
        if (res.code === 2000) {
            ElMessage.success(res.msg || '删除成功')
            search()
        } else {
            ElMessage.error(res.msg || '删除失败')
        }
    }).catch(() => {})
}

const batchDel = () => {
    const completed = selection.value.filter((item) => item.wave_status === 2)
    if (completed.length > 0) {
        ElMessage.warning('已完成的波次拣货单不允许删除')
        return
    }
    ElMessageBox.confirm(`确定删除选中的 ${selection.value.length} 条波次记录吗？`, '提示', {
        type: 'warning',
    }).then(async () => {
        const ids = selection.value.map((item) => item.id)
        const res = await api.waveDel({ id: ids })
        if (res.code === 2000) {
            ElMessage.success('删除成功')
            search()
        } else {
            ElMessage.error(res.msg || '删除失败')
        }
    }).catch(() => {})
}
</script>
