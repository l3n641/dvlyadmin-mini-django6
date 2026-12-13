<template>
    <div :class="{ 'ly-is-full': isFull }" class="lycontainer">
        <el-card class="tableSelect" shadow="hover">
            <lySearchBar :model="formInline" @search="search" @reset="handleReset">
                <template #default>
                    <el-form-item label="ASN单号">
                        <el-input v-model.trim="formInline.asn_code" maxlength="60" clearable style="width: 160px" placeholder="请输入ASN单号" />
                    </el-form-item>
                    <el-form-item label="商品编码">
                        <el-input v-model.trim="formInline.goods_code" maxlength="60" clearable style="width: 150px" placeholder="请输入商品编码" />
                    </el-form-item>
                    <el-form-item label="商品描述">
                        <el-input v-model.trim="formInline.goods_desc" maxlength="60" clearable style="width: 150px" placeholder="请输入商品描述" />
                    </el-form-item>
                    <el-form-item label="供应商">
                        <el-input v-model.trim="formInline.supplier" maxlength="60" clearable style="width: 150px" placeholder="请输入供应商" />
                    </el-form-item>
                </template>
            </lySearchBar>
        </el-card>
        <el-card class="lytable" shadow="hover">
            <ly-table v-bind="tableBindProps" ref="tableref">
                <template v-slot:topbar>
                    <el-button type="primary" plain icon="Refresh" @click="getData">刷新</el-button>
                </template>
                <template #asn_status="scope">
                    <el-tag :type="getStatusInfo(scope.row.asn_status).type" size="small">
                        {{ getStatusInfo(scope.row.asn_status).label }}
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
                <template #purchase_price="scope">
                    {{ Number(scope.row.purchase_price || 0).toFixed(2) }}
                </template>
                <template #goods_cost="scope">
                    {{ Number(scope.row.goods_cost || 0).toFixed(2) }}
                </template>
                <el-table-column v-if="showPutaway" label="操作" fixed="right" width="110">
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
                            class="table-operate-btn"
                            @click="openPutaway(scope.row)"
                            v-auth="'MoveToBin'"
                        >
                            上架
                        </span>
                    </template>
                </el-table-column>
            </ly-table>
        </el-card>
        <moveToBinDialog
            ref="moveDialogRef"
            v-if="isMoveVisible"
            @refresh="getData"
            @closed="isMoveVisible = false"
        />
    </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick } from 'vue'
import lySearchBar from '@/components/lySearchBar.vue'
import type LyTable from '@/components/lyTable/index.vue'
import type { CrudColumn } from '@/types/crud'
import { useUserState } from '@/store/userState'
import { useRoute } from 'vue-router'
import api, { ASN_STATUS_MAP, type AsnDetailItem } from '../api'
import { useInboundAutoRefresh } from '../useInboundAutoRefresh'
import moveToBinDialog from './moveToBinDialog.vue'

interface Props {
    tableName: string
    columns: CrudColumn[]
    fixedParams: Record<string, unknown>
    showPutaway?: boolean
}

const props = withDefaults(defineProps<Props>(), {
    showPutaway: false,
})

const route = useRoute()
const userState = useUserState()
const hasBtnPermission = (btnCode: string) => userState.hasButtonPermission(route.name as string, btnCode)

const isFull = ref(false)
const isMoveVisible = ref(false)
const tableref = ref<InstanceType<typeof LyTable> | null>(null)
const moveDialogRef = ref<InstanceType<typeof moveToBinDialog> | null>(null)

const formInline = ref<{
    asn_code?: string
    goods_code?: string
    goods_desc?: string
    supplier?: string
}>({})

const queryParams = computed(() => ({
    ...props.fixedParams,
    ...formInline.value,
}))

const getStatusInfo = (status: number) => {
    return ASN_STATUS_MAP[status] || { label: '未知', type: 'info' as const }
}

const tableBindProps = computed(() => ({
    tableName: props.tableName,
    rowKey: 'id',
    hideSelection: true,
    hideIndex: false,
    showPagination: true,
    pageSizes: [10, 20, 30, 50, 100],
    apiObj: api.asnDetailList,
    apiExportObj: api.asnDetailExport,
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

useInboundAutoRefresh(getData)

const handleReset = () => {
    formInline.value = {}
    tableref.value?.reload({ ...props.fixedParams })
}

const openPutaway = (row: AsnDetailItem) => {
    isMoveVisible.value = true
    nextTick(() => {
        moveDialogRef.value?.open(row)
    })
}
</script>
