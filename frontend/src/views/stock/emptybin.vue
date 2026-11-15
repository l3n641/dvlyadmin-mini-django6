<template>
    <div class="lycontainer">
        <el-card class="tableSelect" shadow="hover">
            <lySearchBar :model="searchForm" @search="handleSearch" @reset="handleReset">
                <el-form-item label="关键词">
                    <el-input
                        v-model="searchForm.search"
                        placeholder="库位名称/尺寸/属性"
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
                <el-form-item label="库位属性">
                    <el-input
                        v-model="searchForm.bin_property"
                        placeholder="请输入库位属性"
                        clearable
                        @keyup.enter="handleSearch"
                    />
                </el-form-item>
            </lySearchBar>
        </el-card>

        <el-card class="lytable" shadow="hover">
            <ly-table
                ref="tableref"
                tableName="emptyBinTable"
                :apiObj="api.emptybinList"
                :apiExportObj="api.emptybinExport"
                :params="searchForm"
                :column="columns"
                :showSelectable="true"
                :showSequence="true"
                :hideExport="false"
                :hideImport="true"
            >
                <template #bin_property="scope">
                    <el-tag :type="getBinPropertyTagType(scope.row.bin_property)">
                        {{ scope.row.bin_property || '-' }}
                    </el-tag>
                </template>
                <template #empty_label="scope">
                    <el-tag :type="scope.row.empty_label ? 'success' : 'info'">
                        {{ scope.row.empty_label ? '是' : '否' }}
                    </el-tag>
                </template>
            </ly-table>
        </el-card>
    </div>
</template>

<script setup lang="ts" name="emptybin">
import { ref } from 'vue'
import lySearchBar from '@/components/lySearchBar.vue'
import type LyTable from '@/components/lyTable/index.vue'
import type { CrudColumn } from '@/types/crud'
import api, { getBinPropertyTagType } from './api'

const tableref = ref<InstanceType<typeof LyTable> | null>(null)

const searchForm = ref({
    search: '',
    bin_name: '',
    bin_property: '',
})

const columns: CrudColumn[] = [
    { label: '库位名称', prop: 'bin_name', minWidth: 140 },
    { label: '库位尺寸', prop: 'bin_size', width: 130 },
    { label: '库位属性', prop: 'bin_property', width: 130 },
    { label: '空库位标识', prop: 'empty_label', width: 110 },
    { label: '创建人', prop: 'creater', width: 120 },
    { label: '创建时间', prop: 'create_datetime', width: 170 },
    { label: '更新时间', prop: 'update_datetime', width: 170 },
]

function handleSearch() {
    tableref.value?.reload({ ...searchForm.value })
}

function handleReset() {
    searchForm.value = { search: '', bin_name: '', bin_property: '' }
    tableref.value?.reload({ ...searchForm.value })
}
</script>
