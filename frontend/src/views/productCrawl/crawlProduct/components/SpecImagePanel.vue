<template>
    <div id="sec-spec-images" class="dxm-section-card">
        <div class="dxm-section-header">
            <span class="dxm-section-title">规格附图（按每个变种 SKU 配置图片组）</span>
            <span class="dxm-section-sub">
                每个 SKU 可独立配置最多 50 张图片，并可通过「图片应用到」一键同步给所有变种或同属性变种
            </span>
            <div v-if="skuRows.length > 8" class="dxm-header-actions">
                <el-input
                    v-model.trim="filterKeyword"
                    placeholder="筛选 SKU / 属性值"
                    size="small"
                    clearable
                    style="width: 190px"
                    @input="currentPage = 1"
                />
            </div>
        </div>

        <div v-if="skuRows.length === 0" class="empty-spec-tip">
            请先在上方「变体设置」或「价格与库存」中生成变种 SKU
        </div>
        <div v-else class="spec-image-groups">
            <div
                v-for="item in pagedEntries"
                :key="item.row._uid"
                class="spec-group-card"
            >
                <!-- 顶部第一行：变种属性 + 右侧「图片应用到」按钮（复用单个共享 Popover） -->
                <div class="spec-group-header">
                    <div class="spec-group-title">
                        <template v-if="item.segments.length > 0">
                            <span class="variant-attr-label">变种属性:</span>
                            <span
                                v-for="(seg, segIdx) in item.segments"
                                :key="seg.attrName"
                                class="variant-attr-seg"
                            >
                                <span
                                    v-if="isColorAttrName(seg.attrName) && getColorSwatch(seg.attrVal)"
                                    class="color-dot"
                                    :style="{ background: getColorSwatch(seg.attrVal) || undefined }"
                                ></span>
                                <strong>{{ seg.attrName }}:</strong> {{ seg.attrVal }}<template v-if="segIdx < item.segments.length - 1">,</template>
                            </span>
                        </template>
                        <el-tag v-else size="small" type="warning" effect="plain">单品</el-tag>
                        <el-tag size="small" type="info" effect="plain" style="margin-left: 6px;">
                            SKU: {{ item.row.sku_code || `#${item.globalIdx + 1}` }}
                        </el-tag>
                    </div>
                    <div v-if="!disabled && skuRows.length > 1" class="spec-group-actions">
                        <span
                            class="apply-to-trigger"
                            @click="openApplyToPopover($event, item.globalIdx)"
                        >
                            图片应用到
                            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
                        </span>
                    </div>
                </div>

                <!-- 顶部第二行：「选择图片」按钮（复用单个共享 Popover） + 计数 -->
                <div class="spec-toolbar-row">
                    <el-button
                        v-if="!disabled"
                        size="small"
                        @click="openPickerPopover($event, item.globalIdx)"
                    >
                        选择图片
                        <el-icon class="el-icon--right"><ArrowDown /></el-icon>
                    </el-button>
                    <span class="spec-img-count">
                        ({{ (item.row.sku_images || []).length }}/50) 张图片
                    </span>
                </div>

                <!-- 图片网格列表：使用轻量原生 lazy img + 单例预览器 -->
                <div class="spec-group-body">
                    <div
                        v-for="(sUrl, sIdx) in item.row.sku_images || []"
                        :key="`${sUrl}_${sIdx}`"
                        class="spec-img-card"
                        :class="{ 'is-sku-main': sIdx === 0 }"
                    >
                        <div class="spec-img-wrap" @click="openImagePreview(item.row.sku_images || [], sIdx)">
                            <img
                                :src="resolveMediaUrl(sUrl)"
                                loading="lazy"
                                class="spec-thumb"
                                alt="SKU图片"
                            />
                            <span v-if="sIdx === 0" class="sku-main-tag">SKU主图</span>
                        </div>
                        <div v-if="!disabled" class="spec-card-footer">
                            <button
                                v-if="sIdx > 0"
                                type="button"
                                class="spec-link-btn primary"
                                title="设为该SKU主图"
                                @click="setSkuPrimaryImage(item.globalIdx, sIdx)"
                            >
                                设为主图
                            </button>
                            <span v-else class="sku-primary-text">首图</span>
                            <button
                                type="button"
                                class="spec-link-btn danger"
                                title="移除此图片"
                                @click="removeImageFromSku(item.globalIdx, sIdx)"
                            >
                                删除
                            </button>
                        </div>
                    </div>

                    <!-- 快捷本地上传按钮（触发全局唯一隐藏 input[type=file]） -->
                    <div
                        v-if="!disabled"
                        class="spec-upload-mini"
                        @click="triggerLocalUpload(item.globalIdx)"
                    >
                        <el-icon :size="20"><Plus /></el-icon>
                        <span>添加图片</span>
                    </div>
                </div>
            </div>
        </div>

        <!-- 前端分页（默认每页 8 个 SKU 卡片） -->
        <div v-if="filteredEntries.length > pageSize" class="spec-pager-bar">
            <span class="pager-info">
                共 {{ filteredEntries.length }} 个 SKU 规格附图{{ filterKeyword ? `（已从 ${skuRows.length} 个中筛选）` : '' }}
            </span>
            <el-pagination
                v-model:current-page="currentPage"
                v-model:page-size="pageSize"
                :page-sizes="[8, 16, 30]"
                :total="filteredEntries.length"
                layout="sizes, prev, pager, next"
                size="small"
                background
            />
        </div>

        <!-- 全局唯一隐藏文件选择器（替代原本每个 SKU 挂载一个 el-upload） -->
        <input
            ref="fileInputRef"
            type="file"
            multiple
            accept="image/jpeg,image/png,image/gif,image/bmp,image/webp"
            style="display: none"
            @change="handleNativeFileChange"
        />

        <!-- 全局唯一共享「图片应用到」Popover -->
        <el-popover
            v-model:visible="applyToVisible"
            :virtual-ref="applyToTriggerEl"
            virtual-triggering
            trigger="click"
            placement="bottom-end"
            :width="230"
        >
            <div class="pop-menu-list">
                <div class="pop-menu-item" @click="executeApplyImages('all')">
                    所有变种 ({{ skuRows.length }} 个)
                </div>
                <div
                    v-for="seg in applyToSegments"
                    :key="seg.attrName"
                    class="pop-menu-item"
                    @click="executeApplyImages(`attr:${seg.attrName}`)"
                >
                    同「{{ seg.attrName }}」({{ seg.attrVal }}) 的变种
                </div>
            </div>
        </el-popover>

        <!-- 全局唯一共享「选择图片」Popover（轮播图缩略图仅在打开时才按需渲染） -->
        <el-popover
            v-model:visible="pickerVisible"
            :virtual-ref="pickerTriggerEl"
            virtual-triggering
            trigger="click"
            placement="bottom-start"
            :width="250"
        >
            <div v-if="pickerVisible" class="pop-menu-list">
                <div class="pop-menu-item" @click="executePickerCmd('local_upload')">本地上传图片</div>
                <div class="pop-menu-item" @click="executePickerCmd('gallery')">从系统图册选择</div>
                <div class="pop-menu-item" @click="executePickerCmd('network_url')">输入网络图片 URL</div>
                <template v-if="extraImages.length > 0">
                    <div class="pop-divider"></div>
                    <div class="pop-menu-item primary" @click="executePickerCmd('copy_all_main')">
                        一键引用全部产品轮播图 ({{ extraImages.length }}张)
                    </div>
                    <div class="picker-gallery-scroll">
                        <div
                            v-for="(mUrl, mIdx) in extraImages"
                            :key="`${mUrl}_${mIdx}`"
                            class="pop-menu-item picker-menu-item"
                            @click="executePickerCmd(`main:${mUrl}`)"
                        >
                            <img :src="resolveMediaUrl(mUrl)" loading="lazy" class="picker-thumb" />
                            <span>引用产品轮播图 #{{ mIdx + 1 }}</span>
                        </div>
                    </div>
                </template>
            </div>
        </el-popover>

        <!-- 全局唯一图片预览器 -->
        <el-image-viewer
            v-if="previewVisible"
            :url-list="previewList"
            :initial-index="previewInitialIndex"
            teleported
            hide-on-click-modal
            @close="previewVisible = false"
        />
    </div>
</template>

<script setup lang="ts">
    import { computed, ref, watch } from 'vue'
    import { ElMessage, ElMessageBox } from 'element-plus'
    import { ArrowDown, Plus } from '@element-plus/icons-vue'
    import {
        getColorSwatch,
        getSkuAttrSegments,
        isColorAttrName,
        resolveMediaUrl,
        type EditableSkuRow,
        type SkuAttrSegment,
    } from './specHelper'

    const props = defineProps<{
        skuRows: EditableSkuRow[]
        attrNames: string[]
        extraImages: string[]
        mainImage: string
        disabled?: boolean
        uploadFiles: (files: File[]) => Promise<string[]>
    }>()

    const emits = defineEmits<{
        openGallery: [skuGlobalIdx: number]
    }>()

    const filterKeyword = ref('')
    const currentPage = ref(1)
    const pageSize = ref(8)

    const filteredEntries = computed(() => {
        const kw = filterKeyword.value.trim().toLowerCase()
        const result: Array<{ row: EditableSkuRow; globalIdx: number }> = []
        props.skuRows.forEach((row, idx) => {
            if (!kw) {
                result.push({ row, globalIdx: idx })
                return
            }
            const codeHit = (row.sku_code || '').toLowerCase().includes(kw)
            const attrHit = Object.values(row.spec_attrs || {}).some(v =>
                String(v || '').toLowerCase().includes(kw)
            )
            if (codeHit || attrHit) {
                result.push({ row, globalIdx: idx })
            }
        })
        return result
    })

    watch(
        () => filteredEntries.value.length,
        (total) => {
            const maxPage = Math.max(1, Math.ceil(total / pageSize.value))
            if (currentPage.value > maxPage) {
                currentPage.value = maxPage
            }
        }
    )

    const pagedEntries = computed(() => {
        const start = (currentPage.value - 1) * pageSize.value
        return filteredEntries.value.slice(start, start + pageSize.value).map(entry => ({
            ...entry,
            segments: getSkuAttrSegments(entry.row, props.attrNames),
        }))
    })

    const syncSkuImagesState = (skuRow: EditableSkuRow, urls: string[]) => {
        const cleaned: string[] = []
        for (const u of urls) {
            const trimmed = (u || '').trim()
            if (trimmed && !cleaned.includes(trimmed) && cleaned.length < 50) {
                cleaned.push(trimmed)
            }
        }
        skuRow.sku_images = cleaned
        skuRow.sku_image = cleaned[0] || props.mainImage || ''
    }

    const addImagesToSku = (skuGlobalIdx: number, urls: string[]) => {
        const row = props.skuRows[skuGlobalIdx]
        if (!row) return
        const current = Array.isArray(row.sku_images) ? [...row.sku_images] : []
        syncSkuImagesState(row, [...current, ...urls])
    }

    const removeImageFromSku = (skuGlobalIdx: number, imgIdx: number) => {
        const row = props.skuRows[skuGlobalIdx]
        if (!row || !Array.isArray(row.sku_images)) return
        const list = [...row.sku_images]
        list.splice(imgIdx, 1)
        syncSkuImagesState(row, list)
    }

    const setSkuPrimaryImage = (skuGlobalIdx: number, imgIdx: number) => {
        const row = props.skuRows[skuGlobalIdx]
        if (!row || !Array.isArray(row.sku_images)) return
        const list = [...row.sku_images]
        const [target] = list.splice(imgIdx, 1)
        if (target) {
            list.unshift(target)
            syncSkuImagesState(row, list)
        }
    }

    // 单例原生文件上传
    const fileInputRef = ref<HTMLInputElement | null>(null)
    const uploadTargetIdx = ref<number>(-1)

    const triggerLocalUpload = (skuGlobalIdx: number) => {
        uploadTargetIdx.value = skuGlobalIdx
        if (fileInputRef.value) {
            fileInputRef.value.value = ''
            fileInputRef.value.click()
        }
    }

    const handleNativeFileChange = async (evt: Event) => {
        const input = evt.target as HTMLInputElement
        const files = input.files ? Array.from(input.files) : []
        if (!files.length || uploadTargetIdx.value < 0) return

        const allowedTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/bmp', 'image/webp']
        const validFiles: File[] = []
        for (const f of files) {
            if (!allowedTypes.includes(f.type)) {
                ElMessage.error(`文件 ${f.name} 格式不支持`)
                continue
            }
            if (f.size / 1024 / 1024 > 10) {
                ElMessage.error(`文件 ${f.name} 大小超过 10MB`)
                continue
            }
            validFiles.push(f)
        }
        if (!validFiles.length) return

        try {
            const urls = await props.uploadFiles(validFiles)
            if (urls.length > 0) {
                addImagesToSku(uploadTargetIdx.value, urls)
            }
        } catch (err: any) {
            ElMessage.error(err?.message || '规格图上传失败')
        }
    }

    // 单例「图片应用到」Popover
    const applyToVisible = ref(false)
    const applyToTriggerEl = ref<HTMLElement | null>(null)
    const applyToSourceIdx = ref<number>(-1)
    const applyToSegments = ref<SkuAttrSegment[]>([])

    const openApplyToPopover = (evt: MouseEvent, skuGlobalIdx: number) => {
        const el = evt.currentTarget as HTMLElement | null
        const row = props.skuRows[skuGlobalIdx]
        if (!el || !row) return
        if (applyToVisible.value && applyToTriggerEl.value === el) {
            applyToVisible.value = false
            return
        }
        applyToTriggerEl.value = el
        applyToSourceIdx.value = skuGlobalIdx
        applyToSegments.value = getSkuAttrSegments(row, props.attrNames)
        applyToVisible.value = true
    }

    const executeApplyImages = (cmd: string) => {
        applyToVisible.value = false
        const sourceRow = props.skuRows[applyToSourceIdx.value]
        if (!sourceRow) return
        const sourceImgs = Array.isArray(sourceRow.sku_images) ? [...sourceRow.sku_images] : []
        if (sourceImgs.length === 0) {
            ElMessage.warning('当前变种尚未设置图片，请先添加图片后再应用')
            return
        }

        let affectedCount = 0
        if (cmd === 'all') {
            for (const row of props.skuRows) {
                syncSkuImagesState(row, sourceImgs)
                affectedCount++
            }
            ElMessage.success(`已将当前图片组 (${sourceImgs.length}张) 应用到全部 ${affectedCount} 个变种`)
            return
        }

        if (cmd.startsWith('attr:')) {
            const attrName = cmd.slice(5)
            const targetVal = (sourceRow.spec_attrs?.[attrName] || '').trim()
            for (const row of props.skuRows) {
                if ((row.spec_attrs?.[attrName] || '').trim() === targetVal) {
                    syncSkuImagesState(row, sourceImgs)
                    affectedCount++
                }
            }
            ElMessage.success(`已将当前图片组 (${sourceImgs.length}张) 应用到同「${attrName}: ${targetVal}」的 ${affectedCount} 个变种`)
        }
    }

    // 单例「选择图片」Popover
    const pickerVisible = ref(false)
    const pickerTriggerEl = ref<HTMLElement | null>(null)
    const pickerTargetIdx = ref<number>(-1)

    const openPickerPopover = (evt: MouseEvent, skuGlobalIdx: number) => {
        const el = evt.currentTarget as HTMLElement | null
        if (!el) return
        if (pickerVisible.value && pickerTriggerEl.value === el) {
            pickerVisible.value = false
            return
        }
        pickerTriggerEl.value = el
        pickerTargetIdx.value = skuGlobalIdx
        pickerVisible.value = true
    }

    const executePickerCmd = (cmd: string) => {
        pickerVisible.value = false
        const skuIdx = pickerTargetIdx.value
        if (skuIdx < 0) return

        if (cmd === 'local_upload') {
            triggerLocalUpload(skuIdx)
        } else if (cmd === 'gallery') {
            emits('openGallery', skuIdx)
        } else if (cmd === 'network_url') {
            ElMessageBox.prompt('请输入或粘贴网络图片 URL 地址：', '添加 SKU 规格图片', {
                confirmButtonText: '添加',
                cancelButtonText: '取消',
                inputPlaceholder: 'https://...',
            }).then(({ value }) => {
                if (value && value.trim()) {
                    addImagesToSku(skuIdx, [value.trim()])
                }
            }).catch(() => {})
        } else if (cmd === 'copy_all_main') {
            addImagesToSku(skuIdx, props.extraImages)
        } else if (cmd.startsWith('main:')) {
            const url = cmd.slice(5)
            if (url) addImagesToSku(skuIdx, [url])
        }
    }

    // 单例图片预览器
    const previewVisible = ref(false)
    const previewList = ref<string[]>([])
    const previewInitialIndex = ref(0)

    const openImagePreview = (urls: string[], index: number) => {
        if (!urls.length) return
        previewList.value = urls.map(u => resolveMediaUrl(u))
        previewInitialIndex.value = index
        previewVisible.value = true
    }
</script>

<style scoped lang="scss">
    .dxm-section-card {
        border: 1px solid var(--el-border-color-lighter);
        border-radius: 8px;
        padding: 14px 16px;
        margin-bottom: 14px;
        background: var(--el-bg-color);
    }
    .dxm-section-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        padding-bottom: 10px;
        margin-bottom: 12px;
        border-bottom: 1px solid var(--el-border-color-extra-light);
        flex-wrap: wrap;
    }
    .dxm-section-title {
        font-size: 14px;
        font-weight: 600;
        color: var(--el-text-color-primary);
        border-left: 3px solid var(--el-color-primary);
        padding-left: 8px;
    }
    .dxm-section-sub {
        font-size: 12px;
        color: var(--el-text-color-secondary);
        margin-right: auto;
    }
    .dxm-header-actions {
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .empty-spec-tip {
        font-size: 12px;
        color: var(--el-text-color-secondary);
        padding: 12px;
        text-align: center;
    }
    .spec-image-groups {
        display: flex;
        flex-direction: column;
        gap: 12px;
    }
    .spec-group-card {
        border: 1px solid var(--el-border-color-lighter);
        border-radius: 6px;
        padding: 12px 14px;
        background: var(--el-fill-color-light);
    }
    .spec-group-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 8px;
        flex-wrap: wrap;
        gap: 8px;
    }
    .spec-group-title {
        display: flex;
        align-items: center;
        gap: 6px;
        font-size: 13px;
        flex-wrap: wrap;
        color: var(--el-text-color-regular);
    }
    .variant-attr-label {
        color: var(--el-text-color-secondary);
    }
    .variant-attr-seg {
        display: inline-flex;
        align-items: center;
        gap: 3px;
        color: var(--el-text-color-primary);
    }
    .color-dot {
        display: inline-block;
        width: 11px;
        height: 11px;
        border-radius: 50%;
        border: 1px solid rgba(0, 0, 0, 0.2);
    }
    .apply-to-trigger {
        font-size: 13px;
        color: var(--el-color-primary);
        cursor: pointer;
        display: inline-flex;
        align-items: center;
        user-select: none;
        font-weight: 500;

        &:hover {
            opacity: 0.85;
        }
    }
    .spec-toolbar-row {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 10px;
    }
    .spec-img-count {
        font-size: 12px;
        color: var(--el-text-color-secondary);
    }
    .spec-group-body {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        align-items: flex-start;
    }
    .spec-img-card {
        width: 104px;
        border: 1px solid var(--el-border-color);
        border-radius: 6px;
        overflow: hidden;
        background: var(--el-fill-color-blank);

        &.is-sku-main {
            border-color: var(--el-color-primary);
            box-shadow: 0 0 0 1px var(--el-color-primary-light-5);
        }
    }
    .spec-img-wrap {
        position: relative;
        width: 104px;
        height: 104px;
        cursor: zoom-in;
    }
    .spec-thumb {
        width: 104px;
        height: 104px;
        object-fit: cover;
        display: block;
    }
    .sku-main-tag {
        position: absolute;
        left: 4px;
        top: 4px;
        padding: 1px 5px;
        font-size: 10px;
        background: var(--el-color-primary);
        color: #fff;
        border-radius: 3px;
        pointer-events: none;
    }
    .spec-card-footer {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 3px 6px;
        background: var(--el-fill-color-light);
        border-top: 1px solid var(--el-border-color-lighter);
    }
    .sku-primary-text {
        font-size: 11px;
        color: var(--el-color-primary);
    }
    .spec-link-btn {
        padding: 0;
        border: none;
        background: transparent;
        font-size: 11px;
        cursor: pointer;

        &.primary {
            color: var(--el-color-primary);
        }
        &.danger {
            color: var(--el-color-danger);
        }
        &:hover {
            opacity: 0.8;
        }
    }
    .spec-upload-mini {
        width: 104px;
        height: 131px;
        border: 1px dashed var(--el-border-color);
        border-radius: 6px;
        background: var(--el-fill-color-blank);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 6px;
        font-size: 12px;
        color: var(--el-text-color-secondary);
        cursor: pointer;

        &:hover {
            border-color: var(--el-color-primary);
            color: var(--el-color-primary);
        }
    }
    .spec-pager-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-top: 12px;
        gap: 12px;
        flex-wrap: wrap;
    }
    .pager-info {
        font-size: 12px;
        color: var(--el-text-color-secondary);
    }
    .pop-menu-list {
        display: flex;
        flex-direction: column;
        gap: 2px;
    }
    .pop-menu-item {
        padding: 6px 10px;
        font-size: 12px;
        border-radius: 4px;
        color: var(--el-text-color-regular);
        cursor: pointer;
        transition: background-color 0.12s, color 0.12s;

        &.primary {
            color: var(--el-color-primary);
            font-weight: 500;
        }
        &:hover {
            background: var(--el-color-primary-light-9);
            color: var(--el-color-primary);
        }
    }
    .pop-divider {
        height: 1px;
        background: var(--el-border-color-lighter);
        margin: 4px 0;
    }
    .picker-gallery-scroll {
        max-height: 220px;
        overflow-y: auto;
    }
    .picker-menu-item {
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .picker-thumb {
        width: 30px;
        height: 30px;
        object-fit: cover;
        border-radius: 4px;
        flex-shrink: 0;
    }
</style>
