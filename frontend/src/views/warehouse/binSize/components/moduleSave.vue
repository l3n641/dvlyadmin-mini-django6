<template>
    <ly-dialog :title="titleMap[mode]" v-model="visible" width="520px" destroy-on-close @closed="emits('closed')">
        <el-form :model="formData" :rules="rules" :disabled="mode === 'detail'" ref="dialogForm" label-width="155px">
            <el-form-item label="库位尺寸" prop="bin_size">
                <el-input v-model.trim="formData.bin_size" placeholder="请输入库位尺寸名称（如：标准托盘位）" clearable />
            </el-form-item>
            <el-form-item label="库位长度(单位:毫米)" prop="bin_size_w">
                <el-input-number
                    v-model="formData.bin_size_w"
                    :min="1"
                    :precision="2"
                    controls-position="right"
                    placeholder="请输入库位长度(毫米)"
                    style="width: 100%"
                />
            </el-form-item>
            <el-form-item label="库位宽度(单位:毫米)" prop="bin_size_d">
                <el-input-number
                    v-model="formData.bin_size_d"
                    :min="1"
                    :precision="2"
                    controls-position="right"
                    placeholder="请输入库位宽度(毫米)"
                    style="width: 100%"
                />
            </el-form-item>
            <el-form-item label="库位高度(单位:毫米)" prop="bin_size_h">
                <el-input-number
                    v-model="formData.bin_size_h"
                    :min="1"
                    :precision="2"
                    controls-position="right"
                    placeholder="请输入库位高度(毫米)"
                    style="width: 100%"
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
    import type { BinSize } from '../api'
    import type { DialogMode } from '@/types/crud'

    const emits = defineEmits<{
        refreshData: []
        closed: []
    }>()

    const crudOptions = ref(createCrudConfig().crudOptions)
    const mode = ref<DialogMode>('add')
    const titleMap: Record<DialogMode, string> = {
        add: '新增库位尺寸',
        edit: '编辑库位尺寸',
        detail: '库位尺寸详情'
    }
    const visible = ref(false)
    const isSaving = ref(false)
    const dialogForm = ref<FormInstance | null>(null)

    const formData = ref<Partial<BinSize>>({
        bin_size: '',
        bin_size_w: 1000,
        bin_size_d: 1000,
        bin_size_h: 1000
    })

    const rules: FormRules = {
        bin_size: [
            { required: true, message: '请输入库位尺寸', trigger: 'blur' }
        ],
        bin_size_w: [
            { required: true, message: '请输入大于0的库位长度', trigger: 'change' }
        ],
        bin_size_d: [
            { required: true, message: '请输入大于0的库位宽度', trigger: 'change' }
        ],
        bin_size_h: [
            { required: true, message: '请输入大于0的库位高度', trigger: 'change' }
        ]
    }

    const handleOpen = (item: BinSize | null = null, modeType: DialogMode = 'add') => {
        mode.value = modeType
        visible.value = true
        if (item) {
            formData.value = deepClone(item)
        } else {
            formData.value = {
                bin_size: '',
                bin_size_w: 1000,
                bin_size_d: 1000,
                bin_size_h: 1000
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
