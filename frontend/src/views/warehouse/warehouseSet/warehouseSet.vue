<template>
    <div :class="{'ly-is-full': isFull}" class="lycontainer">
        <el-card class="tableSelect" ref="tableSelect" shadow="hover" v-if="crudOptions.searchBar.showSearchBar">
            <lySearchBar :model="formInline" @search="search" @reset="handleEdit(null, 'reset')">
                <template #default>
                    <el-form-item label="仓库名称">
                        <el-input v-model.trim="formInline.warehouse_name" maxlength="45" clearable style="width: 160px" placeholder="请输入仓库名称" />
                    </el-form-item>
                    <el-form-item label="所在城市">
                        <el-input v-model.trim="formInline.warehouse_city" maxlength="60" clearable style="width: 150px" placeholder="请输入所在城市" />
                    </el-form-item>
                    <el-form-item label="负责人">
                        <el-input v-model.trim="formInline.warehouse_manager" maxlength="60" clearable style="width: 150px" placeholder="请输入负责人" />
                    </el-form-item>
                    <el-form-item label="发布状态">
                        <el-select v-model="formInline.is_published" clearable placeholder="全部" style="width: 120px">
                            <el-option label="已发布" :value="true" />
                            <el-option label="未发布" :value="false" />
                        </el-select>
                    </el-form-item>
                </template>
            </lySearchBar>
        </el-card>
        <el-card class="lytable" shadow="hover">
            <ly-table v-bind="tableBindProps" ref="tableref" @selection-change="selectionChange">
                <template v-slot:topbar>
                    <el-button type="primary" icon="Plus" @click="handleAddClick" v-auth="'Create'">新增仓库</el-button>
                    <el-button type="danger" plain icon="Delete" :disabled="selection.length === 0" title="批量删除" @click="batch_del" v-auth="'Delete'"></el-button>
                </template>
                <template #square_measure="scope">
                    <span>{{ scope.row.square_measure || '-' }}</span>
                </template>
                <template #is_published="scope">
                    <el-tag v-if="scope.row.is_published" type="success" effect="light">已发布</el-tag>
                    <el-tag v-else type="info" effect="plain">未发布</el-tag>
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
                        <span class="table-operate-btn" @click="handleEdit(scope.row, 'edit')" v-auth="'Update'">编辑</span>
                        <span v-if="!scope.row.is_published" class="table-operate-btn warning" @click="handleEdit(scope.row, 'publish')" v-auth="'Publish'">发布仓库</span>
                        <span v-else class="table-operate-btn warning" @click="handleEdit(scope.row, 'recall')" v-auth="'Publish'">撤回仓库</span>
                        <span class="table-operate-btn delete" @click="handleEdit(scope.row, 'delete')" v-auth="'Delete'">删除</span>
                    </template>
                </el-table-column>
            </ly-table>
        </el-card>
        <saveDialog ref="saveDialogRef" @refreshData="getData" v-if="isDialogVisible" @closed="isDialogVisible = false" />
        <publishDialog ref="publishDialogRef" @refreshData="getData" v-if="isPublishVisible" @closed="isPublishVisible = false" />
    </div>
</template>

<script setup lang="ts" name="warehouseSet">
    import { ref, nextTick, computed } from 'vue'
    import { ElMessage, ElMessageBox } from 'element-plus'
    import saveDialog from "./components/moduleSave.vue"
    import publishDialog from "./components/publishDialog.vue"
    import lySearchBar from '@/components/lySearchBar.vue'
    import { createCrudConfig } from './crud'
    import type { Warehouse } from './api'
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
    const isPublishVisible = ref(false)
    const formInline = ref<{
        warehouse_name?: string
        warehouse_city?: string
        warehouse_manager?: string
        is_published?: boolean
    }>({})
    const tableref = ref<InstanceType<typeof LyTable> | null>(null)
    const saveDialogRef = ref<InstanceType<typeof saveDialog> | null>(null)
    const publishDialogRef = ref<InstanceType<typeof publishDialog> | null>(null)
    const selection = ref<Warehouse[]>([])

    function selectionChange(selections: Warehouse[]) {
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
            saveDialogRef.value?.handleOpen(null, "add")
        })
    }

    function batch_del() {
        ElMessageBox.confirm(`确定删除选中的 ${selection.value.length} 个仓库吗？`, '提示', {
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

    const handleEdit = (row: Warehouse | null, flag: 'edit' | 'publish' | 'recall' | 'delete' | 'reset') => {
        switch (flag) {
            case 'edit':
                isDialogVisible.value = true
                nextTick(() => {
                    saveDialogRef.value?.handleOpen(row, "edit")
                })
                break
            case 'publish':
                if (!row) break
                isPublishVisible.value = true
                nextTick(() => {
                    publishDialogRef.value?.handleOpen(row)
                })
                break
            case 'recall':
                if (!row) break
                ElMessageBox.confirm(`确定撤回仓库【${row.warehouse_name}】的发布状态吗？`, "提示", {
                    closeOnClickModal: false,
                    type: "warning"
                }).then(() => {
                    crudOptions.value.request.publish({ id: row.id, is_published: false }).then((res) => {
                        if (res.code == 2000) {
                            ElMessage.success(res.msg)
                            getData()
                        } else {
                            ElMessage.warning(res.msg)
                        }
                    })
                }).catch(() => {})
                break
            case 'delete':
                if (!row) break
                ElMessageBox.confirm(`您确定要删除仓库【${row.warehouse_name}】吗？`, "警告", {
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
</script>
