<template>
    <ly-dialog :title="titleMap[mode]" v-model="visible" width="500px" destroy-on-close @closed="emits('closed')">
        <el-form :model="formData" :rules="rules" :disabled="mode === 'detail'" ref="dialogForm" label-width="95px">
            <el-form-item label="上级类别" prop="parent">
                <el-tree-select
                    v-model="formData.parent"
                    node-key="id"
                    :data="classTreeData"
                    default-expand-all
                    check-strictly
                    filterable
                    clearable
                    :render-after-expand="false"
                    :props="{ label: 'goods_class', value: 'id', children: 'children', disabled: 'disabled' }"
                    style="width: 100%"
                    placeholder="请选择上级类别（留空则为顶级类别）"
                />
            </el-form-item>
            <el-form-item label="商品类别" prop="goods_class">
                <el-input v-model.trim="formData.goods_class" placeholder="请输入商品类别（如：电子产品、手机数码）" clearable />
            </el-form-item>
            <el-form-item label="排序" prop="sort">
                <el-input-number v-model="formData.sort" controls-position="right" :min="1" :precision="0" style="width: 100%" />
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
    import XEUtils from 'xe-utils'
    import { createCrudConfig } from '../crud'
    import type { GoodsClass } from '../api'
    import type { Id } from '@/types/api'
    import type { DialogMode } from '@/types/crud'

    const emits = defineEmits<{
        refreshData: []
        closed: []
    }>()

    const crudOptions = ref(createCrudConfig().crudOptions)
    const mode = ref<DialogMode>('add')
    const titleMap: Record<DialogMode, string> = {
        add: '新增商品类别',
        edit: '编辑商品类别',
        detail: '商品类别详情'
    }
    const visible = ref(false)
    const isSaving = ref(false)
    const dialogForm = ref<FormInstance | null>(null)
    const classTreeData = ref<GoodsClass[]>([])

    const formData = ref<Partial<GoodsClass>>({
        parent: null,
        goods_class: '',
        sort: 1
    })

    const rules: FormRules = {
        goods_class: [
            { required: true, message: '请输入商品类别', trigger: 'blur' }
        ],
        sort: [
            { required: true, message: '请输入排序', trigger: 'change' }
        ]
    }

    const markDisabledSubtree = (nodes: GoodsClass[], currentId: string, parentDisabled = false) => {
        if (!Array.isArray(nodes)) return
        for (const node of nodes) {
            const isSelfOrChild = parentDisabled || String(node.id) === String(currentId)
            node.disabled = isSelfOrChild
            if (node.children && node.children.length > 0) {
                markDisabledSubtree(node.children, currentId, isSelfOrChild)
            }
        }
    }

    const loadClassTree = async (currentId: string = '') => {
        const res = await crudOptions.value.request.list({ page: 1, limit: 999 })
        if (res.code == 2000 && res.data) {
            const flatList = deepClone(res.data.data || [])
            const tree = XEUtils.toArrayTree(flatList, { parentKey: 'parent', strict: false }) as GoodsClass[]
            if (currentId) {
                markDisabledSubtree(tree, currentId)
            }
            classTreeData.value = tree
        }
    }

    const handleOpen = async (item: GoodsClass | null = null, modeType: DialogMode = 'add', defaultParentId: Id | null = null) => {
        mode.value = modeType
        visible.value = true
        if (item) {
            const cloned = deepClone(item)
            delete cloned.children
            formData.value = {
                ...cloned,
                parent: cloned.parent || null,
                sort: cloned.sort ?? 1
            }
            await loadClassTree(String(item.id))
        } else {
            formData.value = {
                parent: defaultParentId || null,
                goods_class: '',
                sort: 1
            }
            await loadClassTree()
        }
    }

    const submit = () => {
        dialogForm.value?.validate(async (valid: boolean) => {
            if (valid) {
                isSaving.value = true
                const payload: Partial<GoodsClass> = {
                    ...formData.value,
                    parent: formData.value.parent || null
                }
                const apiObj = mode.value === 'edit' ? crudOptions.value.request.edit : crudOptions.value.request.add
                const res = await apiObj(payload)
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
