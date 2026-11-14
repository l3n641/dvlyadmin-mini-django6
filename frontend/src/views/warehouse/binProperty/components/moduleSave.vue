<template>
    <ly-dialog :title="titleMap[mode]" v-model="visible" width="500px" destroy-on-close @closed="emits('closed')">
        <el-form :model="formData" :rules="rules" :disabled="mode === 'detail'" ref="dialogForm" label-width="95px">
            <el-form-item label="库位属性" prop="bin_property">
                <el-input
                    v-model.trim="formData.bin_property"
                    :disabled="formData.is_default"
                    placeholder="请输入库位属性名称（如：冷藏库位）"
                    clearable
                />
            </el-form-item>
            <el-form-item label="属性编码" prop="bin_property_code">
                <el-input
                    v-model.trim="formData.bin_property_code"
                    :disabled="formData.is_default"
                    placeholder="请输入属性编码（如：ColdStorage）"
                    clearable
                />
            </el-form-item>
            <el-form-item label="备注" prop="remark">
                <el-input
                    v-model.trim="formData.remark"
                    type="textarea"
                    :rows="3"
                    placeholder="请输入备注说明"
                    clearable
                />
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
    import type { BinProperty } from '../api'
    import type { DialogMode } from '@/types/crud'

    const emits = defineEmits<{
        refreshData: []
        closed: []
    }>()

    const crudOptions = ref(createCrudConfig().crudOptions)
    const mode = ref<DialogMode>('add')
    const titleMap: Record<DialogMode, string> = {
        add: '新增库位属性',
        edit: '编辑库位属性',
        detail: '库位属性详情'
    }
    const visible = ref(false)
    const isSaving = ref(false)
    const dialogForm = ref<FormInstance | null>(null)

    const formData = ref<Partial<BinProperty>>({
        bin_property: '',
        bin_property_code: '',
        is_default: false,
        remark: ''
    })

    const rules: FormRules = {
        bin_property: [
            { required: true, message: '请输入库位属性名称', trigger: 'blur' }
        ]
    }

    const handleOpen = (item: BinProperty | null = null, modeType: DialogMode = 'add') => {
        mode.value = modeType
        visible.value = true
        if (item) {
            formData.value = deepClone(item)
        } else {
            formData.value = {
                bin_property: '',
                bin_property_code: '',
                is_default: false,
                remark: ''
            }
        }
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
