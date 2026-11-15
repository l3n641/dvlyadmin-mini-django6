<template>
    <div class="lycontainer">
        <el-card class="tableSelect" shadow="hover">
            <lySearchBar :model="searchForm" @search="handleSearch" @reset="handleReset">
                <el-form-item label="关键词">
                    <el-input
                        v-model="searchForm.search"
                        placeholder="库位名称/商品编码/ASN"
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
                tableName="stockBinListTable"
                :apiObj="api.stockbinlistList"
                :apiExportObj="api.stockbinlistExport"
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
                <template #default>
                    <el-table-column label="操作" width="110" fixed="right" align="center">
                        <template #default="scope">
                            <span
                                class="table-operate-btn"
                                @click="handleMove(scope.row)"
                                v-auth="'MoveToBin'"
                            >
                                移库
                            </span>
                        </template>
                    </el-table-column>
                </template>
            </ly-table>
        </el-card>

        <moveToBinDialog ref="moveDialogRef" @success="handleMoveSuccess" />
    </div>
</template>

<script setup lang="ts" name="stockbinlist">
import { ref } from 'vue'
import lySearchBar from '@/components/lySearchBar.vue'
import type LyTable from '@/components/lyTable/index.vue'
import type { CrudColumn } from '@/types/crud'
import api, { getBinPropertyTagType, type StockBinItem } from './api'
import moveToBinDialog from './components/moveToBinDialog.vue'

const tableref = ref<InstanceType<typeof LyTable> | null>(null)
const moveDialogRef = ref<InstanceType<typeof moveToBinDialog> | null>(null)

const searchForm = ref({
    search: '',
    bin_name: '',
    goods_code: '',
    bin_property: '',
})

const columns: CrudColumn[] = [
    { label: '库位名称', prop: 'bin_name', minWidth: 130, fixed: 'left' },
    { label: '商品编码', prop: 'goods_code', minWidth: 140 },
    { label: '商品描述', prop: 'goods_desc', minWidth: 160 },
    { label: '库位数量', prop: 'goods_qty', width: 100 },
    { label: '拣货数量', prop: 'pick_qty', width: 100 },
    { label: '已拣货数量', prop: 'picked_qty', width: 105 },
    { label: '库位尺寸', prop: 'bin_size', width: 110 },
    { label: '库位属性', prop: 'bin_property', width: 115 },
    { label: 'ASN单号', prop: 'asn_code', minWidth: 140 },
    { label: '创建人', prop: 'creater', width: 110 },
    { label: '更新时间', prop: 'update_datetime', width: 165 },
]

function handleSearch() {
    tableref.value?.reload({ ...searchForm.value })
}

function handleReset() {
    searchForm.value = { search: '', bin_name: '', goods_code: '', bin_property: '' }
    tableref.value?.reload({ ...searchForm.value })
}

function handleMove(row: StockBinItem) {
    moveDialogRef.value?.open(row)
}

function handleMoveSuccess() {
    tableref.value?.reload()
}
</script>
