<template>
    <ly-dialog :title="titleMap[mode]" v-model="visible" width="460px" destroy-on-close @closed="emits('closed')">
        <el-form :model="formData" :rules="rules" :disabled="mode === 'detail'" ref="dialogForm" label-width="95px">
            <el-form-item label="商品产地" prop="goods_origin">
                <el-input v-model.trim="formData.goods_origin" placeholder="请输入商品产地（如：中国深圳、中国上海）" clearable />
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
    import type { GoodsOrigin } from '../api'
    import type { DialogMode } from '@/types/crud'

    const emits = defineEmits<{
        refreshData: []
        closed: []
    }>()

    const crudOptions = ref(createCrudConfig().crudOptions)
    const mode = ref<DialogMode>('add')
    const titleMap: Record<DialogMode, string> = {
        add: '新增商品产地',
        edit: '编辑商品产地',
        detail: '商品产地详情'
    }
    const visible = ref(false)
    const isSaving = ref(false)
    const dialogForm = ref<FormInstance | null>(null)

    const formData = ref<Partial<GoodsOrigin>>({
        goods_origin: ''
    })

    const rules: FormRules = {
        goods_origin: [
            { required: true, message: '请输入商品产地', trigger: 'blur' }
        ]
    }

    const handleOpen = (item: GoodsOrigin | null = null, modeType: DialogMode = 'add') => {
        mode.value = modeType
        visible.value = true
        if (item) {
            formData.value = deepClone(item)
        } else {
            formData.value = {
                goods_origin: ''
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
