<template>
    <div :class="{ 'ly-is-full': isFull }" class="lycontainer">
        <el-card class="tableSelect" shadow="hover">
            <lySearchBar :model="formInline" @search="search" @reset="handleReset">
                <template #default>
                    <el-form-item label="发货单号">
                        <el-input v-model.trim="formInline.dn_code" maxlength="60" clearable style="width: 160px" placeholder="请输入发货单号" />
                    </el-form-item>
                    <el-form-item label="商品编码">
                        <el-input v-model.trim="formInline.goods_code" maxlength="60" clearable style="width: 150px" placeholder="请输入商品编码" />
                    </el-form-item>
                    <el-form-item label="商品描述">
                        <el-input v-model.trim="formInline.goods_desc" maxlength="60" clearable style="width: 150px" placeholder="请输入商品描述" />
                    </el-form-item>
                    <el-form-item label="客户">
                        <el-input v-model.trim="formInline.customer" maxlength="60" clearable style="width: 150px" placeholder="请输入客户名称" />
                    </el-form-item>
                </template>
            </lySearchBar>
        </el-card>
        <el-card class="lytable" shadow="hover">
            <ly-table v-bind="tableBindProps" ref="tableref" @selection-change="selectionChange">
                <template v-slot:topbar>
                    <el-button type="primary" plain icon="Refresh" @click="getData">刷新</el-button>
                    <el-button
                        v-if="showDeleteBackOrder"
                        type="danger"
                        plain
                        icon="Delete"
                        :disabled="selection.length === 0"
                        title="批量删除欠货订单"
                        @click="batchDelBackOrder"
                        v-auth="'Delete'"
                    />
                </template>
                <template #dn_status="scope">
                    <el-tag :type="getStatusInfo(scope.row.dn_status).type" size="small">
                        {{ getStatusInfo(scope.row.dn_status).label }}
                    </el-tag>
                </template>
                <template #goods_image="scope">
                    <ly-image
                        v-if="scope.row.goods_image"
                        :src="scope.row.goods_image"
                        :preview-src-list="[scope.row.goods_image]"
                        fit="cover"
                        preview-teleported
                        hide-on-click-modal
                        style="width: 46px; height: 46px; border-radius: 4px; display: block;"
                    />
                    <span v-else style="color: #909399; font-size: 12px;">暂无图片</span>
                </template>
                <template #goods_weight="scope">
                    {{ Number(scope.row.goods_weight || 0).toFixed(4) }}
                </template>
                <template #goods_volume="scope">
                    {{ Number(scope.row.goods_volume || 0).toFixed(4) }}
                </template>
                <template #goods_cost="scope">
                    {{ Number(scope.row.goods_cost || 0).toFixed(2) }}
                </template>
                <template #delivery_shortage_qty="scope">
                    <el-tag v-if="scope.row.delivery_shortage_qty > 0" type="danger" size="small">
                        {{ scope.row.delivery_shortage_qty }}
                    </el-tag>
                    <span v-else>0</span>
                </template>
                <template #delivery_more_qty="scope">
                    <el-tag v-if="scope.row.delivery_more_qty > 0" type="warning" size="small">
                        {{ scope.row.delivery_more_qty }}
                    </el-tag>
                    <span v-else>0</span>
                </template>
                <template #delivery_damage_qty="scope">
                    <el-tag v-if="scope.row.delivery_damage_qty > 0" type="danger" size="small">
                        {{ scope.row.delivery_damage_qty }}
                    </el-tag>
                    <span v-else>0</span>
                </template>
                <el-table-column v-if="showDeleteBackOrder" label="操作" fixed="right" width="110">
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
                        <span
                            class="table-operate-btn delete"
                            @click="handleDeleteBackOrder(scope.row)"
                            v-auth="'Delete'"
                        >
                            删除欠货单
                        </span>
                    </template>
                </el-table-column>
            </ly-table>
        </el-card>
    </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import lySearchBar from '@/components/lySearchBar.vue'
import type LyTable from '@/components/lyTable/index.vue'
import type { CrudColumn } from '@/types/crud'
import { useUserState } from '@/store/userState'
import { useRoute } from 'vue-router'
import api, { DN_STATUS_MAP, type DnDetailItem } from '../api'
import { useOutboundAutoRefresh } from '../useOutboundAutoRefresh'

interface Props {
    tableName: string
    columns: CrudColumn[]
    fixedParams: Record<string, unknown>
    showDeleteBackOrder?: boolean
}

const props = withDefaults(defineProps<Props>(), {
    showDeleteBackOrder: false,
})

const route = useRoute()
const userState = useUserState()
const hasBtnPermission = (btnCode: string) => userState.hasButtonPermission(route.name as string, btnCode)

const isFull = ref(false)
const tableref = ref<InstanceType<typeof LyTable> | null>(null)
const selection = ref<DnDetailItem[]>([])

const formInline = ref<{
    dn_code?: string
    goods_code?: string
    goods_desc?: string
    customer?: string
}>({})

const queryParams = computed(() => ({
    ...props.fixedParams,
    ...formInline.value,
}))

const getStatusInfo = (status: number) => {
    return DN_STATUS_MAP[status] || { label: '未知', type: 'info' as const }
}

const selectionChange = (rows: DnDetailItem[]) => {
    selection.value = rows
}

const tableBindProps = computed(() => ({
    tableName: props.tableName,
    rowKey: 'id',
    hideSelection: !props.showDeleteBackOrder,
    hideIndex: false,
    showPagination: true,
    pageSizes: [10, 20, 30, 50, 100],
    apiObj: api.dnDetailList,
    apiExportObj: api.dnDetailExport,
    params: queryParams.value,
    column: props.columns,
    hideExport: !hasBtnPermission('Export'),
    hideImport: true,
}))

const setFull = () => {
    isFull.value = !isFull.value
    window.dispatchEvent(new Event('resize'))
}

const search = () => {
    tableref.value?.reload(queryParams.value)
}

const getData = () => {
    tableref.value?.getData()
}

useOutboundAutoRefresh(getData)

const handleReset = () => {
    formInline.value = {}
    tableref.value?.reload({ ...props.fixedParams })
}

const handleDeleteBackOrder = (row: DnDetailItem) => {
    ElMessageBox.confirm(`确定删除欠货订单【${row.dn_code}】中的商品【${row.goods_code}】吗？`, '删除欠货订单', {
        type: 'warning',
    }).then(async () => {
        const res = await api.dnDetailDel({ id: row.id })
        if (res.code === 2000) {
            ElMessage.success(res.msg || '删除欠货订单成功')
            search()
        } else {
            ElMessage.error(res.msg || '删除失败')
        }
    }).catch(() => {})
}

const batchDelBackOrder = () => {
    if (selection.value.length === 0) return
    ElMessageBox.confirm(`确定删除选中的 ${selection.value.length} 条欠货订单明细吗？`, '提示', {
        type: 'warning',
    }).then(async () => {
        const ids = selection.value.map((item) => item.id)
        const res = await api.dnDetailDel({ id: ids })
        if (res.code === 2000) {
            ElMessage.success(res.msg || '批量删除成功')
            search()
        } else {
            ElMessage.error(res.msg || '批量删除失败')
        }
    }).catch(() => {})
}
</script>
