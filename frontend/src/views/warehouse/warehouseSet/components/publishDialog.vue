<template>
    <ly-dialog title="发布仓库" v-model="visible" width="520px" destroy-on-close @closed="emits('closed')">
        <el-alert
            title="发布仓库说明"
            type="info"
            :closable="false"
            description="发布仓库后，系统将记录仓库的可用面积及对外共享状态，您可以随时撤回发布。"
            style="margin-bottom: 16px;"
        />
        <el-form :model="formData" :rules="rules" ref="dialogForm" label-width="95px">
            <el-form-item label="仓库名称">
                <el-input v-model="formData.warehouse_name" disabled></el-input>
            </el-form-item>
            <el-form-item label="所在城市">
                <el-input v-model="formData.warehouse_city" disabled></el-input>
            </el-form-item>
            <el-form-item label="可用面积" prop="square_measure">
                <el-input v-model.trim="formData.square_measure" placeholder="请输入仓库可用面积（如：5000㎡）" clearable></el-input>
            </el-form-item>
        </el-form>
        <template #footer>
            <el-button @click="visible = false">取 消</el-button>
            <el-button type="primary" :loading="isSaving" @click="submit()">确认发布</el-button>
        </template>
    </ly-dialog>
</template>

<script setup lang="ts">
    import { ref } from 'vue'
    import lyDialog from "@/components/dialog/dialog.vue"
    import { deepClone } from "@/utils/util"
    import { ElMessage, ElMessageBox } from 'element-plus'
    import type { FormInstance, FormRules } from 'element-plus'
    import api, { type Warehouse } from '../api'

    const emits = defineEmits<{
        refreshData: []
        closed: []
    }>()

    const visible = ref(false)
    const isSaving = ref(false)
    const dialogForm = ref<FormInstance | null>(null)

    const formData = ref<Partial<Warehouse>>({
        id: '',
        warehouse_name: '',
        warehouse_city: '',
        square_measure: ''
    })

    const rules: FormRules = {
        square_measure: [
            { required: true, message: '请输入仓库可用面积', trigger: 'blur' }
        ]
    }

    const handleOpen = (row: Warehouse) => {
        visible.value = true
        formData.value = deepClone(row)
    }

    const submit = () => {
        dialogForm.value?.validate(async (valid: boolean) => {
            if (valid && formData.value.id !== undefined) {
                isSaving.value = true
                const res = await api.publish({
                    id: formData.value.id,
                    is_published: true,
                    square_measure: formData.value.square_measure
                })
                isSaving.value = false
                if (res.code == 2000) {
                    emits('refreshData')
                    visible.value = false
                    ElMessage.success(res.msg || '仓库发布成功')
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
