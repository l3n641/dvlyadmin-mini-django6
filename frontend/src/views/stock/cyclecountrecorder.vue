<template>
    <div class="lycontainer">
        <el-card class="tableSelect" shadow="hover">
            <lySearchBar :model="searchForm" @search="handleSearch" @reset="handleReset">
                <el-form-item label="关键词">
                    <el-input
                        v-model="searchForm.search"
                        placeholder="库位名称/商品编码/盘点人"
                        clearable
                        @keyup.enter="handleSearch"
                    />
                </el-form-item>
                <el-form-item label="库位名称">
                    <el-input
                        v-model="searchForm.bin_name"
                        placeholder="请输入库位名称"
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
                <el-form-item label="盘点日期">
                    <el-date-picker
                        v-model="searchForm.count_date"
                        type="date"
                        value-format="YYYY-MM-DD"
                        placeholder="选择盘点日期"
                        clearable
                    />
                </el-form-item>
            </lySearchBar>
        </el-card>

        <el-card class="lytable" shadow="hover">
            <ly-table
                ref="tableref"
                tableName="cyclecountRecorderTable"
                :apiObj="api.cyclecountRecorderList"
                :apiExportObj="api.cyclecountRecorderExport"
                :params="searchForm"
                :column="columns"
                :showSelectable="true"
                :showSequence="true"
                :hideExport="false"
                :hideImport="true"
            >
                <template #difference="scope">
                    <el-tag :type="getDiffTagType(Number(scope.row.difference || 0))" size="small">
                        {{ formatDiff(Number(scope.row.difference || 0)) }}
                    </el-tag>
                </template>
            </ly-table>
        </el-card>
    </div>
</template>

<script setup lang="ts" name="cyclecountrecorder">
import { ref } from 'vue'
import lySearchBar from '@/components/lySearchBar.vue'
import type LyTable from '@/components/lyTable/index.vue'
import type { CrudColumn } from '@/types/crud'
import api from './api'

const tableref = ref<InstanceType<typeof LyTable> | null>(null)

const searchForm = ref({
    search: '',
    bin_name: '',
    goods_code: '',
    count_date: '',
})

const columns: CrudColumn[] = [
    { label: '库位名称', prop: 'bin_name', minWidth: 130 },
    { label: '商品编码', prop: 'goods_code', minWidth: 140 },
    { label: '现有数量', prop: 'goods_qty', width: 105 },
    { label: '实盘数量', prop: 'physical_inventory', width: 105 },
    { label: '差异', prop: 'difference', width: 100 },
    { label: '盘点批次', prop: 't_code', minWidth: 140 },
    { label: '盘点日期', prop: 'count_date', width: 115 },
    { label: '盘点人', prop: 'creater', width: 110 },
    { label: '创建时间', prop: 'create_datetime', width: 165 },
    { label: '盘点时间', prop: 'update_datetime', width: 165 },
]

function formatDiff(diff: number): string {
    return diff > 0 ? `+${diff}` : String(diff)
}

function getDiffTagType(diff: number): 'info' | 'warning' | 'danger' {
    if (diff === 0) return 'info'
    return diff > 0 ? 'warning' : 'danger'
}

function handleSearch() {
    tableref.value?.reload({ ...searchForm.value })
}

function handleReset() {
    searchForm.value = { search: '', bin_name: '', goods_code: '', count_date: '' }
    tableref.value?.reload({ ...searchForm.value })
}
</script>
