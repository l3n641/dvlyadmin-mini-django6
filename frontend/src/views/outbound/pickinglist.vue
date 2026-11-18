<template>
    <div :class="{ 'ly-is-full': isFull }" class="lycontainer">
        <el-card class="tableSelect" shadow="hover">
            <lySearchBar :model="formInline" @search="search" @reset="handleReset">
                <template #default>
                    <el-form-item label="发货单号">
                        <el-input v-model.trim="formInline.dn_code" maxlength="60" clearable style="width: 160px" placeholder="请输入发货单号" />
                    </el-form-item>
                    <el-form-item label="波次单号">
                        <el-input v-model.trim="formInline.wave_code" maxlength="60" clearable style="width: 155px" placeholder="请输入波次单号" />
                    </el-form-item>
                    <el-form-item label="库位名称">
                        <el-input v-model.trim="formInline.bin_name" maxlength="60" clearable style="width: 140px" placeholder="请输入库位名称" />
                    </el-form-item>
                    <el-form-item label="商品编码">
                        <el-input v-model.trim="formInline.goods_code" maxlength="60" clearable style="width: 150px" placeholder="请输入商品编码" />
                    </el-form-item>
                    <el-form-item label="拣货状态">
                        <el-select v-model="formInline.picking_status" clearable placeholder="全部状态" style="width: 120px" @change="search">
                            <el-option :value="0" label="待拣货" />
                            <el-option :value="1" label="已拣货" />
                        </el-select>
                    </el-form-item>
                    <el-form-item label="创建人">
                        <el-input v-model.trim="formInline.creater" maxlength="60" clearable style="width: 120px" placeholder="请输入创建人" />
                    </el-form-item>
                </template>
            </lySearchBar>
        </el-card>
        <el-card class="lytable" shadow="hover">
            <ly-table v-bind="tableBindProps" ref="tableref">
                <template v-slot:topbar>
                    <el-button type="primary" plain icon="Refresh" @click="getData">刷新</el-button>
                </template>
                <template #wave_code="scope">
                    <el-tag v-if="scope.row.wave_code" type="primary" effect="light" size="small">
                        {{ scope.row.wave_code }}
                    </el-tag>
                    <span v-else style="color: #909399;">-</span>
                </template>
                <template #bin_name="scope">
                    <el-tag type="primary" effect="plain" size="small">{{ scope.row.bin_name }}</el-tag>
                </template>
                <template #picking_status="scope">
                    <el-tag :type="getStatusInfo(scope.row.picking_status).type" size="small">
                        {{ getStatusInfo(scope.row.picking_status).label }}
                    </el-tag>
                </template>
            </ly-table>
        </el-card>
    </div>
</template>

<script setup lang="ts" name="pickinglist">
import { ref, computed } from 'vue'
import lySearchBar from '@/components/lySearchBar.vue'
import type LyTable from '@/components/lyTable/index.vue'
import type { CrudColumn } from '@/types/crud'
import { useUserState } from '@/store/userState'
import { useRoute } from 'vue-router'
import api, { PICKING_STATUS_MAP } from './api'
import { useOutboundAutoRefresh } from './useOutboundAutoRefresh'

const route = useRoute()
const userState = useUserState()
const hasBtnPermission = (btnCode: string) => userState.hasButtonPermission(route.name as string, btnCode)

const isFull = ref(false)
const tableref = ref<InstanceType<typeof LyTable> | null>(null)

const formInline = ref<{
    dn_code?: string
    wave_code?: string
    bin_name?: string
    goods_code?: string
    picking_status?: number
    creater?: string
}>({})

const columns: CrudColumn[] = [
    { label: '发货单号', prop: 'dn_code', minWidth: '165', fixed: 'left' },
    { label: '波次单号', prop: 'wave_code', minWidth: '150' },
    { label: '库位名称', prop: 'bin_name', minWidth: '130' },
    { label: '商品编码', prop: 'goods_code', minWidth: '140' },
    { label: '商品描述', prop: 'goods_desc', minWidth: '160' },
    { label: '拣货状态', prop: 'picking_status', width: '105' },
    { label: '待拣货数量', prop: 'pick_qty', width: '115' },
    { label: '已拣货数量', prop: 'picked_qty', width: '115' },
    { label: '创建人', prop: 'creater', width: '110' },
    { label: '创建时间', prop: 'create_datetime', width: '170' },
    { label: '更新时间', prop: 'update_datetime', width: '170' },
]

const getStatusInfo = (status: number) => PICKING_STATUS_MAP[status] || { label: '未知', type: 'info' as const }

const tableBindProps = computed(() => ({
    tableName: 'pickinglistTable',
    rowKey: 'id',
    hideSelection: true,
    hideIndex: false,
    showPagination: true,
    pageSizes: [10, 20, 30, 50, 100],
    apiObj: api.pickingList,
    apiExportObj: api.pickingListExport,
    params: formInline.value,
    column: columns,
    hideExport: !hasBtnPermission('Export'),
    hideImport: true,
}))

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
</script>
