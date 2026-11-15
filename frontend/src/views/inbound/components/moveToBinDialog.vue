<template>
    <LyDialog
        v-model="visible"
        title="商品上架移入库位"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        bodyPadding="16px"
        width="520px"
        @closed="handleDialogClosed"
        @onChangeFullScreen="handleChangeFullScreen"
    >
        <el-form ref="formRef" :model="formData" :rules="rules" label-width="110px">
            <el-form-item label="ASN单号">
                <el-input :model-value="detailRow?.asn_code" disabled />
            </el-form-item>
            <el-form-item label="商品编码">
                <el-input :model-value="`${detailRow?.goods_code || ''} ${detailRow?.goods_desc ? '- ' + detailRow.goods_desc : ''}`" disabled />
            </el-form-item>
            <el-form-item label="待上架数量">
                <el-input :model-value="String(pendingQty)" disabled />
            </el-form-item>
            <el-form-item label="目标库位" prop="bin_name">
                <el-select
                    v-model="formData.bin_name"
                    filterable
                    clearable
                    placeholder="请选择库位"
                    style="width: 100%"
                >
                    <el-option
                        v-for="bin in binList"
                        :key="bin.id"
                        :label="formatBinOptionLabel(bin)"
                        :value="bin.bin_name"
                    />
                </el-select>
            </el-form-item>
            <el-form-item v-if="conflictingGoods.length > 0">
                <el-alert
                    type="warning"
                    show-icon
                    :closable="false"
                    :title="`该库位已存放其他商品：${formatGoodsSummary(conflictingGoods)}，提交时将确认是否并入`"
                />
            </el-form-item>
            <el-form-item v-else-if="sameGoods.length > 0">
                <el-alert
                    type="info"
                    show-icon
                    :closable="false"
                    :title="`该库位已存放同编码商品：${formatGoodsSummary(sameGoods)}`"
                />
            </el-form-item>
            <el-form-item label="上架数量" prop="qty">
                <el-input-number
                    v-model="formData.qty"
                    :min="1"
                    :max="Math.max(pendingQty, 1)"
                    :precision="0"
                    style="width: 100%"
                />
            </el-form-item>
        </el-form>

        <template #footer>
            <el-button @click="visible = false" :disabled="loading">取消</el-button>
            <el-button type="primary" @click="handleSubmit" :loading="loading">确认上架</el-button>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import type { FormInstance, FormRules } from 'element-plus'
import { ElMessage, ElMessageBox } from 'element-plus'
import LyDialog from '@/components/dialog/dialog.vue'
import { useSiteThemeStore } from '@/store/siteTheme'
import api, { type AsnDetailItem, type BinStoredGoodsItem, type InboundBinOption } from '../api'

const siteThemeStore = useSiteThemeStore()
const emit = defineEmits(['refresh', 'closed'])

const visible = ref(false)
const loading = ref(false)
const isFullScreen = ref(false)
const formRef = ref<FormInstance | null>(null)
const detailRow = ref<AsnDetailItem | null>(null)
const binList = ref<InboundBinOption[]>([])

const formData = ref({
    bin_name: '',
    qty: 1,
})

const ismobile = computed(() => siteThemeStore.ismobile)
const pendingQty = computed(() => {
    if (!detailRow.value) return 0
    return Math.max((detailRow.value.goods_actual_qty || 0) - (detailRow.value.sorted_qty || 0), 0)
})
const selectedBin = computed(() => binList.value.find((item) => item.bin_name === formData.value.bin_name))
const conflictingGoods = computed(() => {
    const code = detailRow.value?.goods_code || ''
    return (selectedBin.value?.stored_goods || []).filter((item) => item.goods_code !== code)
})
const sameGoods = computed(() => {
    const code = detailRow.value?.goods_code || ''
    return (selectedBin.value?.stored_goods || []).filter((item) => item.goods_code === code)
})

const formatGoodsSummary = (goods: BinStoredGoodsItem[]) => {
    return goods
        .map((item) => `${item.goods_code}${item.goods_desc ? `（${item.goods_desc}）` : ''} × ${item.total_qty}`)
        .join('、')
}

const formatBinOptionLabel = (bin: InboundBinOption) => {
    const propText = bin.bin_property || '常规'
    if (bin.stored_goods && bin.stored_goods.length > 0) {
        const codes = bin.stored_goods.map((item) => item.goods_code).join(', ')
        return `${bin.bin_name} (${propText} · 已放: ${codes})`
    }
    return `${bin.bin_name} (${propText}${bin.empty_label ? ' · 空' : ''})`
}

const rules: FormRules = {
    bin_name: [{ required: true, message: '请选择目标库位', trigger: 'change' }],
    qty: [{ required: true, message: '请输入上架数量', trigger: 'blur' }],
}

function handleChangeFullScreen(fullscreen: boolean) {
    isFullScreen.value = fullscreen
}

const open = async (row: AsnDetailItem) => {
    detailRow.value = row
    const remain = Math.max((row.goods_actual_qty || 0) - (row.sorted_qty || 0), 1)
    formData.value = {
        bin_name: '',
        qty: remain,
    }
    visible.value = true
    const res = await api.inboundOptions({ include_goods: 0, include_suppliers: 0 })
    if (res.code === 2000 && res.data) {
        binList.value = res.data.bin_list || []
    }
}

const confirmMergeBin = async (existingGoods: BinStoredGoodsItem[]): Promise<boolean> => {
    if (!detailRow.value) return false
    try {
        await ElMessageBox.confirm(
            `库位【${formData.value.bin_name}】中已存在其他商品：${formatGoodsSummary(existingGoods)}，与当前商品编码【${detailRow.value.goods_code}】不一致。是否确认将该商品并入此库位？`,
            '库位混放确认',
            {
                confirmButtonText: '确认并入库位',
                cancelButtonText: '取消',
                type: 'warning',
            }
        )
        return true
    } catch {
        return false
    }
}

const handleSubmit = async () => {
    if (!formRef.value || !detailRow.value) return
    try {
        await formRef.value.validate()
    } catch {
        return
    }

    let confirmMerge = false
    if (conflictingGoods.value.length > 0) {
        const confirmed = await confirmMergeBin(conflictingGoods.value)
        if (!confirmed) return
        confirmMerge = true
    }

    try {
        loading.value = true
        let res = await api.moveToBin(detailRow.value.id, {
            bin_name: formData.value.bin_name,
            qty: Number(formData.value.qty),
            confirm_merge: confirmMerge,
        })
        if (res.code === 4009 && res.data?.require_confirm && !confirmMerge) {
            loading.value = false
            const confirmed = await confirmMergeBin(res.data.existing_goods || [])
            if (!confirmed) return
            loading.value = true
            res = await api.moveToBin(detailRow.value.id, {
                bin_name: formData.value.bin_name,
                qty: Number(formData.value.qty),
                confirm_merge: true,
            })
        }
        if (res.code === 2000) {
            ElMessage.success(res.msg || '上架成功')
            visible.value = false
            emit('refresh')
        } else {
            ElMessage.error(res.msg || '上架失败')
        }
    } finally {
        loading.value = false
    }
}

const handleDialogClosed = () => {
    emit('closed')
}

defineExpose({
    open,
})
</script>
