<template>
    <div :class="{ 'ly-is-full': isFull }" class="lycontainer">
        <el-card class="tableSelect" shadow="hover">
            <lySearchBar :model="formInline" @search="search" @reset="handleReset">
                <template #default>
                    <el-form-item label="ASN单号">
                        <el-input v-model.trim="formInline.asn_code" maxlength="60" clearable style="width: 170px" placeholder="请输入ASN单号" />
                    </el-form-item>
                    <el-form-item label="供应商">
                        <el-input v-model.trim="formInline.supplier" maxlength="60" clearable style="width: 160px" placeholder="请输入供应商" />
                    </el-form-item>
                    <el-form-item label="状态">
                        <el-select v-model="formInline.asn_status" clearable placeholder="全部状态" style="width: 130px" @change="search">
                            <el-option :value="1" label="待到货" />
                            <el-option :value="2" label="待卸货" />
                            <el-option :value="3" label="待分拣" />
                            <el-option :value="4" label="已分拣" />
                            <el-option :value="5" label="收货完成" />
                        </el-select>
                    </el-form-item>
                    <el-form-item label="创建人">
                        <el-input v-model.trim="formInline.creater" maxlength="60" clearable style="width: 130px" placeholder="请输入创建人" />
                    </el-form-item>
                </template>
            </lySearchBar>
        </el-card>
        <el-card class="lytable" shadow="hover">
            <ly-table v-bind="tableBindProps" ref="tableref" @selection-change="selectionChange">
                <template v-slot:topbar>
                    <el-button type="primary" icon="Plus" @click="handleAddClick" v-auth="'Create'">新增到货通知书</el-button>
                    <el-button type="danger" plain icon="Delete" :disabled="selection.length === 0" title="批量删除" @click="batchDel" v-auth="'Delete'" />
                </template>
                <template #asn_status="scope">
                    <el-tag :type="getStatusInfo(scope.row.asn_status).type" size="small">
                        {{ getStatusInfo(scope.row.asn_status).label }}
                    </el-tag>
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
                <el-table-column label="操作" fixed="right" width="290">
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
                            v-if="scope.row.asn_status === 1"
                            class="table-operate-btn"
                            @click="handlePreload(scope.row)"
                            v-auth="'Preload'"
                        >确认到货</span>
                        <span
                            v-if="scope.row.asn_status === 2"
                            class="table-operate-btn"
                            @click="handlePresort(scope.row)"
                            v-auth="'Presort'"
                        >确认卸货</span>
                        <span
                            v-if="scope.row.asn_status === 3"
                            class="table-operate-btn"
                            @click="handleSorted(scope.row)"
                            v-auth="'Sorted'"
                        >确认分拣</span>
                        <span
                            v-if="scope.row.asn_status === 1"
                            class="table-operate-btn"
                            @click="handleEdit(scope.row)"
                            v-auth="'Update'"
                        >编辑</span>
                        <span
                            v-if="scope.row.asn_status === 1"
                            class="table-operate-btn delete"
                            @click="handleDelete(scope.row)"
                            v-auth="'Delete'"
                        >删除</span>
                    </template>
                </el-table-column>
            </ly-table>
        </el-card>

        <asnSaveDialog ref="saveDialogRef" v-if="isSaveVisible" @refresh="getData" @closed="isSaveVisible = false" />
        <asnViewDialog ref="viewDialogRef" v-if="isViewVisible" @closed="isViewVisible = false" />
        <asnSortedDialog ref="sortedDialogRef" v-if="isSortedVisible" @refresh="getData" @closed="isSortedVisible = false" />
    </div>
</template>

<script setup lang="ts" name="asn">
import { ref, nextTick, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import lySearchBar from '@/components/lySearchBar.vue'
import type LyTable from '@/components/lyTable/index.vue'
import type { CrudColumn } from '@/types/crud'
import { useUserState } from '@/store/userState'
import { useRoute } from 'vue-router'
import api, { ASN_STATUS_MAP, type AsnListItem } from './api'
import { useInboundAutoRefresh } from './useInboundAutoRefresh'
import asnSaveDialog from './components/asnSaveDialog.vue'
import asnViewDialog from './components/asnViewDialog.vue'
import asnSortedDialog from './components/asnSortedDialog.vue'

const route = useRoute()
const userState = useUserState()
const hasBtnPermission = (btnCode: string) => userState.hasButtonPermission(route.name as string, btnCode)

const isFull = ref(false)
const isSaveVisible = ref(false)
const isViewVisible = ref(false)
const isSortedVisible = ref(false)

const tableref = ref<InstanceType<typeof LyTable> | null>(null)
const saveDialogRef = ref<InstanceType<typeof asnSaveDialog> | null>(null)
const viewDialogRef = ref<InstanceType<typeof asnViewDialog> | null>(null)
const sortedDialogRef = ref<InstanceType<typeof asnSortedDialog> | null>(null)
const selection = ref<AsnListItem[]>([])

const formInline = ref<{
    asn_code?: string
    supplier?: string
    asn_status?: number
    creater?: string
}>({})

const columns: CrudColumn[] = [
    { label: '到货通知书单号', prop: 'asn_code', minWidth: '170', fixed: 'left' },
    { label: '状态', prop: 'asn_status', width: '105' },
    { label: '总重量(kg)', prop: 'total_weight', width: '115' },
    { label: '总体积(m³)', prop: 'total_volume', width: '115' },
    { label: '总成本', prop: 'total_cost', width: '105' },
    { label: '供应商', prop: 'supplier', minWidth: '150' },
    { label: '创建人', prop: 'creater', width: '110' },
    { label: '创建时间', prop: 'create_datetime', width: '170' },
    { label: '更新时间', prop: 'update_datetime', width: '170' },
]

const getStatusInfo = (status: number) => ASN_STATUS_MAP[status] || { label: '未知', type: 'info' as const }

const selectionChange = (rows: AsnListItem[]) => {
    selection.value = rows
}

const tableBindProps = computed(() => ({
    tableName: 'asnListTable',
    rowKey: 'id',
    hideSelection: false,
    hideIndex: false,
    showPagination: true,
    pageSizes: [10, 20, 30, 50, 100],
    apiObj: api.asnList,
    apiExportObj: api.asnExport,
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

useInboundAutoRefresh(getData)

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

const handleEdit = (row: AsnListItem) => {
    isSaveVisible.value = true
    nextTick(() => {
        saveDialogRef.value?.open(row, 'edit')
    })
}

const handleViewPrint = (row: AsnListItem) => {
    isViewVisible.value = true
    nextTick(() => {
        viewDialogRef.value?.open(row.id)
    })
}

const handlePreload = (row: AsnListItem) => {
    ElMessageBox.confirm(`确认到货通知书【${row.asn_code}】已到货吗？`, '确认到货', {
        type: 'info',
    }).then(async () => {
        const res = await api.asnPreload(row.id)
        if (res.code === 2000) {
            ElMessage.success(res.msg || '确认到货成功')
            getData()
        } else {
            ElMessage.error(res.msg || '操作失败')
        }
    }).catch(() => {})
}

const handlePresort = (row: AsnListItem) => {
    ElMessageBox.confirm(`确认到货通知书【${row.asn_code}】已卸货完成吗？`, '确认卸货完成', {
        type: 'info',
    }).then(async () => {
        const res = await api.asnPresort(row.id)
        if (res.code === 2000) {
            ElMessage.success(res.msg || '确认卸货完成')
            getData()
        } else {
            ElMessage.error(res.msg || '操作失败')
        }
    }).catch(() => {})
}

const handleSorted = (row: AsnListItem) => {
    isSortedVisible.value = true
    nextTick(() => {
        sortedDialogRef.value?.open(row)
    })
}

const handleDelete = (row: AsnListItem) => {
    ElMessageBox.confirm(`确定删除到货通知书【${row.asn_code}】吗？`, '警告', {
        type: 'warning',
    }).then(async () => {
        const res = await api.asnDel({ id: row.id })
        if (res.code === 2000) {
            ElMessage.success(res.msg || '删除成功')
            search()
        } else {
            ElMessage.error(res.msg || '删除失败')
        }
    }).catch(() => {})
}

const batchDel = () => {
    const nonPending = selection.value.filter((item) => item.asn_status !== 1)
    if (nonPending.length > 0) {
        ElMessage.warning('仅待到货状态的到货通知书允许删除')
        return
    }
    ElMessageBox.confirm(`确定删除选中的 ${selection.value.length} 条到货通知书吗？`, '提示', {
        type: 'warning',
    }).then(async () => {
        const ids = selection.value.map((item) => item.id)
        const res = await api.asnDel({ id: ids })
        if (res.code === 2000) {
            ElMessage.success('删除成功')
            search()
        } else {
            ElMessage.error(res.msg || '删除失败')
        }
    }).catch(() => {})
}
</script>
