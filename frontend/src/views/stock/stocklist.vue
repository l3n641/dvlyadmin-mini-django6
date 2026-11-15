<template>
    <div class="lycontainer">
        <el-card class="tableSelect" shadow="hover">
            <lySearchBar :model="searchForm" @search="handleSearch" @reset="handleReset">
                <el-form-item label="关键词">
                    <el-input
                        v-model="searchForm.search"
                        placeholder="商品编码/描述/供应商"
                        clearable
                        @keyup.enter="handleSearch"
                    />
                </el-form-item>
                <el-form-item label="商品编码">
                    <el-input
                        v-model="searchForm.goods_code"
                        placeholder="请输入商品编码"
                        clearable
                        @keyup.enter="handleSearch"
                    />
                </el-form-item>
                <el-form-item label="供应商">
                    <el-input
                        v-model="searchForm.supplier"
                        placeholder="请输入供应商"
                        clearable
                        @keyup.enter="handleSearch"
                    />
                </el-form-item>
            </lySearchBar>
        </el-card>

        <el-card class="lytable" shadow="hover">
            <ly-table
                ref="tableref"
                tableName="stockListTable"
                :apiObj="api.stocklistList"
                :apiExportObj="api.stocklistExport"
                :params="searchForm"
                :column="columns"
                :showSelectable="true"
                :showSequence="true"
                :hideExport="false"
                :hideImport="true"
            >
                <template #topbar>
                    <el-button type="primary" icon="Refresh" :loading="syncing" @click="handleSync" v-auth="'Sync'">
                        同步库存
                    </el-button>
                </template>
            </ly-table>
        </el-card>
    </div>
</template>

<script setup lang="ts" name="stocklist">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import lySearchBar from '@/components/lySearchBar.vue'
import type LyTable from '@/components/lyTable/index.vue'
import type { CrudColumn } from '@/types/crud'
import api from './api'

const tableref = ref<InstanceType<typeof LyTable> | null>(null)
const syncing = ref(false)

const searchForm = ref({
    search: '',
    goods_code: '',
    supplier: '',
})

const columns: CrudColumn[] = [
    { label: '商品编码', prop: 'goods_code', minWidth: 140, fixed: 'left' },
    { label: '商品描述', prop: 'goods_desc', minWidth: 160 },
    { label: '总库存', prop: 'goods_qty', width: 95 },
    { label: '现有库存', prop: 'on_hand_stock', width: 95 },
    { label: '可下单库存', prop: 'can_order_stock', width: 105 },
    { label: '已下单库存', prop: 'ordered_stock', width: 105 },
    { label: '质检库存', prop: 'inspect_stock', width: 95 },
    { label: '锁货库存', prop: 'hold_stock', width: 95 },
    { label: '破损库存', prop: 'damage_stock', width: 95 },
    { label: '到货通知库存', prop: 'asn_stock', width: 115 },
    { label: '发货通知库存', prop: 'dn_stock', width: 115 },
    { label: '预卸货库存', prop: 'pre_load_stock', width: 105 },
    { label: '预分拣库存', prop: 'pre_sort_stock', width: 105 },
    { label: '已分拣库存', prop: 'sorted_stock', width: 105 },
    { label: '拣货库存', prop: 'pick_stock', width: 95 },
    { label: '已拣货库存', prop: 'picked_stock', width: 105 },
    { label: '欠货库存', prop: 'back_order_stock', width: 95 },
    { label: '供应商', prop: 'supplier', minWidth: 130 },
    { label: '更新时间', prop: 'update_datetime', width: 165 },
]

function handleSearch() {
    tableref.value?.reload({ ...searchForm.value })
}

function handleReset() {
    searchForm.value = { search: '', goods_code: '', supplier: '' }
    tableref.value?.reload({ ...searchForm.value })
}

async function handleSync() {
    syncing.value = true
    try {
        const res = await api.stocklistSync()
        if (res.code === 2000) {
            ElMessage.success(res.msg || '同步成功')
            tableref.value?.reload()
        } else {
            ElMessage.warning(res.msg || '同步失败')
        }
    } finally {
        syncing.value = false
    }
}
</script>
