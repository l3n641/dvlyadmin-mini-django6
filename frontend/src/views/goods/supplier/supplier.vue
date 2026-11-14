<template>
    <div :class="{'ly-is-full': isFull}" class="lycontainer">
        <el-card class="tableSelect" ref="tableSelect" shadow="hover" v-if="crudOptions.searchBar.showSearchBar">
            <lySearchBar :model="formInline" @search="search" @reset="handleEdit(null, 'reset')">
                <template #default>
                    <el-form-item label="供应商名称">
                        <el-input v-model.trim="formInline.supplier_name" maxlength="60" clearable style="width: 160px" placeholder="请输入供应商名称" />
                    </el-form-item>
                    <el-form-item label="所在城市">
                        <el-input v-model.trim="formInline.supplier_city" maxlength="60" clearable style="width: 140px" placeholder="请输入所在城市" />
                    </el-form-item>
                    <el-form-item label="负责人">
                        <el-input v-model.trim="formInline.supplier_manager" maxlength="60" clearable style="width: 140px" placeholder="请输入负责人" />
                    </el-form-item>
                    <el-form-item label="供应商等级">
                        <el-input-number v-model="formInline.supplier_level" :min="1" :precision="0" controls-position="right" style="width: 130px" placeholder="全部等级" @change="search" />
                    </el-form-item>
                </template>
            </lySearchBar>
        </el-card>
        <el-card class="lytable" shadow="hover">
            <ly-table v-bind="tableBindProps" ref="tableref" @selection-change="selectionChange">
                <template v-slot:topbar>
                    <el-button type="primary" icon="Plus" @click="handleAddClick" v-auth="'Create'">新增供应商</el-button>
                    <el-button type="danger" plain icon="Delete" :disabled="selection.length === 0" title="批量删除" @click="batch_del" v-auth="'Delete'"></el-button>
                </template>
                <template #supplier_level="scope">
                    <el-tag type="primary" effect="plain">{{ scope.row.supplier_level }} 级</el-tag>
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
                        <span class="table-operate-btn delete" @click="handleEdit(scope.row, 'delete')" v-auth="'Delete'">删除</span>
                    </template>
                </el-table-column>
            </ly-table>
        </el-card>
        <saveDialog ref="saveDialogRef" @refreshData="getData" v-if="isDialogVisible" @closed="isDialogVisible = false" />
    </div>
</template>

<script setup lang="ts" name="supplier">
    import { ref, nextTick, computed } from 'vue'
    import { ElMessage, ElMessageBox } from 'element-plus'
    import saveDialog from "./components/moduleSave.vue"
    import lySearchBar from '@/components/lySearchBar.vue'
    import { createCrudConfig } from './crud'
    import type { Supplier } from './api'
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
    const formInline = ref<{
        supplier_name?: string
        supplier_city?: string
        supplier_manager?: string
        supplier_level?: number
    }>({})
    const tableref = ref<InstanceType<typeof LyTable> | null>(null)
    const saveDialogRef = ref<InstanceType<typeof saveDialog> | null>(null)
    const selection = ref<Supplier[]>([])

    function selectionChange(selections: Supplier[]) {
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
        ElMessageBox.confirm(`确定删除选中的 ${selection.value.length} 个供应商吗？`, '提示', {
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

    const handleEdit = (row: Supplier | null, flag: 'edit' | 'delete' | 'reset') => {
        switch (flag) {
            case 'edit':
                isDialogVisible.value = true
                nextTick(() => {
                    saveDialogRef.value?.handleOpen(row, "edit")
                })
                break
            case 'delete':
                if (!row) break
                ElMessageBox.confirm(`您确定要删除供应商【${row.supplier_name}】吗？`, "警告", {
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
