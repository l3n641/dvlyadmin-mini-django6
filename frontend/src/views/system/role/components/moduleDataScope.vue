<template>
    <ly-dialog :title="titleMap[mode]" v-model="visible" width="500px" destroy-on-close @closed="emits('closed')">
        <el-form :model="formData" :rules="rules" :disabled="mode=='detail'" ref="dialogForm" label-width="auto">
            <el-form-item label="" prop="data_scope">
                <el-select v-model="formData.data_scope" @change="dataScopeSelectChange">
                    <el-option
                        v-for="item in dataScopeOptions"
                        :key="item.value"
                        :label="item.label"
                        :value="item.value"
                    />
                </el-select>
            </el-form-item>
            <el-form-item label="" prop="dept" v-if="formData.data_scope == 3">
                <el-tree-select
                    node-key="id"
                    v-model="formData.dept"
                    :props="defaultTreeProps"
                    :data="deptData"
                    multiple
                    check-strictly
                    :render-after-expand="false"
                    show-checkbox
                />
            </el-form-item>
        </el-form>
        <template #footer>
            <el-button @click="visible=false">取 消</el-button>
            <el-button type="primary" :loading="isSaveing" @click="submit()">确 认</el-button>
        </template>
    </ly-dialog>
</template>

<script setup lang="ts">
    import { ref, onMounted } from 'vue'
    import lyDialog from "@/components/dialog/dialog.vue"
    import {deepClone,isEmpty} from "@/utils/util"
    import { ElMessage } from 'element-plus'
    import type { FormInstance, FormRules } from 'element-plus'
    import Api from "@/api/api"
    import XEUtils from "xe-utils";
    import type { PageData } from '@/types/api'
    import type { DataScopeConfig, SysDept } from '@/types/system'

    const emits = defineEmits<{
        refreshData: [data: DataScopeConfig]
        closed: []
    }>()

    let mode = ref<'now' | 'add' | 'edit' | 'detail'>("now")
    const titleMap: Record<'now' | 'add' | 'edit' | 'detail', string> = {
        now:'数据权限配置',
        add: '新增',
        edit: '编辑',
        detail: '查看'
    }
    let visible = ref(false)
    let isSaveing = ref(false)
    let dialogForm = ref<FormInstance | null>(null)
    let deptData = ref<(SysDept & { disabled: boolean })[]>([])

    const fetchDeptData = async () => {
        try {
            const res = await Api.apiSystemDept<PageData<SysDept>>({ page: 1, limit: 9999 })
            // 处理部门数据为树形结构
            deptData.value = XEUtils.toArrayTree(
            res.data.data.map(item => ({ ...item, disabled: false })),
            { parentKey: 'parent', strict: false }
            ) as (SysDept & { disabled: boolean })[]
        } catch (error) {
            ElMessage.error('获取部门数据失败')
        }
    }

    const dataScopeOptions = [
        { value: 0, label: '仅本人数据权限' },
        { value: 1, label: '本部门数据权限' },
        { value: 2, label: '本部门及以下' },
        { value: 3, label: '自定义部门数据权限' },
        { value: 4, label: '全部数据权限' },
        { value: 5, label: '同全局数据权限' }
    ]

    const defaultTreeProps = {
        children: 'children',
        label: 'name',
        value: 'id',
    };
    
    // 表单数据
    let formData = ref<DataScopeConfig>({
        data_scope: 5,
        dept: [],
    })

    const dataScopeSelectChange = (value: number) => {
        if (value !== 3) {
            formData.value.dept = []
        }
    }
    
    // 验证规则
    let rules: FormRules = {
        data_scope: [
            {required: true, message: '请选择数据权限', trigger: 'change'}
        ],
    }
    
    // 方法
    const handleOpen = (item: Partial<DataScopeConfig> | null = null) => {
        visible.value = true
        fetchDeptData()
        if(item){
            formData.value = deepClone(item) as DataScopeConfig
            if(isEmpty(formData.value.data_scope)){
                formData.value.data_scope = 5
            }
        }
    }
    
    const submit = () => {
        dialogForm.value?.validate(async (valid: boolean) => {
            if (valid) {
                emits('refreshData',formData.value)
                visible.value = false
            }
        })
    }
    
    onMounted(() => {
    })

    defineExpose({
        handleOpen
    })
</script>

<style>
</style>