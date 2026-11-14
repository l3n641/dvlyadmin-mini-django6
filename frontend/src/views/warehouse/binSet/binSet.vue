<template>
    <div :class="{'ly-is-full': isFull}" class="lycontainer">
        <el-card class="tableSelect" ref="tableSelect" shadow="hover" v-if="crudOptions.searchBar.showSearchBar">
            <lySearchBar :model="formInline" @search="search" @reset="handleEdit(null, 'reset')">
                <template #default>
                    <el-form-item label="所属仓库">
                        <el-select v-model="formInline.warehouse" clearable filterable placeholder="全部仓库" style="width: 160px" @change="search">
                            <el-option
                                v-for="item in warehouseList"
                                :key="item.id"
                                :label="item.warehouse_name"
                                :value="item.id"
                            />
                        </el-select>
                    </el-form-item>
                    <el-form-item label="库位名称">
                        <el-input v-model.trim="formInline.bin_name" maxlength="60" clearable style="width: 150px" placeholder="请输入库位名称" />
                    </el-form-item>
                    <el-form-item label="库位尺寸">
                        <el-select v-model="formInline.bin_size" clearable filterable placeholder="全部尺寸" style="width: 150px" @change="search">
                            <el-option
                                v-for="item in binSizeList"
                                :key="item.id"
                                :label="item.bin_size"
                                :value="item.bin_size"
                            />
                        </el-select>
                    </el-form-item>
                    <el-form-item label="库位属性">
                        <el-select v-model="formInline.bin_property" clearable filterable placeholder="全部属性" style="width: 140px" @change="search">
                            <el-option
                                v-for="item in binPropertyList"
                                :key="item.id"
                                :label="item.bin_property"
                                :value="item.bin_property"
                            />
                        </el-select>
                    </el-form-item>
                    <el-form-item label="空库位标识">
                        <el-select v-model="formInline.empty_label" clearable placeholder="全部" style="width: 110px" @change="search">
                            <el-option label="是" :value="true" />
                            <el-option label="否" :value="false" />
                        </el-select>
                    </el-form-item>
                </template>
            </lySearchBar>
        </el-card>
        <el-card class="lytable" shadow="hover">
            <ly-table v-bind="tableBindProps" ref="tableref" @selection-change="selectionChange">
                <template v-slot:topbar>
                    <el-button type="primary" icon="Plus" @click="handleAddClick" v-auth="'Create'">新增库位</el-button>
                    <el-button type="danger" plain icon="Delete" :disabled="selection.length === 0" title="批量删除" @click="batch_del" v-auth="'Delete'"></el-button>
                </template>
                <template #bin_property="scope">
                    <el-tag :type="getPropertyTagType(scope.row.bin_property)" effect="light">
                        {{ scope.row.bin_property }}
                    </el-tag>
                </template>
                <template #empty_label="scope">
                    <el-tag v-if="scope.row.empty_label" type="success" effect="plain">是</el-tag>
                    <el-tag v-else type="warning" effect="plain">否</el-tag>
                </template>
                <el-table-column label="操作" :fixed="crudOptions.rowHandle.fixed" :width="crudOptions.rowHandle.width">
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
                        <span class="table-operate-btn" @click="handleEdit(scope.row, 'print')">打印标签</span>
                        <span class="table-operate-btn" @click="handleEdit(scope.row, 'edit')" v-auth="'Update'">编辑</span>
                        <span class="table-operate-btn delete" @click="handleEdit(scope.row, 'delete')" v-auth="'Delete'">删除</span>
                    </template>
                </el-table-column>
            </ly-table>
        </el-card>
        <saveDialog ref="saveDialogRef" @refreshData="handleRefresh" v-if="isDialogVisible" @closed="isDialogVisible = false" />
        <printLabelDialog ref="printDialogRef" v-if="isPrintVisible" @closed="isPrintVisible = false" />
    </div>
</template>

<script setup lang="ts" name="binSet">
    import { ref, onMounted, nextTick, computed } from 'vue'
    import { ElMessage, ElMessageBox } from 'element-plus'
    import saveDialog from "./components/moduleSave.vue"
    import printLabelDialog from "./components/printLabelDialog.vue"
    import lySearchBar from '@/components/lySearchBar.vue'
    import { createCrudConfig } from './crud'
    import type { BinSet, BinSetOptionsData } from './api'
    import type { Id } from '@/types/api'
    import type LyTable from '@/components/lyTable/index.vue'
    import { useUserState } from '@/store/userState'
    import { useRoute } from 'vue-router'

    const route = useRoute()
    const userState = useUserState()

    const crudOptions = ref(createCrudConfig().crudOptions)

    const hasBtnPermission = (btnCode: string) => {
        return userState.hasButtonPermission(route.name as string, btnCode)
    }

    const isFull = ref(false)
    const isDialogVisible = ref(false)
    const isPrintVisible = ref(false)
    const formInline = ref<{
        warehouse?: Id
        bin_name?: string
        bin_size?: string
        bin_property?: string
        empty_label?: boolean
    }>({})
    const tableref = ref<InstanceType<typeof LyTable> | null>(null)
    const saveDialogRef = ref<InstanceType<typeof saveDialog> | null>(null)
    const printDialogRef = ref<InstanceType<typeof printLabelDialog> | null>(null)
    const selection = ref<BinSet[]>([])

    const warehouseList = ref<NonNullable<BinSetOptionsData['warehouse_list']>>([])
    const binSizeList = ref<NonNullable<BinSetOptionsData['bin_size_list']>>([])
    const binPropertyList = ref<NonNullable<BinSetOptionsData['bin_property_list']>>([])

    const getPropertyTagType = (prop: string): 'success' | 'danger' | 'warning' | 'info' | 'primary' => {
        if (prop === '正常库位') return 'success'
        if (prop === '破损') return 'danger'
        if (prop === '质检') return 'warning'
        if (prop === '锁货') return 'info'
        return 'primary'
    }

    const loadOptions = async () => {
        const res = await crudOptions.value.request.options()
        if (res.code == 2000 && res.data) {
            warehouseList.value = res.data.warehouse_list || []
            binSizeList.value = res.data.bin_size_list || []
            binPropertyList.value = res.data.bin_property_list || []
        }
    }

    function selectionChange(selections: BinSet[]) {
        selection.value = selections
    }

    const tableBindProps = computed(() => ({
        ...crudOptions.value.table,
        ...crudOptions.value.pagination,
        apiObj: crudOptions.value.request.list,
        apiImportObj: crudOptions.value.request.import,
        apiExportObj: crudOptions.value.request.export,
        apiTemplateObj: crudOptions.value.request.dltemplate,
        params: formInline.value,
        column: crudOptions.value.columns,
        hideExport: !hasBtnPermission('Export'),
        hideImport: !hasBtnPermission('Import')
    }))

    const setFull = () => {
        isFull.value = !isFull.value
        window.dispatchEvent(new Event('resize'))
    }

    const handleAddClick = () => {
        isDialogVisible.value = true
        nextTick(() => {
            saveDialogRef.value?.handleOpen(null, "add", formInline.value.warehouse || '')
        })
    }

    function batch_del() {
        ElMessageBox.confirm(`确定删除选中的 ${selection.value.length} 个库位吗？`, '提示', {
            confirmButtonText: "确定",
            cancelButtonText: "取消",
            type: 'warning'
        }).then(() => {
            const ids = selection.value.map(item => item.id)
            crudOptions.value.request.del({ id: ids }).then((res) => {
                if (res.code == 2000) {
                    search()
                    ElMessage.success("删除成功")
                } else {
                    ElMessage.warning(res.msg)
                }
            })
        }).catch(() => {})
    }

    const handleEdit = (row: BinSet | null, flag: 'print' | 'edit' | 'delete' | 'reset') => {
        switch (flag) {
            case 'print':
                if (!row) break
                isPrintVisible.value = true
                nextTick(() => {
                    printDialogRef.value?.handleOpen(row)
                })
                break
            case 'edit':
                isDialogVisible.value = true
                nextTick(() => {
                    saveDialogRef.value?.handleOpen(row, "edit")
                })
                break
            case 'delete':
                if (!row) break
                ElMessageBox.confirm(`您确定要删除库位【${row.bin_name}】吗？`, "警告", {
                    closeOnClickModal: false,
                    type: "warning"
                }).then(() => {
                    crudOptions.value.request.del({ id: row.id }).then((res) => {
                        if (res.code == 2000) {
                            ElMessage.success(res.msg)
                            search()
                        } else {
                            ElMessage.warning(res.msg)
                        }
                    })
                }).catch(() => {})
                break
            case 'reset':
                formInline.value = {}
                search()
                break
        }
    }

    const search = () => {
        tableref.value?.reload(formInline.value)
    }

    const getData = () => {
        tableref.value?.getData()
    }

    const handleRefresh = () => {
        loadOptions()
        getData()
    }

    onMounted(() => {
        loadOptions()
    })
</script>
