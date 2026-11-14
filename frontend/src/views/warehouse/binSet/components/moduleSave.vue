<template>
    <ly-dialog :title="titleMap[mode]" v-model="visible" width="520px" destroy-on-close @closed="emits('closed')">
        <el-form :model="formData" :rules="rules" :disabled="mode === 'detail'" ref="dialogForm" label-width="100px">
            <el-form-item label="所属仓库" prop="warehouse">
                <el-select v-model="formData.warehouse" placeholder="请选择所属仓库" filterable clearable style="width: 100%">
                    <el-option
                        v-for="item in warehouseList"
                        :key="item.id"
                        :label="item.warehouse_name"
                        :value="item.id"
                    />
                </el-select>
            </el-form-item>
            <el-form-item label="库位名称" prop="bin_name">
                <el-input v-model.trim="formData.bin_name" placeholder="请输入库位名称（如：A01-01-01）" clearable />
            </el-form-item>
            <el-form-item label="库位尺寸" prop="bin_size">
                <el-select v-model="formData.bin_size" placeholder="请选择库位尺寸" filterable clearable style="width: 100%">
                    <el-option
                        v-for="item in binSizeList"
                        :key="item.id"
                        :label="`${item.bin_size} (${item.bin_size_w}×${item.bin_size_d}×${item.bin_size_h}mm)`"
                        :value="item.bin_size"
                    />
                </el-select>
            </el-form-item>
            <el-form-item label="库位属性" prop="bin_property">
                <el-select
                    v-model="formData.bin_property"
                    placeholder="请选择库位属性"
                    :disabled="mode === 'edit'"
                    filterable
                    clearable
                    style="width: 100%"
                >
                    <el-option
                        v-for="item in binPropertyList"
                        :key="item.id"
                        :label="item.bin_property"
                        :value="item.bin_property"
                    />
                </el-select>
            </el-form-item>
            <el-form-item label="空库位标识" prop="empty_label">
                <el-switch v-model="formData.empty_label" inline-prompt active-text="是" inactive-text="否" />
            </el-form-item>
        </el-form>
        <template #footer>
            <el-button @click="visible = false">取 消</el-button>
            <el-button v-if="mode !== 'detail'" type="primary" :loading="isSaving" @click="submit()">保 存</el-button>
        </template>
    </ly-dialog>
</template>

<script setup lang="ts">
    import { ref } from 'vue'
    import lyDialog from "@/components/dialog/dialog.vue"
    import { deepClone } from "@/utils/util"
    import { ElMessage, ElMessageBox } from 'element-plus'
    import type { FormInstance, FormRules } from 'element-plus'
    import { createCrudConfig } from '../crud'
    import type { BinSet, BinSetOptionsData } from '../api'
    import type { Id } from '@/types/api'
    import type { DialogMode } from '@/types/crud'

    const emits = defineEmits<{
        refreshData: []
        closed: []
    }>()

    const crudOptions = ref(createCrudConfig().crudOptions)
    const mode = ref<DialogMode>('add')
    const titleMap: Record<DialogMode, string> = {
        add: '新增库位',
        edit: '编辑库位',
        detail: '库位详情'
    }
    const visible = ref(false)
    const isSaving = ref(false)
    const dialogForm = ref<FormInstance | null>(null)

    const warehouseList = ref<NonNullable<BinSetOptionsData['warehouse_list']>>([])
    const binSizeList = ref<NonNullable<BinSetOptionsData['bin_size_list']>>([])
    const binPropertyList = ref<NonNullable<BinSetOptionsData['bin_property_list']>>([])

    const formData = ref<Partial<BinSet>>({
        warehouse: '',
        bin_name: '',
        bin_size: '',
        bin_property: '正常库位',
        empty_label: true
    })

    const rules: FormRules = {
        warehouse: [
            { required: true, message: '请选择所属仓库', trigger: 'change' }
        ],
        bin_name: [
            { required: true, message: '请输入库位名称', trigger: 'blur' }
        ],
        bin_size: [
            { required: true, message: '请选择库位尺寸', trigger: 'change' }
        ],
        bin_property: [
            { required: true, message: '请选择库位属性', trigger: 'change' }
        ]
    }

    const loadOptions = async () => {
        const res = await crudOptions.value.request.options()
        if (res.code == 2000 && res.data) {
            warehouseList.value = res.data.warehouse_list || []
            binSizeList.value = res.data.bin_size_list || []
            binPropertyList.value = res.data.bin_property_list || []
            if (mode.value === 'add' && !formData.value.warehouse && warehouseList.value.length === 1) {
                formData.value.warehouse = warehouseList.value[0].id
            }
        }
    }

    const handleOpen = async (item: BinSet | null = null, modeType: DialogMode = 'add', defaultWarehouseId: Id = '') => {
        mode.value = modeType
        visible.value = true
        if (item) {
            formData.value = deepClone(item)
        } else {
            formData.value = {
                warehouse: defaultWarehouseId || '',
                bin_name: '',
                bin_size: '',
                bin_property: '正常库位',
                empty_label: true
            }
        }
        await loadOptions()
    }

    const submit = () => {
        dialogForm.value?.validate(async (valid: boolean) => {
            if (valid) {
                isSaving.value = true
                const apiObj = mode.value === 'edit' ? crudOptions.value.request.edit : crudOptions.value.request.add
                const res = await apiObj(formData.value)
                isSaving.value = false
                if (res.code == 2000) {
                    emits('refreshData')
                    visible.value = false
                    ElMessage.success('操作成功')
                } else {
                    ElMessageBox.alert(res.msg, '提示', { type: 'error' })
                }
            }
        })
    }

    defineExpose({
        handleOpen
    })
</script>
