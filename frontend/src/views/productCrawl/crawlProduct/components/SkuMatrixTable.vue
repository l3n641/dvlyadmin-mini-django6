<template>
    <div id="sec-skus" class="dxm-section-card">
        <div class="dxm-section-header">
            <span class="dxm-section-title">
                价格与库存（变体 SKU 明细表 · 共 {{ skuRows.length }} 个 SKU）
            </span>
            <div class="dxm-header-actions">
                <el-input
                    v-if="skuRows.length > 10"
                    v-model.trim="filterKeyword"
                    placeholder="筛选 SKU 编码 / 属性值"
                    size="small"
                    clearable
                    style="width: 190px"
                    @input="currentPage = 1"
                />
                <template v-if="!disabled">
                    <el-button size="small" type="primary" plain @click="emits('generateCodes')">
                        一键生成 SKU 编码
                    </el-button>
                    <el-button size="small" icon="Plus" @click="emits('addRow')">
                        手动新增一行
                    </el-button>
                </template>
            </div>
        </div>

        <!-- 批量填充工具栏（始终作用于全部 SKU） -->
        <div v-if="!disabled" class="batch-fill-bar">
            <span class="batch-label">批量填充（全部 {{ skuRows.length }} 条）：</span>
            <input
                v-model.number="batchFill.goods_cost"
                type="number"
                min="0"
                step="0.01"
                placeholder="采购成本"
                class="batch-native-input"
                style="width: 88px"
            />
            <input
                v-model.number="batchFill.goods_price"
                type="number"
                min="0"
                step="0.01"
                placeholder="销售价格"
                class="batch-native-input"
                style="width: 88px"
            />
            <input
                v-model.number="batchFill.goods_weight"
                type="number"
                min="0"
                step="0.1"
                placeholder="重量(g)"
                class="batch-native-input"
                style="width: 80px"
            />
            <input
                v-model.number="batchFill.goods_w"
                type="number"
                min="0"
                step="0.1"
                placeholder="长(mm)"
                class="batch-native-input"
                style="width: 74px"
            />
            <input
                v-model.number="batchFill.goods_d"
                type="number"
                min="0"
                step="0.1"
                placeholder="宽(mm)"
                class="batch-native-input"
                style="width: 74px"
            />
            <input
                v-model.number="batchFill.goods_h"
                type="number"
                min="0"
                step="0.1"
                placeholder="高(mm)"
                class="batch-native-input"
                style="width: 74px"
            />
            <input
                v-model.number="batchFill.safety_stock"
                type="number"
                min="0"
                step="1"
                placeholder="安全库存"
                class="batch-native-input"
                style="width: 80px"
            />
            <el-button size="small" type="primary" @click="applyBatchFill">
                应用到全部 SKU
            </el-button>
        </div>

        <!-- 轻量原生表格：无每行 Popper/el-input-number 实例爆炸，数百 SKU 依旧秒开 -->
        <div class="sku-table-scroll">
            <table class="sku-native-table">
                <thead>
                    <tr>
                        <th class="col-index">#</th>
                        <th v-for="attrName in attrNames" :key="`th_${attrName}`" class="col-attr">
                            {{ attrName }}
                        </th>
                        <th class="col-code">
                            <span>SKU编码</span>
                            <span v-if="!disabled" class="col-batch-link" @click="emits('generateCodes')">(一键生成)</span>
                        </th>
                        <th class="col-barcode">
                            <span>条形码</span>
                            <span v-if="!disabled" class="col-batch-link" @click="promptColumnBatchFill('goods_barcode', '条形码', false)">(批量)</span>
                        </th>
                        <th class="col-num">
                            <span>采购成本(¥)</span>
                            <span v-if="!disabled" class="col-batch-link" @click="promptColumnBatchFill('goods_cost', '采购成本', true)">(批量)</span>
                        </th>
                        <th class="col-num">
                            <span>销售价格(¥)</span>
                            <span v-if="!disabled" class="col-batch-link" @click="promptColumnBatchFill('goods_price', '销售价格', true)">(批量)</span>
                        </th>
                        <th class="col-num-sm">
                            <span>重量(g)</span>
                            <span v-if="!disabled" class="col-batch-link" @click="promptColumnBatchFill('goods_weight', '重量(g)', true)">(批量)</span>
                        </th>
                        <th class="col-num-xs">
                            <span>长(mm)</span>
                            <span v-if="!disabled" class="col-batch-link" @click="promptColumnBatchFill('goods_w', '长度(mm)', true)">(批量)</span>
                        </th>
                        <th class="col-num-xs">
                            <span>宽(mm)</span>
                            <span v-if="!disabled" class="col-batch-link" @click="promptColumnBatchFill('goods_d', '宽度(mm)', true)">(批量)</span>
                        </th>
                        <th class="col-num-xs">
                            <span>高(mm)</span>
                            <span v-if="!disabled" class="col-batch-link" @click="promptColumnBatchFill('goods_h', '高度(mm)', true)">(批量)</span>
                        </th>
                        <th class="col-num-sm">
                            <span>安全库存</span>
                            <span v-if="!disabled" class="col-batch-link" @click="promptColumnBatchFill('safety_stock', '安全库存', true)">(批量)</span>
                        </th>
                        <th class="col-status">入库状态</th>
                        <th v-if="!disabled" class="col-action sticky-right">操作</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-if="pagedRows.length === 0">
                        <td :colspan="attrNames.length + (disabled ? 11 : 12)" class="empty-row-cell">
                            暂无匹配的 SKU 记录
                        </td>
                    </tr>
                    <tr v-for="item in pagedRows" :key="item.row._uid">
                        <td class="col-index">{{ item.globalIdx + 1 }}</td>
                        <td v-for="attrName in attrNames" :key="`td_${item.row._uid}_${attrName}`" class="col-attr">
                            <div class="sku-attr-input-wrap">
                                <span
                                    v-if="isColorAttrName(attrName) && getColorSwatch(item.row.spec_attrs?.[attrName])"
                                    class="color-dot"
                                    :style="{ background: getColorSwatch(item.row.spec_attrs?.[attrName]) || undefined }"
                                ></span>
                                <input
                                    v-model="item.row.spec_attrs[attrName]"
                                    type="text"
                                    :disabled="disabled"
                                    :placeholder="attrName"
                                    class="sku-native-input"
                                />
                            </div>
                        </td>
                        <td class="col-code">
                            <div class="sku-cell-wrap">
                                <input
                                    v-model.trim="item.row.sku_code"
                                    type="text"
                                    :disabled="disabled"
                                    placeholder="必填，唯一编码"
                                    class="sku-native-input has-apply"
                                />
                                <button
                                    v-if="!disabled"
                                    type="button"
                                    class="cell-apply-btn"
                                    title="应用此值到其他变种"
                                    @click="openApplyPopover($event, item.globalIdx, 'sku_code', 'SKU编码')"
                                >
                                    <el-icon><Promotion /></el-icon>
                                </button>
                            </div>
                        </td>
                        <td class="col-barcode">
                            <div class="sku-cell-wrap">
                                <input
                                    v-model.trim="item.row.goods_barcode"
                                    type="text"
                                    :disabled="disabled"
                                    placeholder="选填条形码"
                                    class="sku-native-input has-apply"
                                />
                                <button
                                    v-if="!disabled"
                                    type="button"
                                    class="cell-apply-btn"
                                    title="应用此值到其他变种"
                                    @click="openApplyPopover($event, item.globalIdx, 'goods_barcode', '条形码')"
                                >
                                    <el-icon><Promotion /></el-icon>
                                </button>
                            </div>
                        </td>
                        <td class="col-num">
                            <div class="sku-cell-wrap">
                                <input
                                    v-model.number="item.row.goods_cost"
                                    type="number"
                                    min="0"
                                    step="0.01"
                                    :disabled="disabled"
                                    class="sku-native-input num has-apply"
                                />
                                <button
                                    v-if="!disabled"
                                    type="button"
                                    class="cell-apply-btn"
                                    title="应用此值到其他变种"
                                    @click="openApplyPopover($event, item.globalIdx, 'goods_cost', '采购成本')"
                                >
                                    <el-icon><Promotion /></el-icon>
                                </button>
                            </div>
                        </td>
                        <td class="col-num">
                            <div class="sku-cell-wrap">
                                <input
                                    v-model.number="item.row.goods_price"
                                    type="number"
                                    min="0"
                                    step="0.01"
                                    :disabled="disabled"
                                    class="sku-native-input num has-apply"
                                />
                                <button
                                    v-if="!disabled"
                                    type="button"
                                    class="cell-apply-btn"
                                    title="应用此值到其他变种"
                                    @click="openApplyPopover($event, item.globalIdx, 'goods_price', '销售价格')"
                                >
                                    <el-icon><Promotion /></el-icon>
                                </button>
                            </div>
                        </td>
                        <td class="col-num-sm">
                            <div class="sku-cell-wrap">
                                <input
                                    v-model.number="item.row.goods_weight"
                                    type="number"
                                    min="0"
                                    step="0.1"
                                    :disabled="disabled"
                                    class="sku-native-input num has-apply"
                                />
                                <button
                                    v-if="!disabled"
                                    type="button"
                                    class="cell-apply-btn"
                                    title="应用此值到其他变种"
                                    @click="openApplyPopover($event, item.globalIdx, 'goods_weight', '重量')"
                                >
                                    <el-icon><Promotion /></el-icon>
                                </button>
                            </div>
                        </td>
                        <td class="col-num-xs">
                            <div class="sku-cell-wrap">
                                <input
                                    v-model.number="item.row.goods_w"
                                    type="number"
                                    min="0"
                                    step="0.1"
                                    :disabled="disabled"
                                    class="sku-native-input num has-apply"
                                />
                                <button
                                    v-if="!disabled"
                                    type="button"
                                    class="cell-apply-btn"
                                    title="应用此值到其他变种"
                                    @click="openApplyPopover($event, item.globalIdx, 'goods_w', '长度')"
                                >
                                    <el-icon><Promotion /></el-icon>
                                </button>
                            </div>
                        </td>
                        <td class="col-num-xs">
                            <div class="sku-cell-wrap">
                                <input
                                    v-model.number="item.row.goods_d"
                                    type="number"
                                    min="0"
                                    step="0.1"
                                    :disabled="disabled"
                                    class="sku-native-input num has-apply"
                                />
                                <button
                                    v-if="!disabled"
                                    type="button"
                                    class="cell-apply-btn"
                                    title="应用此值到其他变种"
                                    @click="openApplyPopover($event, item.globalIdx, 'goods_d', '宽度')"
                                >
                                    <el-icon><Promotion /></el-icon>
                                </button>
                            </div>
                        </td>
                        <td class="col-num-xs">
                            <div class="sku-cell-wrap">
                                <input
                                    v-model.number="item.row.goods_h"
                                    type="number"
                                    min="0"
                                    step="0.1"
                                    :disabled="disabled"
                                    class="sku-native-input num has-apply"
                                />
                                <button
                                    v-if="!disabled"
                                    type="button"
                                    class="cell-apply-btn"
                                    title="应用此值到其他变种"
                                    @click="openApplyPopover($event, item.globalIdx, 'goods_h', '高度')"
                                >
                                    <el-icon><Promotion /></el-icon>
                                </button>
                            </div>
                        </td>
                        <td class="col-num-sm">
                            <div class="sku-cell-wrap">
                                <input
                                    v-model.number="item.row.safety_stock"
                                    type="number"
                                    min="0"
                                    step="1"
                                    :disabled="disabled"
                                    class="sku-native-input num has-apply"
                                />
                                <button
                                    v-if="!disabled"
                                    type="button"
                                    class="cell-apply-btn"
                                    title="应用此值到其他变种"
                                    @click="openApplyPopover($event, item.globalIdx, 'safety_stock', '安全库存')"
                                >
                                    <el-icon><Promotion /></el-icon>
                                </button>
                            </div>
                        </td>
                        <td class="col-status">
                            <span v-if="item.row.linked_goods_id" class="status-pill claimed">已认领</span>
                            <span v-else class="status-pill pending">待认领</span>
                        </td>
                        <td v-if="!disabled" class="col-action sticky-right">
                            <button
                                type="button"
                                class="row-del-btn"
                                :disabled="skuRows.length <= 1"
                                @click="emits('removeRow', item.globalIdx)"
                            >
                                删除
                            </button>
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>

        <!-- 前端分页（超过单页条数时显示，避免一次性挂载上百行 DOM） -->
        <div v-if="filteredEntries.length > pageSize" class="sku-pager-bar">
            <span class="pager-info">
                共 {{ filteredEntries.length }} 条{{ filterKeyword ? `（已从 ${skuRows.length} 条中筛选）` : '' }}
            </span>
            <el-pagination
                v-model:current-page="currentPage"
                v-model:page-size="pageSize"
                :page-sizes="[20, 50, 100]"
                :total="filteredEntries.length"
                layout="sizes, prev, pager, next"
                size="small"
                background
            />
        </div>

        <!-- 全局唯一共享 Popover（替代原本每行 9 个 el-dropdown，实例数从数百个降至 1 个） -->
        <el-popover
            v-model:visible="applyPopoverVisible"
            :virtual-ref="applyTriggerEl"
            virtual-triggering
            trigger="click"
            placement="bottom-end"
            :width="220"
            popper-class="sku-apply-popover"
        >
            <div class="apply-menu-list">
                <div class="apply-menu-item" @click="executeApply('all')">
                    应用到全部 ({{ skuRows.length }} 条)
                </div>
                <div
                    v-for="seg in activeSegments"
                    :key="seg.attrName"
                    class="apply-menu-item"
                    @click="executeApply(`attr:${seg.attrName}`)"
                >
                    应用到同{{ seg.attrName }} ({{ seg.attrVal }})
                </div>
            </div>
        </el-popover>
    </div>
</template>

<script setup lang="ts">
    import { computed, ref, watch } from 'vue'
    import { ElMessage, ElMessageBox } from 'element-plus'
    import { Promotion } from '@element-plus/icons-vue'
    import {
        getColorSwatch,
        getSkuAttrSegments,
        isColorAttrName,
        type EditableSkuRow,
        type SkuAttrSegment,
    } from './specHelper'

    type SkuEditableField =
        | 'sku_code'
        | 'goods_barcode'
        | 'goods_cost'
        | 'goods_price'
        | 'goods_weight'
        | 'goods_w'
        | 'goods_d'
        | 'goods_h'
        | 'safety_stock'

    const props = defineProps<{
        skuRows: EditableSkuRow[]
        attrNames: string[]
        disabled?: boolean
    }>()

    const emits = defineEmits<{
        generateCodes: []
        addRow: []
        removeRow: [index: number]
    }>()

    const filterKeyword = ref('')
    const currentPage = ref(1)
    const pageSize = ref(20)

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

    const pagedRows = computed(() => {
        const start = (currentPage.value - 1) * pageSize.value
        return filteredEntries.value.slice(start, start + pageSize.value)
    })

    // 批量填充栏
    const batchFill = ref<{
        goods_cost?: number | ''
        goods_price?: number | ''
        goods_weight?: number | ''
        goods_w?: number | ''
        goods_d?: number | ''
        goods_h?: number | ''
        safety_stock?: number | ''
    }>({
        goods_cost: '',
        goods_price: '',
        goods_weight: '',
        goods_w: '',
        goods_d: '',
        goods_h: '',
        safety_stock: '',
    })

    const isValidNum = (v: unknown): v is number => typeof v === 'number' && !Number.isNaN(v) && v >= 0

    const applyBatchFill = () => {
        let count = 0
        const bf = batchFill.value
        for (const row of props.skuRows) {
            if (isValidNum(bf.goods_cost)) { row.goods_cost = bf.goods_cost; count++ }
            if (isValidNum(bf.goods_price)) { row.goods_price = bf.goods_price; count++ }
            if (isValidNum(bf.goods_weight)) { row.goods_weight = bf.goods_weight; count++ }
            if (isValidNum(bf.goods_w)) { row.goods_w = bf.goods_w; count++ }
            if (isValidNum(bf.goods_d)) { row.goods_d = bf.goods_d; count++ }
            if (isValidNum(bf.goods_h)) { row.goods_h = bf.goods_h; count++ }
            if (isValidNum(bf.safety_stock)) { row.safety_stock = Math.round(bf.safety_stock); count++ }
        }
        if (count > 0) {
            ElMessage.success(`已批量填充到全部 ${props.skuRows.length} 个 SKU`)
        } else {
            ElMessage.warning('请先在批量填充栏输入要修改的数值')
        }
    }

    const promptColumnBatchFill = (field: SkuEditableField, fieldLabel: string, isNumeric = true) => {
        ElMessageBox.prompt(`请输入要批量应用到全部变种的【${fieldLabel}】：`, `批量设置${fieldLabel}`, {
            confirmButtonText: '确定应用',
            cancelButtonText: '取消',
            inputPlaceholder: `请输入${fieldLabel}`,
        }).then(({ value }) => {
            const raw = (value || '').trim()
            if (!raw) return
            if (isNumeric) {
                const num = Number(raw)
                if (Number.isNaN(num) || num < 0) {
                    ElMessage.warning('请输入有效的非负数字')
                    return
                }
                for (const row of props.skuRows) {
                    ;(row as any)[field] = field === 'safety_stock' ? Math.round(num) : num
                }
            } else {
                for (const row of props.skuRows) {
                    ;(row as any)[field] = raw
                }
            }
            ElMessage.success(`已批量设置全部 ${props.skuRows.length} 个变种的${fieldLabel}`)
        }).catch(() => {})
    }

    // 单例虚拟 Popover 状态
    const applyPopoverVisible = ref(false)
    const applyTriggerEl = ref<HTMLElement | null>(null)
    const activeCtx = ref<{
        sourceIdx: number
        field: SkuEditableField
        fieldLabel: string
    } | null>(null)
    const activeSegments = ref<SkuAttrSegment[]>([])

    const openApplyPopover = (
        evt: MouseEvent,
        globalIdx: number,
        field: SkuEditableField,
        fieldLabel: string
    ) => {
        const targetEl = evt.currentTarget as HTMLElement | null
        const sourceRow = props.skuRows[globalIdx]
        if (!targetEl || !sourceRow) return

        // 若再次点击同一个按钮则关闭
        if (applyPopoverVisible.value && applyTriggerEl.value === targetEl) {
            applyPopoverVisible.value = false
            return
        }

        applyTriggerEl.value = targetEl
        activeCtx.value = { sourceIdx: globalIdx, field, fieldLabel }
        activeSegments.value = getSkuAttrSegments(sourceRow, props.attrNames)
        applyPopoverVisible.value = true
    }

    const executeApply = (cmd: string) => {
        applyPopoverVisible.value = false
        if (!activeCtx.value) return
        const { sourceIdx, field, fieldLabel } = activeCtx.value
        const sourceRow = props.skuRows[sourceIdx]
        if (!sourceRow) return

        const val = sourceRow[field]
        if (val === undefined || val === null || val === '') {
            ElMessage.warning(`请先在当前行输入${fieldLabel}`)
            return
        }

        let affectedCount = 0
        if (cmd === 'all') {
            props.skuRows.forEach((row, idx) => {
                if (field === 'sku_code') {
                    row.sku_code = idx === sourceIdx ? String(val) : `${val}-${idx + 1}`
                } else {
                    ;(row as any)[field] = val
                }
                affectedCount++
            })
            ElMessage.success(`已将${fieldLabel}【${val}】应用到全部 ${affectedCount} 个变种`)
            return
        }

        if (cmd.startsWith('attr:')) {
            const attrName = cmd.slice(5)
            const targetVal = (sourceRow.spec_attrs?.[attrName] || '').trim()
            props.skuRows.forEach((row, idx) => {
                if ((row.spec_attrs?.[attrName] || '').trim() === targetVal) {
                    if (field === 'sku_code') {
                        row.sku_code = idx === sourceIdx ? String(val) : `${val}-${idx + 1}`
                    } else {
                        ;(row as any)[field] = val
                    }
                    affectedCount++
                }
            })
            ElMessage.success(`已将${fieldLabel}【${val}】应用到同${attrName}(${targetVal})的 ${affectedCount} 个变种`)
        }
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
    .dxm-header-actions {
        display: flex;
        align-items: center;
        gap: 8px;
        flex-wrap: wrap;
    }
    .batch-fill-bar {
        display: flex;
        align-items: center;
        gap: 6px;
        flex-wrap: wrap;
        padding: 8px 10px;
        margin-bottom: 10px;
        background: var(--el-color-primary-light-9);
        border: 1px solid var(--el-color-primary-light-7);
        border-radius: 6px;
    }
    .batch-label {
        font-size: 12px;
        font-weight: 600;
        color: var(--el-color-primary);
    }
    .batch-native-input {
        height: 24px;
        padding: 0 7px;
        font-size: 12px;
        color: var(--el-text-color-regular);
        background: var(--el-fill-color-blank);
        border: 1px solid var(--el-border-color);
        border-radius: 4px;
        outline: none;
        box-sizing: border-box;

        &:focus {
            border-color: var(--el-color-primary);
        }
    }
    .sku-table-scroll {
        width: 100%;
        max-height: 520px;
        overflow: auto;
        border: 1px solid var(--el-border-color-lighter);
        border-radius: 4px;
    }
    .sku-native-table {
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        font-size: 12px;
        color: var(--el-text-color-regular);

        th, td {
            padding: 6px 8px;
            border-right: 1px solid var(--el-border-color-lighter);
            border-bottom: 1px solid var(--el-border-color-lighter);
            background: var(--el-bg-color);
            vertical-align: middle;
        }
        th:last-child, td:last-child {
            border-right: none;
        }
        thead th {
            position: sticky;
            top: 0;
            z-index: 2;
            background: var(--el-fill-color-light);
            font-weight: 600;
            color: var(--el-text-color-secondary);
            white-space: nowrap;
            text-align: left;
        }
        tbody tr:hover td {
            background: var(--el-fill-color-lighter);
        }
        .sticky-right {
            position: sticky;
            right: 0;
            z-index: 1;
            box-shadow: -2px 0 6px rgba(0, 0, 0, 0.04);
        }
        thead th.sticky-right {
            z-index: 3;
        }
    }
    .col-index { width: 42px; text-align: center !important; color: var(--el-text-color-secondary); }
    .col-attr { min-width: 115px; }
    .col-code { min-width: 195px; }
    .col-barcode { min-width: 145px; }
    .col-num { width: 116px; min-width: 116px; }
    .col-num-sm { width: 106px; min-width: 106px; }
    .col-num-xs { width: 96px; min-width: 96px; }
    .col-status { width: 76px; text-align: center !important; white-space: nowrap; }
    .col-action { width: 58px; text-align: center !important; white-space: nowrap; }
    .empty-row-cell {
        text-align: center;
        padding: 20px !important;
        color: var(--el-text-color-secondary);
    }
    .col-batch-link {
        margin-left: 3px;
        color: var(--el-color-primary);
        cursor: pointer;
        font-weight: normal;
        font-size: 11px;

        &:hover {
            text-decoration: underline;
        }
    }
    .sku-attr-input-wrap {
        display: flex;
        align-items: center;
        gap: 5px;
    }
    .color-dot {
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        border: 1px solid rgba(0, 0, 0, 0.2);
        flex-shrink: 0;
    }
    .sku-cell-wrap {
        position: relative;
        display: flex;
        align-items: center;
        width: 100%;
    }
    .sku-native-input {
        width: 100%;
        height: 24px;
        padding: 0 7px;
        font-size: 12px;
        color: var(--el-text-color-primary);
        background: var(--el-fill-color-blank);
        border: 1px solid var(--el-border-color);
        border-radius: 4px;
        outline: none;
        box-sizing: border-box;
        transition: border-color 0.15s;

        &.has-apply {
            padding-right: 24px;
        }
        &.num {
            font-variant-numeric: tabular-nums;
        }
        &:hover:not(:disabled) {
            border-color: var(--el-border-color-hover);
        }
        &:focus {
            border-color: var(--el-color-primary);
        }
        &:disabled {
            background: var(--el-disabled-bg-color);
            color: var(--el-disabled-text-color);
            cursor: not-allowed;
        }
    }
    /* 隐藏 number 上下箭头以节省单元格空间 */
    .sku-native-input::-webkit-outer-spin-button,
    .sku-native-input::-webkit-inner-spin-button,
    .batch-native-input::-webkit-outer-spin-button,
    .batch-native-input::-webkit-inner-spin-button {
        -webkit-appearance: none;
        margin: 0;
    }
    .cell-apply-btn {
        position: absolute;
        right: 3px;
        top: 50%;
        transform: translateY(-50%);
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 18px;
        height: 18px;
        padding: 0;
        border: none;
        border-radius: 3px;
        background: transparent;
        color: var(--el-color-primary);
        cursor: pointer;
        opacity: 0.65;
        transition: opacity 0.15s, background-color 0.15s;

        &:hover {
            opacity: 1;
            background: var(--el-color-primary-light-9);
        }
    }
    .status-pill {
        display: inline-block;
        padding: 1px 6px;
        border-radius: 4px;
        font-size: 11px;

        &.claimed {
            color: var(--el-color-success);
            background: var(--el-color-success-light-9);
            border: 1px solid var(--el-color-success-light-7);
        }
        &.pending {
            color: var(--el-text-color-secondary);
            background: var(--el-fill-color-light);
            border: 1px solid var(--el-border-color-lighter);
        }
    }
    .row-del-btn {
        padding: 0;
        border: none;
        background: transparent;
        font-size: 12px;
        color: var(--el-color-danger);
        cursor: pointer;

        &:hover:not(:disabled) {
            opacity: 0.8;
        }
        &:disabled {
            color: var(--el-text-color-placeholder);
            cursor: not-allowed;
        }
    }
    .sku-pager-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-top: 10px;
        gap: 12px;
        flex-wrap: wrap;
    }
    .pager-info {
        font-size: 12px;
        color: var(--el-text-color-secondary);
    }
    .apply-menu-list {
        display: flex;
        flex-direction: column;
        gap: 2px;
    }
    .apply-menu-item {
        padding: 6px 10px;
        font-size: 12px;
        border-radius: 4px;
        color: var(--el-text-color-regular);
        cursor: pointer;
        transition: background-color 0.12s, color 0.12s;

        &:hover {
            background: var(--el-color-primary-light-9);
            color: var(--el-color-primary);
        }
    }
</style>
