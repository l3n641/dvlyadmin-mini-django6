<template>
    <LyDialog
        v-model="dialogVisible"
        title="库位移库"
        width="540px"
        :close-on-click-modal="false"
    >
        <el-form
            ref="formRef"
            :model="formData"
            :rules="rules"
            label-width="100px"
        >
            <el-form-item label="源库位">
                <el-input :model-value="sourceRow?.bin_name || ''" disabled />
            </el-form-item>
            <el-form-item label="商品编码">
                <el-input :model-value="sourceRow?.goods_code || ''" disabled />
            </el-form-item>
            <el-form-item label="商品描述">
                <el-input :model-value="sourceRow?.goods_desc || ''" disabled />
            </el-form-item>
            <el-form-item label="可用数量">
                <el-tag type="info">{{ maxMoveQty }}</el-tag>
            </el-form-item>
            <el-form-item label="目标库位" prop="bin_name">
                <el-select
                    v-model="formData.bin_name"
                    filterable
                    remote
                    reserve-keyword
                    clearable
                    placeholder="搜索并选择目标库位"
                    :remote-method="loadBinOptions"
                    :loading="loadingBins"
                    style="width: 100%"
                >
                    <el-option
                        v-for="item in binOptions"
                        :key="item.bin_name"
                        :label="formatBinLabel(item)"
                        :value="item.bin_name"
                    >
                        <div class="bin-option-row">
                            <span>{{ item.bin_name }}（{{ item.bin_property }} / {{ item.bin_size }}）</span>
                            <el-tag :type="item.empty_label ? 'success' : 'warning'" size="small">
                                {{ item.empty_label ? '空库位' : formatStoredText(item) }}
                            </el-tag>
                        </div>
                    </el-option>
                </el-select>
            </el-form-item>
            <el-form-item label="移库数量" prop="move_qty">
                <el-input-number
                    v-model="formData.move_qty"
                    :min="1"
                    :max="Math.max(1, maxMoveQty)"
                    :precision="0"
                    style="width: 100%"
                />
            </el-form-item>
        </el-form>

        <template #footer>
            <el-button @click="dialogVisible = false">取消</el-button>
            <el-button type="primary" :loading="submitting" @click="submitForm">确认移库</el-button>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import LyDialog from '@/components/dialog/dialog.vue'
import api, { type StockBinItem, type TargetBinOption } from '../api'

const emit = defineEmits<{
    success: []
}>()

const dialogVisible = ref(false)
const submitting = ref(false)
const loadingBins = ref(false)
const formRef = ref<FormInstance | null>(null)
const sourceRow = ref<StockBinItem | null>(null)
const binOptions = ref<TargetBinOption[]>([])

const formData = reactive({
    bin_name: '',
    move_qty: 1,
})

const maxMoveQty = computed(() => {
    if (!sourceRow.value) return 0
    return Math.max(0, Number(sourceRow.value.available_qty ?? sourceRow.value.goods_qty ?? 0))
})

const rules: FormRules = {
    bin_name: [{ required: true, message: '请选择目标库位', trigger: 'change' }],
    move_qty: [{ required: true, message: '请输入移库数量', trigger: 'change' }],
}

function formatStoredText(item: TargetBinOption): string {
    if (!item.stored_goods || item.stored_goods.length === 0) {
        return '已占用'
    }
    return item.stored_goods.map((g) => `${g.goods_code}×${g.total_qty}`).join(', ')
}

function formatBinLabel(item: TargetBinOption): string {
    const status = item.empty_label ? '空库位' : formatStoredText(item)
    return `${item.bin_name}（${item.bin_property} | ${status}）`
}

async function loadBinOptions(query = '') {
    loadingBins.value = true
    try {
        const res = await api.searchTargetBins({
            q: query,
            exclude_bin: sourceRow.value?.bin_name || '',
        })
        if (res.code === 2000 && Array.isArray(res.data)) {
            binOptions.value = res.data
        }
    } finally {
        loadingBins.value = false
    }
}

function open(row: StockBinItem) {
    sourceRow.value = row
    formData.bin_name = ''
    formData.move_qty = Math.max(1, Number(row.available_qty ?? row.goods_qty ?? 1))
    dialogVisible.value = true
    formRef.value?.clearValidate()
    loadBinOptions('')
}

async function submitForm() {
    if (!formRef.value || !sourceRow.value) return
    const valid = await formRef.value.validate().catch(() => false)
    if (!valid) return

    submitting.value = true
    try {
        const res = await api.stockbinMoveToBin(sourceRow.value.id, {
            bin_name: formData.bin_name,
            move_qty: Number(formData.move_qty),
        })
        if (res.code === 2000) {
            ElMessage.success(res.msg || '移库成功')
            dialogVisible.value = false
            emit('success')
        } else {
            ElMessage.warning(res.msg || '移库失败')
        }
    } finally {
        submitting.value = false
    }
}

defineExpose({ open })
</script>

<style scoped>
.bin-option-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
}
</style>
