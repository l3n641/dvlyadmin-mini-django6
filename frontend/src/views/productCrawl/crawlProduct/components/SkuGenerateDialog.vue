<template>
    <ly-dialog
        v-model="visible"
        title="SKU一键生成"
        width="460px"
        :show-full-screen="false"
        :append-to-body="true"
        :body-padding="20"
        @closed="emits('closed')"
    >
        <div class="sku-gen-body">
            <div class="sku-gen-row">
                <el-input
                    ref="prefixInputRef"
                    v-model.trim="prefixInput"
                    placeholder="编码前缀（默认当前 SPU）"
                    maxlength="200"
                    clearable
                    @keyup.enter="handleConfirm"
                />
                <el-button
                    type="primary"
                    :loading="generating"
                    @click="handleConfirm"
                >
                    设置
                </el-button>
            </div>
            <div class="sku-gen-hint">
                <div class="hint-line">
                    <span>格式预览：</span>
                    <code class="preview-code">{{ previewPrefix }}-{{ sampleDigits }}</code>
                    <el-button
                        v-if="defaultSpu && prefixInput !== defaultSpu"
                        type="primary"
                        link
                        size="small"
                        @click="prefixInput = defaultSpu"
                    >
                        恢复为当前 SPU
                    </el-button>
                </div>
                <div class="hint-sub">
                    将为当前全部 <strong>{{ targetCount }}</strong> 个变体重新生成「前缀-5位不重复随机数」，并自动校验避免重复。
                </div>
            </div>
        </div>
    </ly-dialog>
</template>

<script setup lang="ts">
    import { computed, nextTick, ref } from 'vue'
    import { ElMessage } from 'element-plus'
    import type { InputInstance } from 'element-plus'
    import lyDialog from '@/components/dialog/dialog.vue'
    import crawlApi from '../api'

    export interface SkuGenerateOpenOptions {
        defaultPrefix: string
        count: number
        excludeCodes?: string[]
    }

    const emits = defineEmits<{
        generated: [skuCodes: string[], prefix: string]
        closed: []
    }>()

    const visible = ref(false)
    const generating = ref(false)
    const prefixInput = ref('')
    const defaultSpu = ref('')
    const targetCount = ref(1)
    const excludeCodes = ref<string[]>([])
    const sampleDigits = ref('58291')
    const prefixInputRef = ref<InputInstance | null>(null)

    const previewPrefix = computed(() => {
        const cleaned = prefixInput.value.trim().replace(/-+$/, '').trim()
        return cleaned || defaultSpu.value || 'SPU'
    })

    const handleOpen = (options: SkuGenerateOpenOptions) => {
        const spu = (options.defaultPrefix || '').trim()
        defaultSpu.value = spu
        prefixInput.value = spu
        targetCount.value = Math.max(options.count || 0, 1)
        excludeCodes.value = Array.isArray(options.excludeCodes) ? [...options.excludeCodes] : []
        sampleDigits.value = String(Math.floor(10000 + Math.random() * 90000))
        visible.value = true
        nextTick(() => {
            prefixInputRef.value?.focus()
        })
    }

    const handleConfirm = async () => {
        if (generating.value) return
        const cleanPrefix = prefixInput.value.trim().replace(/-+$/, '').trim()
        if (!cleanPrefix) {
            ElMessage.warning('请输入 SKU 编码前缀')
            prefixInputRef.value?.focus()
            return
        }

        generating.value = true
        try {
            const res = await crawlApi.generateSkus({
                prefix: cleanPrefix,
                count: targetCount.value,
                exclude_codes: excludeCodes.value,
            })
            if (res.code == 2000 && Array.isArray(res.data?.sku_codes)) {
                emits('generated', res.data.sku_codes, res.data.prefix || cleanPrefix)
                ElMessage.success(
                    res.msg || `已按前缀【${res.data.prefix || cleanPrefix}】重新生成 ${res.data.sku_codes.length} 个不重复 SKU 编码`
                )
                visible.value = false
            } else {
                ElMessage.error(res.msg || '生成 SKU 编码失败')
            }
        } finally {
            generating.value = false
        }
    }

    defineExpose({
        handleOpen,
    })
</script>

<style scoped lang="scss">
    .sku-gen-body {
        display: flex;
        flex-direction: column;
        gap: 12px;
        padding: 4px 0;
    }
    .sku-gen-row {
        display: flex;
        align-items: center;
        gap: 10px;

        :deep(.el-input) {
            flex: 1;
        }
    }
    .sku-gen-hint {
        display: flex;
        flex-direction: column;
        gap: 4px;
        font-size: 12px;
        color: var(--el-text-color-secondary);
        line-height: 1.5;
    }
    .hint-line {
        display: flex;
        align-items: center;
        gap: 6px;
        flex-wrap: wrap;
    }
    .preview-code {
        padding: 1px 6px;
        border-radius: 4px;
        background: var(--el-fill-color-light);
        color: var(--el-color-primary);
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        font-size: 12px;
    }
    .hint-sub {
        color: var(--el-text-color-secondary);

        strong {
            color: var(--el-text-color-primary);
        }
    }
</style>
