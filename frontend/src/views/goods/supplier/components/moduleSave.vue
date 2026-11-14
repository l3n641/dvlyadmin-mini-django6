<template>
    <ly-dialog :title="titleMap[mode]" v-model="visible" width="520px" destroy-on-close @closed="emits('closed')">
        <el-form :model="formData" :rules="rules" :disabled="mode === 'detail'" ref="dialogForm" label-width="105px">
            <el-form-item label="供应商名称" prop="supplier_name">
                <el-input v-model.trim="formData.supplier_name" placeholder="请输入供应商名称" clearable />
            </el-form-item>
            <el-form-item label="所在城市" prop="supplier_city">
                <el-input v-model.trim="formData.supplier_city" placeholder="请输入所在城市（如：深圳市）" clearable />
            </el-form-item>
            <el-form-item label="地址" prop="supplier_address">
                <el-input v-model.trim="formData.supplier_address" placeholder="请输入详细地址" clearable />
            </el-form-item>
            <el-form-item label="联系方式" prop="supplier_contact">
                <el-input v-model.trim="formData.supplier_contact" placeholder="请输入联系电话或邮箱" clearable />
            </el-form-item>
            <el-form-item label="负责人" prop="supplier_manager">
                <el-input v-model.trim="formData.supplier_manager" placeholder="请输入负责人姓名" clearable />
            </el-form-item>
            <el-form-item label="供应商等级" prop="supplier_level">
                <el-input-number v-model="formData.supplier_level" :min="1" :max="10" :precision="0" :step="1" style="width: 100%" />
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
    import type { Supplier } from '../api'
    import type { DialogMode } from '@/types/crud'

    const emits = defineEmits<{
        refreshData: []
        closed: []
    }>()

    const crudOptions = ref(createCrudConfig().crudOptions)
    const mode = ref<DialogMode>('add')
    const titleMap: Record<DialogMode, string> = {
        add: '新增供应商',
        edit: '编辑供应商',
        detail: '供应商详情'
    }
    const visible = ref(false)
    const isSaving = ref(false)
    const dialogForm = ref<FormInstance | null>(null)

    const formData = ref<Partial<Supplier>>({
        supplier_name: '',
        supplier_city: '',
        supplier_address: '',
        supplier_contact: '',
        supplier_manager: '',
        supplier_level: 1
    })

    const rules: FormRules = {
        supplier_name: [
            { required: true, message: '请输入供应商名称', trigger: 'blur' }
        ],
        supplier_city: [
            { required: true, message: '请输入所在城市', trigger: 'blur' }
        ],
        supplier_address: [
            { required: true, message: '请输入详细地址', trigger: 'blur' }
        ],
        supplier_contact: [
            { required: true, message: '请输入联系方式', trigger: 'blur' }
        ],
        supplier_manager: [
            { required: true, message: '请输入负责人', trigger: 'blur' }
        ],
        supplier_level: [
            { required: true, message: '请输入供应商等级', trigger: 'change' }
        ]
    }

    const handleOpen = (item: Supplier | null = null, modeType: DialogMode = 'add') => {
        mode.value = modeType
        visible.value = true
        if (item) {
            formData.value = deepClone(item)
        } else {
            formData.value = {
                supplier_name: '',
                supplier_city: '',
                supplier_address: '',
                supplier_contact: '',
                supplier_manager: '',
                supplier_level: 1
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
