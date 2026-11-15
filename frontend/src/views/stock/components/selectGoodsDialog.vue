<template>
    <LyDialog
        v-model="dialogVisible"
        title="发起单项盘点"
        width="500px"
        :close-on-click-modal="false"
    >
        <el-form
            ref="formRef"
            :model="formData"
            :rules="rules"
            label-width="90px"
        >
            <el-form-item label="商品编码" prop="goods_code">
                <el-select
                    v-model="formData.goods_code"
                    filterable
                    remote
                    reserve-keyword
                    clearable
                    placeholder="搜索并选择在库商品"
                    :remote-method="loadGoodsOptions"
                    :loading="loadingGoods"
                    style="width: 100%"
                >
                    <el-option
                        v-for="item in goodsOptions"
                        :key="item.goods_code"
                        :label="`${item.goods_code}（${item.goods_desc || '无描述'}）`"
                        :value="item.goods_code"
                    >
                        <div class="goods-option-row">
                            <span>{{ item.goods_code }} - {{ item.goods_desc || '-' }}</span>
                            <el-tag size="small" type="info">
                                {{ item.bin_count }}库位 / {{ item.total_qty }}件
                            </el-tag>
                        </div>
                    </el-option>
                </el-select>
            </el-form-item>
        </el-form>

        <template #footer>
            <el-button @click="dialogVisible = false">取消</el-button>
            <el-button type="primary" :loading="submitting" @click="submitForm">生成盘点单</el-button>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import LyDialog from '@/components/dialog/dialog.vue'
import api, { type StockGoodsOption } from '../api'

const emit = defineEmits<{
    success: []
}>()

const dialogVisible = ref(false)
const submitting = ref(false)
const loadingGoods = ref(false)
const formRef = ref<FormInstance | null>(null)
const goodsOptions = ref<StockGoodsOption[]>([])

const formData = reactive({
    goods_code: '',
})

const rules: FormRules = {
    goods_code: [{ required: true, message: '请选择需要盘点的商品', trigger: 'change' }],
}

async function loadGoodsOptions(query = '') {
    loadingGoods.value = true
    try {
        const res = await api.searchStockGoods(query)
        if (res.code === 2000 && Array.isArray(res.data)) {
            goodsOptions.value = res.data
        }
    } finally {
        loadingGoods.value = false
    }
}

function open() {
    formData.goods_code = ''
    dialogVisible.value = true
    formRef.value?.clearValidate()
    loadGoodsOptions('')
}

async function submitForm() {
    if (!formRef.value) return
    const valid = await formRef.value.validate().catch(() => false)
    if (!valid) return

    submitting.value = true
    try {
        const res = await api.handcountGenerate(formData.goods_code)
        if (res.code === 2000) {
            ElMessage.success(res.msg || '生成单项盘点任务成功')
            dialogVisible.value = false
            emit('success')
        } else {
            ElMessage.warning(res.msg || '生成失败')
        }
    } finally {
        submitting.value = false
    }
}

defineExpose({ open })
</script>

<style scoped>
.goods-option-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
}
</style>
