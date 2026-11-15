<template>
    <div class="lycontainer">
        <el-card class="tableSelect" shadow="hover">
            <lySearchBar :model="searchForm" @search="handleSearch" @reset="handleReset">
                <el-form-item label="关键词">
                    <el-input
                        v-model="searchForm.search"
                        placeholder="库位名称/商品编码/盘点批次"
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
            </lySearchBar>
        </el-card>

        <el-card class="lytable" shadow="hover">
            <ly-table
                ref="tableref"
                tableName="cyclecountTable"
                :apiObj="api.cyclecountList"
                :apiExportObj="api.cyclecountExport"
                :params="searchForm"
                :column="columns"
                :pageSize="100"
                :pageSizes="[50, 100, 200, 500]"
                :showSelectable="true"
                :showSequence="true"
                :hideExport="false"
                :hideImport="true"
            >
                <template #topbar>
                    <el-button
                        type="primary"
                        icon="Plus"
                        :loading="generating"
                        @click="handleGenerate"
                        v-auth="'Generate'"
                    >
                        生成动态盘点表
                    </el-button>
                    <el-button
                        type="success"
                        icon="Check"
                        :loading="confirming"
                        @click="handleConfirm"
                        v-auth="'Confirm'"
                    >
                        确认结果
                    </el-button>
                </template>

                <template #physical_inventory="scope">
                    <el-input-number
                        v-model="scope.row.physical_inventory"
                        :min="0"
                        :precision="0"
                        controls-position="right"
                        size="small"
                        style="width: 130px"
                    />
                </template>

                <template #difference="scope">
                    <el-tag :type="getDiffTagType(calcDiff(scope.row))" size="small">
                        {{ formatDiff(calcDiff(scope.row)) }}
                    </el-tag>
                </template>

                <template #default>
                    <el-table-column label="操作" width="100" fixed="right" align="center">
                        <template #default="scope">
                            <span
                                class="table-operate-btn"
                                @click="handleResetRow(scope.row)"
                                v-auth="'Reset'"
                            >
                                复盘
                            </span>
                        </template>
                    </el-table-column>
                </template>
            </ly-table>
        </el-card>
    </div>
</template>

<script setup lang="ts" name="cyclecount">
import { ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import lySearchBar from '@/components/lySearchBar.vue'
import type LyTable from '@/components/lyTable/index.vue'
import type { CrudColumn } from '@/types/crud'
import api, { type CyclecountItem } from './api'

const tableref = ref<InstanceType<typeof LyTable> | null>(null)
const generating = ref(false)
const confirming = ref(false)

const searchForm = ref({
    search: '',
    bin_name: '',
    goods_code: '',
})

const columns: CrudColumn[] = [
    { label: '库位名称', prop: 'bin_name', minWidth: 130 },
    { label: '商品编码', prop: 'goods_code', minWidth: 140 },
    { label: '现有数量', prop: 'goods_qty', width: 110 },
    { label: '实盘数量', prop: 'physical_inventory', width: 165 },
    { label: '差异', prop: 'difference', width: 110 },
    { label: '盘点批次', prop: 't_code', minWidth: 140 },
    { label: '盘点日期', prop: 'count_date', width: 120 },
    { label: '盘点人', prop: 'creater', width: 110 },
]

function calcDiff(row: CyclecountItem): number {
    return Number(row.physical_inventory ?? 0) - Number(row.goods_qty ?? 0)
}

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
    searchForm.value = { search: '', bin_name: '', goods_code: '' }
    tableref.value?.reload({ ...searchForm.value })
}

async function handleGenerate() {
    generating.value = true
    try {
        const res = await api.cyclecountGenerate()
        if (res.code === 2000) {
            ElMessage.success(res.msg || '生成动态盘点表成功')
            tableref.value?.reload()
        } else {
            ElMessage.warning(res.msg || '生成失败')
        }
    } finally {
        generating.value = false
    }
}

async function handleResetRow(row: CyclecountItem) {
    const res = await api.cyclecountReset(row.id)
    if (res.code === 2000) {
        row.physical_inventory = 0
        row.difference = 0
        ElMessage.success('已重置该行盘点数量')
    } else {
        ElMessage.warning(res.msg || '复盘失败')
    }
}

async function handleConfirm() {
    const rows = (tableref.value?.tableData || []) as unknown as CyclecountItem[]
    if (!rows.length) {
        ElMessage.warning('当前没有可确认的动态盘点数据')
        return
    }
    try {
        await ElMessageBox.confirm(
            `确认提交当前 ${rows.length} 条动态盘点结果并写入盘点记录？`,
            '确认盘点结果',
            { type: 'warning', confirmButtonText: '确认', cancelButtonText: '取消' }
        )
    } catch {
        return
    }

    confirming.value = true
    try {
        const payload = rows.map((row) => ({
            id: row.id,
            physical_inventory: Number(row.physical_inventory ?? 0),
        }))
        const res = await api.cyclecountConfirm(payload)
        if (res.code === 2000) {
            ElMessage.success(res.msg || '盘点确认成功')
            tableref.value?.reload()
        } else {
            ElMessage.warning(res.msg || '盘点确认失败')
        }
    } finally {
        confirming.value = false
    }
}
</script>
