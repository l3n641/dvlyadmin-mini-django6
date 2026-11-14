<template>
    <div :class="{'ly-is-full': isFull}" class="lycontainer">
        <el-card class="tableSelect" ref="tableSelect" shadow="hover" v-if="crudOptions.searchBar.showSearchBar">
            <lySearchBar :model="formInline" @search="search" @reset="handleEdit(null, 'reset')">
                <template #default>
                    <el-form-item label="库位属性">
                        <el-input v-model.trim="formInline.bin_property" maxlength="60" clearable style="width: 180px" placeholder="请输入库位属性名称" />
                    </el-form-item>
                    <el-form-item label="属性类型">
                        <el-select v-model="formInline.is_default" clearable placeholder="全部" style="width: 130px" @change="search">
                            <el-option label="系统内置" :value="true" />
                            <el-option label="自定义" :value="false" />
                        </el-select>
                    </el-form-item>
                </template>
            </lySearchBar>
        </el-card>
        <el-card class="lytable" shadow="hover">
            <ly-table v-bind="tableBindProps" ref="tableref" @selection-change="selectionChange">
                <template v-slot:topbar>
                    <el-button type="primary" icon="Plus" @click="handleAddClick" v-auth="'Create'">新增属性</el-button>
                    <el-button type="danger" plain icon="Delete" :disabled="selection.length === 0" title="批量删除" @click="batch_del" v-auth="'Delete'"></el-button>
                </template>
                <template #bin_property="scope">
                    <el-tag :type="getPropertyTagType(scope.row.bin_property)" effect="light">
                        {{ scope.row.bin_property }}
                    </el-tag>
                </template>
                <template #bin_property_code="scope">
                    <span>{{ scope.row.bin_property_code || '-' }}</span>
                </template>
                <template #is_default="scope">
                    <el-tag v-if="scope.row.is_default" type="info" effect="plain">系统内置</el-tag>
                    <el-tag v-else type="primary" effect="plain">自定义</el-tag>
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
                        <span v-if="!scope.row.is_default" class="table-operate-btn delete" @click="handleEdit(scope.row, 'delete')" v-auth="'Delete'">删除</span>
                    </template>
                </el-table-column>
            </ly-table>
        </el-card>
        <saveDialog ref="saveDialogRef" @refreshData="getData" v-if="isDialogVisible" @closed="isDialogVisible = false" />
    </div>
</template>

<script setup lang="ts" name="binProperty">
    import { ref, nextTick, computed } from 'vue'
    import { ElMessage, ElMessageBox } from 'element-plus'
    import saveDialog from "./components/moduleSave.vue"
    import lySearchBar from '@/components/lySearchBar.vue'
    import { createCrudConfig } from './crud'
    import type { BinProperty } from './api'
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
    const formInline = ref<{ bin_property?: string; is_default?: boolean }>({})
    const tableref = ref<InstanceType<typeof LyTable> | null>(null)
    const saveDialogRef = ref<InstanceType<typeof saveDialog> | null>(null)
    const selection = ref<BinProperty[]>([])

    const getPropertyTagType = (prop: string): 'success' | 'danger' | 'warning' | 'info' | 'primary' => {
        if (prop === '正常库位') return 'success'
        if (prop === '破损') return 'danger'
        if (prop === '质检') return 'warning'
        if (prop === '锁货') return 'info'
        return 'primary'
    }

    function selectionChange(selections: BinProperty[]) {
        selection.value = selections
    }

    const tableBindProps = computed(() => ({
        ...crudOptions.value.table,
        ...crudOptions.value.pagination,
        apiObj: crudOptions.value.request.list,
        apiExportObj: crudOptions.value.request.export,
        params: formInline.value,
        column: crudOptions.value.columns,
        hideExport: !hasBtnPermission('Export'),
        hideImport: true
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
        const hasDefault = selection.value.some(item => item.is_default)
        if (hasDefault) {
            ElMessage.warning("选中的项目中包含系统内置库位属性，不可删除")
            return
        }
        ElMessageBox.confirm(`确定删除选中的 ${selection.value.length} 项库位属性吗？`, '提示', {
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

    const handleEdit = (row: BinProperty | null, flag: 'edit' | 'delete' | 'reset') => {
        switch (flag) {
            case 'edit':
                isDialogVisible.value = true
                nextTick(() => {
                    saveDialogRef.value?.handleOpen(row, "edit")
                })
                break
            case 'delete':
                if (!row) break
                if (row.is_default) {
                    ElMessage.warning("系统内置库位属性不可删除")
                    return
                }
                ElMessageBox.confirm(`您确定要删除库位属性【${row.bin_property}】吗？`, "警告", {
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
