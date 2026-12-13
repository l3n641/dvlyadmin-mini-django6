<template>
    <div :class="{ 'ly-is-full': isFull }" class="lycontainer">
        <el-card class="tableSelect" shadow="hover">
            <lySearchBar :model="formInline" @search="search" @reset="handleReset">
                <template #default>
                    <el-form-item label="发货单号">
                        <el-input v-model.trim="formInline.dn_code" maxlength="60" clearable style="width: 165px" placeholder="请输入发货单号" />
                    </el-form-item>
                    <el-form-item label="波次单号">
                        <el-input v-model.trim="formInline.wave_code" maxlength="60" clearable style="width: 155px" placeholder="请输入波次单号" />
                    </el-form-item>
                    <el-form-item label="客户">
                        <el-input v-model.trim="formInline.customer" maxlength="60" clearable style="width: 145px" placeholder="请输入客户名称" />
                    </el-form-item>
                    <el-form-item label="状态">
                        <el-select v-model="formInline.dn_status" clearable placeholder="全部状态" style="width: 125px" @change="search">
                            <el-option :value="1" label="预发货单" />
                            <el-option :value="2" label="新发货单" />
                            <el-option :value="3" label="待拣货" />
                            <el-option :value="4" label="已拣货" />
                            <el-option :value="5" label="已发货" />
                            <el-option :value="6" label="已签收" />
                        </el-select>
                    </el-form-item>
                    <el-form-item label="订单类型">
                        <el-select v-model="formInline.back_order_label" clearable placeholder="全部类型" style="width: 115px" @change="search">
                            <el-option :value="false" label="正常订单" />
                            <el-option :value="true" label="欠货订单" />
                        </el-select>
                    </el-form-item>
                    <el-form-item label="创建人">
                        <el-input v-model.trim="formInline.creater" maxlength="60" clearable style="width: 115px" placeholder="请输入创建人" />
                    </el-form-item>
                </template>
            </lySearchBar>
        </el-card>
        <el-card class="lytable" shadow="hover">
            <ly-table v-bind="tableBindProps" ref="tableref" @selection-change="selectionChange">
                <template v-slot:topbar>
                    <el-button type="primary" icon="Plus" @click="handleAddClick" v-auth="'Create'">新增发货单</el-button>
                    <el-button
                        type="warning"
                        plain
                        icon="Files"
                        :disabled="selection.length === 0"
                        @click="handleCreateWaveFromSelection"
                        v-auth="'CreateWave'"
                    >
                        勾选生成波次
                    </el-button>
                    <el-button
                        type="success"
                        plain
                        icon="SetUp"
                        @click="handleOrderReleaseAll"
                        v-auth="'OrderReleaseAll'"
                    >
                        全部生成拣货单
                    </el-button>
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
                <template #dn_status="scope">
                    <div style="display: flex; align-items: center; gap: 6px; justify-content: center;">
                        <el-tag :type="getStatusInfo(scope.row.dn_status).type" size="small">
                            {{ getStatusInfo(scope.row.dn_status).label }}
                        </el-tag>
                        <el-tag v-if="scope.row.back_order_label" type="danger" effect="plain" size="small">
                            欠货
                        </el-tag>
                    </div>
                </template>
                <template #wave_code="scope">
                    <el-tag
                        v-if="scope.row.wave_code"
                        type="primary"
                        effect="light"
                        size="small"
                    >
                        {{ scope.row.wave_code }}
                    </el-tag>
                    <span v-else style="color: #909399;">-</span>
                </template>
                <template #total_weight="scope">
                    {{ Number(scope.row.total_weight || 0).toFixed(4) }}
                </template>
                <template #total_volume="scope">
                    {{ Number(scope.row.total_volume || 0).toFixed(4) }}
                </template>
                <template #total_cost="scope">
                    {{ Number(scope.row.total_cost || 0).toFixed(2) }}
                </template>
                <template #total_fifo_cost="scope">
                    <span v-if="scope.row.dn_status >= 5">{{ Number(scope.row.total_fifo_cost || 0).toFixed(2) }}</span>
                    <span v-else style="color: #909399;">-</span>
                </template>
                <template #total_gross_profit="scope">
                    <span
                        v-if="scope.row.dn_status >= 5"
                        :style="{ color: Number(scope.row.total_gross_profit || 0) >= 0 ? '#67c23a' : '#f56c6c', fontWeight: 600 }"
                    >
                        {{ Number(scope.row.total_gross_profit || 0).toFixed(2) }}
                    </span>
                    <span v-else style="color: #909399;">-</span>
                </template>
                <el-table-column label="操作" fixed="right" width="330">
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
                        <span class="table-operate-btn" @click="handleViewPrint(scope.row)" v-auth="'ViewPrint'">查看</span>
                        <span
                            v-if="scope.row.dn_status >= 3"
                            class="table-operate-btn"
                            @click="handlePrintPickingList(scope.row)"
                            v-auth="'PickingList'"
                        >拣货单</span>
                        <span
                            v-if="scope.row.dn_status === 1"
                            class="table-operate-btn"
                            @click="handleNewOrder(scope.row)"
                            v-auth="'NewOrder'"
                        >确认订单</span>
                        <span
                            v-if="scope.row.dn_status === 2"
                            class="table-operate-btn"
                            @click="handleOrderRelease(scope.row)"
                            v-auth="'OrderRelease'"
                        >生成拣货单</span>
                        <span
                            v-if="scope.row.dn_status === 3"
                            class="table-operate-btn"
                            @click="handlePicked(scope.row)"
                            v-auth="'Picked'"
                        >确认拣货</span>
                        <span
                            v-if="scope.row.dn_status === 4"
                            class="table-operate-btn"
                            @click="handleDispatch(scope.row)"
                            v-auth="'Dispatch'"
                        >装车发货</span>
                        <span
                            v-if="scope.row.dn_status === 5"
                            class="table-operate-btn"
                            @click="handlePod(scope.row)"
                            v-auth="'Pod'"
                        >签收回单</span>
                        <span
                            v-if="scope.row.dn_status === 1"
                            class="table-operate-btn"
                            @click="handleEdit(scope.row)"
                            v-auth="'Update'"
                        >编辑</span>
                        <span
                            v-if="scope.row.dn_status === 1"
                            class="table-operate-btn delete"
                            @click="handleDelete(scope.row)"
                            v-auth="'Delete'"
                        >删除</span>
                    </template>
                </el-table-column>
            </ly-table>
        </el-card>

        <dnSaveDialog ref="saveDialogRef" v-if="isSaveVisible" @refresh="getData" @closed="isSaveVisible = false" />
        <dnViewDialog ref="viewDialogRef" v-if="isViewVisible" @closed="isViewVisible = false" />
        <dnPickingPrintDialog ref="plPrintDialogRef" v-if="isPlPrintVisible" @closed="isPlPrintVisible = false" />
        <dnPickedDialog ref="pickedDialogRef" v-if="isPickedVisible" @refresh="getData" @closed="isPickedVisible = false" />
        <dnDispatchDialog ref="dispatchDialogRef" v-if="isDispatchVisible" @refresh="getData" @closed="isDispatchVisible = false" />
        <dnPodDialog ref="podDialogRef" v-if="isPodVisible" @refresh="getData" @closed="isPodVisible = false" />
        <waveViewPrintDialog ref="waveViewDialogRef" v-if="isWaveViewVisible" @closed="isWaveViewVisible = false" />
    </div>
</template>

<script setup lang="ts" name="dn">
import { ref, nextTick, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import lySearchBar from '@/components/lySearchBar.vue'
import type LyTable from '@/components/lyTable/index.vue'
import type { CrudColumn } from '@/types/crud'
import { useUserState } from '@/store/userState'
import { useRoute } from 'vue-router'
import api, { DN_STATUS_MAP, type DnListItem } from './api'
import { useOutboundAutoRefresh } from './useOutboundAutoRefresh'
import dnSaveDialog from './components/dnSaveDialog.vue'
import dnViewDialog from './components/dnViewDialog.vue'
import dnPickingPrintDialog from './components/dnPickingPrintDialog.vue'
import dnPickedDialog from './components/dnPickedDialog.vue'
import dnDispatchDialog from './components/dnDispatchDialog.vue'
import dnPodDialog from './components/dnPodDialog.vue'
import waveViewPrintDialog from './components/waveViewPrintDialog.vue'

const route = useRoute()
const userState = useUserState()
const hasBtnPermission = (btnCode: string) => userState.hasButtonPermission(route.name as string, btnCode)

const isFull = ref(false)
const isSaveVisible = ref(false)
const isViewVisible = ref(false)
const isPlPrintVisible = ref(false)
const isPickedVisible = ref(false)
const isDispatchVisible = ref(false)
const isPodVisible = ref(false)
const isWaveViewVisible = ref(false)

const tableref = ref<InstanceType<typeof LyTable> | null>(null)
const saveDialogRef = ref<InstanceType<typeof dnSaveDialog> | null>(null)
const viewDialogRef = ref<InstanceType<typeof dnViewDialog> | null>(null)
const plPrintDialogRef = ref<InstanceType<typeof dnPickingPrintDialog> | null>(null)
const pickedDialogRef = ref<InstanceType<typeof dnPickedDialog> | null>(null)
const dispatchDialogRef = ref<InstanceType<typeof dnDispatchDialog> | null>(null)
const podDialogRef = ref<InstanceType<typeof dnPodDialog> | null>(null)
const waveViewDialogRef = ref<InstanceType<typeof waveViewPrintDialog> | null>(null)
const selection = ref<DnListItem[]>([])

const formInline = ref<{
    dn_code?: string
    wave_code?: string
    customer?: string
    dn_status?: number
    back_order_label?: boolean
    creater?: string
}>({})

const columns: CrudColumn[] = [
    { label: '发货单号', prop: 'dn_code', minWidth: '165', fixed: 'left' },
    { label: '状态', prop: 'dn_status', width: '130' },
    { label: '波次单号', prop: 'wave_code', width: '150' },
    { label: '总重量(kg)', prop: 'total_weight', width: '115' },
    { label: '总体积(m³)', prop: 'total_volume', width: '115' },
    { label: '总金额', prop: 'total_cost', width: '105' },
    { label: 'FIFO成本', prop: 'total_fifo_cost', width: '105' },
    { label: '总毛利', prop: 'total_gross_profit', width: '105' },
    { label: '客户', prop: 'customer', minWidth: '150' },
    { label: '创建人', prop: 'creater', width: '110' },
    { label: '创建时间', prop: 'create_datetime', width: '170' },
    { label: '更新时间', prop: 'update_datetime', width: '170' },
]

const getStatusInfo = (status: number) => DN_STATUS_MAP[status] || { label: '未知', type: 'info' as const }

const selectionChange = (rows: DnListItem[]) => {
    selection.value = rows
}

const tableBindProps = computed(() => ({
    tableName: 'dnListTable',
    rowKey: 'id',
    hideSelection: false,
    hideIndex: false,
    showPagination: true,
    pageSizes: [10, 20, 30, 50, 100],
    apiObj: api.dnList,
    apiExportObj: api.dnExport,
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

const handleAddClick = () => {
    isSaveVisible.value = true
    nextTick(() => {
        saveDialogRef.value?.open(null, 'add')
    })
}

const handleEdit = (row: DnListItem) => {
    isSaveVisible.value = true
    nextTick(() => {
        saveDialogRef.value?.open(row, 'edit')
    })
}

const handleViewPrint = (row: DnListItem) => {
    isViewVisible.value = true
    nextTick(() => {
        viewDialogRef.value?.open(row.id)
    })
}

const handlePrintPickingList = (row: DnListItem) => {
    isPlPrintVisible.value = true
    nextTick(() => {
        plPrintDialogRef.value?.open(row.id)
    })
}

const handleCreateWaveFromSelection = () => {
    if (selection.value.length === 0) {
        ElMessage.warning('请先勾选需要加入波次的发货单')
        return
    }
    const invalidStatus = selection.value.filter((item) => item.dn_status !== 2 && item.dn_status !== 3)
    if (invalidStatus.length > 0) {
        ElMessage.warning('仅“新发货单”或“待拣货”状态的发货单可生成波次拣货')
        return
    }
    const alreadyWaved = selection.value.filter((item) => Boolean(item.wave_code))
    if (alreadyWaved.length > 0) {
        ElMessage.warning(`发货单 ${alreadyWaved.map((d) => d.dn_code).join(', ')} 已绑定波次，请勿重复组波`)
        return
    }

    ElMessageBox.prompt(
        `已选 ${selection.value.length} 张发货单，确认合并生成波次拣货单吗？（可填写波次备注）`,
        '生成波次拣货',
        {
            confirmButtonText: '确认生成波次',
            cancelButtonText: '取消',
            inputPlaceholder: '选填：波次备注（如 A区上午第一波）',
        }
    ).then(async ({ value }) => {
        const res = await api.waveCreate({
            dn_ids: selection.value.map((item) => item.id),
            remark: (value || '').trim(),
        })
        if (res.code === 2000 && res.data) {
            ElMessage.success(res.msg || '波次创建成功')
            getData()
            const waveId = res.data.id
            isWaveViewVisible.value = true
            nextTick(() => {
                waveViewDialogRef.value?.open(waveId, 'summary')
            })
        } else {
            ElMessage.error(res.msg || '生成波次失败')
        }
    }).catch(() => {})
}

const handleNewOrder = (row: DnListItem) => {
    ElMessageBox.confirm(`确认发货单【${row.dn_code}】转为新发货单吗？`, '确认订单', {
        type: 'info',
    }).then(async () => {
        const res = await api.dnNewOrder(row.id)
        if (res.code === 2000) {
            ElMessage.success(res.msg || '确认订单成功')
            getData()
        } else {
            ElMessage.error(res.msg || '操作失败')
        }
    }).catch(() => {})
}

const handleOrderRelease = (row: DnListItem) => {
    ElMessageBox.confirm(`确认为发货单【${row.dn_code}】匹配库存并生成拣货单吗？`, '生成拣货单', {
        type: 'info',
    }).then(async () => {
        const res = await api.dnOrderRelease(row.id)
        if (res.code === 2000) {
            ElMessage.success(res.msg || '生成拣货单成功')
            getData()
        } else {
            ElMessage.error(res.msg || '操作失败')
        }
    }).catch(() => {})
}

const handleOrderReleaseAll = () => {
    ElMessageBox.confirm('确认为所有“新发货单”批量匹配库存并生成拣货单吗？', '全部生成拣货单', {
        type: 'info',
    }).then(async () => {
        const res = await api.dnOrderReleaseAll()
        if (res.code === 2000) {
            ElMessage.success(res.msg || '全部生成拣货单完成')
            getData()
        } else {
            ElMessage.error(res.msg || '操作失败')
        }
    }).catch(() => {})
}

const handlePicked = (row: DnListItem) => {
    isPickedVisible.value = true
    nextTick(() => {
        pickedDialogRef.value?.open(row)
    })
}

const handleDispatch = (row: DnListItem) => {
    isDispatchVisible.value = true
    nextTick(() => {
        dispatchDialogRef.value?.open(row)
    })
}

const handlePod = (row: DnListItem) => {
    isPodVisible.value = true
    nextTick(() => {
        podDialogRef.value?.open(row)
    })
}

const handleDelete = (row: DnListItem) => {
    ElMessageBox.confirm(`确定删除发货单【${row.dn_code}】吗？`, '警告', {
        type: 'warning',
    }).then(async () => {
        const res = await api.dnDel({ id: row.id })
        if (res.code === 2000) {
            ElMessage.success(res.msg || '删除成功')
            search()
        } else {
            ElMessage.error(res.msg || '删除失败')
        }
    }).catch(() => {})
}

const batchDel = () => {
    const nonFresh = selection.value.filter((item) => item.dn_status !== 1)
    if (nonFresh.length > 0) {
        ElMessage.warning('仅预发货单状态的发货单允许删除')
        return
    }
    ElMessageBox.confirm(`确定删除选中的 ${selection.value.length} 条发货单吗？`, '提示', {
        type: 'warning',
    }).then(async () => {
        const ids = selection.value.map((item) => item.id)
        const res = await api.dnDel({ id: ids })
        if (res.code === 2000) {
            ElMessage.success('删除成功')
            search()
        } else {
            ElMessage.error(res.msg || '删除失败')
        }
    }).catch(() => {})
}
</script>
