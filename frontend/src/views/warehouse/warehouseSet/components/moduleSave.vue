<template>
    <ly-dialog :title="titleMap[mode]" v-model="visible" width="520px" destroy-on-close @closed="emits('closed')">
        <el-form :model="formData" :rules="rules" :disabled="mode === 'detail'" ref="dialogForm" label-width="95px">
            <el-form-item label="仓库名称" prop="warehouse_name">
                <el-input v-model.trim="formData.warehouse_name" maxlength="45" show-word-limit placeholder="请输入仓库名称（不超过45个字符）" clearable></el-input>
            </el-form-item>
            <el-form-item label="所在城市" prop="warehouse_city">
                <el-input v-model.trim="formData.warehouse_city" placeholder="请输入所在城市" clearable></el-input>
            </el-form-item>
            <el-form-item label="地址" prop="warehouse_address">
                <el-input v-model.trim="formData.warehouse_address" placeholder="请输入仓库详细地址" clearable></el-input>
            </el-form-item>
            <el-form-item label="联系方式" prop="warehouse_contact">
                <el-input v-model.trim="formData.warehouse_contact" placeholder="请输入联系方式" clearable></el-input>
            </el-form-item>
            <el-form-item label="负责人" prop="warehouse_manager">
                <el-input v-model.trim="formData.warehouse_manager" placeholder="请输入负责人" clearable></el-input>
            </el-form-item>
            <el-form-item label="可用面积" prop="square_measure">
                <el-input v-model.trim="formData.square_measure" placeholder="例如：5000㎡（选填）" clearable></el-input>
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
    import type { Warehouse } from '../api'
    import type { DialogMode } from '@/types/crud'

    const emits = defineEmits<{
        refreshData: []
        closed: []
    }>()

    const crudOptions = ref(createCrudConfig().crudOptions)
    const mode = ref<DialogMode>('add')
    const titleMap: Record<DialogMode, string> = {
        add: '新增仓库',
        edit: '编辑仓库',
        detail: '仓库详情'
    }
    const visible = ref(false)
    const isSaving = ref(false)
    const dialogForm = ref<FormInstance | null>(null)

    const formData = ref<Partial<Warehouse>>({
        warehouse_name: '',
        warehouse_city: '',
        warehouse_address: '',
        warehouse_contact: '',
        warehouse_manager: '',
        square_measure: ''
    })

    const rules: FormRules = {
        warehouse_name: [
            { required: true, message: '请输入仓库名称', trigger: 'blur' },
            { max: 45, message: '仓库名称不能超过45个字符', trigger: 'blur' }
        ],
        warehouse_city: [
            { required: true, message: '请输入所在城市', trigger: 'blur' }
        ],
        warehouse_address: [
            { required: true, message: '请输入地址', trigger: 'blur' }
        ],
        warehouse_contact: [
            { required: true, message: '请输入联系方式', trigger: 'blur' }
        ],
        warehouse_manager: [
            { required: true, message: '请输入负责人', trigger: 'blur' }
        ]
    }

    const handleOpen = (item: Warehouse | null = null, modeType: DialogMode = 'add') => {
        mode.value = modeType
        visible.value = true
        if (item) {
            formData.value = deepClone(item)
        } else {
            formData.value = {
                warehouse_name: '',
                warehouse_city: '',
                warehouse_address: '',
                warehouse_contact: '',
                warehouse_manager: '',
                square_measure: ''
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
