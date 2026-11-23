<template>
    <div id="sec-variants" class="dxm-section-card">
        <div class="dxm-section-header">
            <span class="dxm-section-title">变体设置（多规格生成器）</span>
            <span class="dxm-section-sub">
                按需添加任意变体属性（颜色/规格/材质/插头等）；增删属性值后下方「价格与库存」及「规格附图」自动按笛卡尔积同步
            </span>
            <div v-if="!disabled" class="dxm-header-actions">
                <el-button
                    size="small"
                    plain
                    :disabled="hasAttr('颜色')"
                    @click="addAttribute('颜色')"
                >
                    + 颜色
                </el-button>
                <el-button
                    size="small"
                    plain
                    :disabled="hasAttr('规格')"
                    @click="addAttribute('规格')"
                >
                    + 规格
                </el-button>
                <el-input
                    v-model.trim="newAttrNameInput"
                    placeholder="自定义属性（如：材质/容量/插头）"
                    size="small"
                    clearable
                    style="width: 215px"
                    @keyup.enter="handleAddCustomAttribute"
                />
                <el-button size="small" type="primary" icon="Plus" @click="handleAddCustomAttribute">
                    添加属性
                </el-button>
            </div>
        </div>

        <div v-if="attributes.length === 0" class="empty-spec-tip">
            当前为<strong>单品模式</strong>（无变体属性）。如需多规格变体，可点击右上角快捷添加「颜色」「规格」或输入任意自定义属性名。
        </div>

        <div
            v-for="(attrGroup, gIdx) in attributes"
            :key="attrGroup.id"
            class="variant-dim-box"
            :style="gIdx > 0 ? 'margin-top: 12px;' : ''"
        >
            <div class="variant-dim-header">
                <span class="dim-badge" :class="{ spec: gIdx === 1, extra: gIdx > 1 }">
                    属性 {{ gIdx + 1 }}
                </span>
                <el-input
                    v-if="!disabled"
                    v-model.trim="attrGroup.name"
                    size="small"
                    placeholder="属性名称"
                    style="width: 155px; font-weight: 600;"
                    @change="handleRename(gIdx)"
                />
                <strong v-else>{{ attrGroup.name }}</strong>
                <span class="dim-count">共 {{ attrGroup.values.length }} 个属性值</span>
                <el-button
                    v-if="!disabled"
                    type="danger"
                    link
                    size="small"
                    icon="Delete"
                    @click="handleRemoveAttr(gIdx)"
                >
                    移除该属性
                </el-button>
            </div>

            <div class="variant-values-grid">
                <span v-if="attrGroup.values.length === 0" class="variant-values-empty">
                    暂未添加属性值，请在下方输入并回车添加
                </span>
                <div
                    v-for="optVal in attrGroup.values"
                    :key="optVal"
                    class="variant-opt-chip is-checked"
                >
                    <span
                        v-if="isColorAttrName(attrGroup.name) && getColorSwatch(optVal)"
                        class="color-dot"
                        :style="{ background: getColorSwatch(optVal) || undefined }"
                    ></span>
                    <span class="variant-opt-text">{{ optVal }}</span>
                    <span
                        v-if="!disabled"
                        class="opt-remove-btn"
                        title="移除该属性值"
                        @click.stop="handleRemoveValue(gIdx, optVal)"
                    >
                        ×
                    </span>
                </div>
            </div>

            <div v-if="!disabled" class="variant-add-bar">
                <el-autocomplete
                    v-model="draftInputs[attrGroup.id]"
                    :fetch-suggestions="(q: string, cb: (items: Array<{ value: string }>) => void) => querySuggestions(attrGroup.name, attrGroup.values, q, cb)"
                    :trigger-on-focus="hasSuggestions(attrGroup.name)"
                    :placeholder="`输入【${attrGroup.name || '属性'}】值，支持逗号批量添加（回车确认）`"
                    size="small"
                    clearable
                    style="width: 340px"
                    @select="(item: Record<string, any>) => handleSelectSuggestion(gIdx, attrGroup.id, item)"
                    @keyup.enter="handleAddValue(gIdx, attrGroup.id)"
                />
                <el-button
                    size="small"
                    type="primary"
                    plain
                    icon="Plus"
                    @click="handleAddValue(gIdx, attrGroup.id)"
                >
                    添加值
                </el-button>
            </div>
        </div>
    </div>
</template>

<script setup lang="ts">
    import { reactive, ref } from 'vue'
    import { ElMessage } from 'element-plus'
    import {
        COMMON_COLOR_SUGGESTIONS,
        COMMON_SPEC_SUGGESTIONS,
        getColorSwatch,
        isColorAttrName,
        isSpecsAttrName,
        type VariantAttrItem,
    } from './specHelper'

    const props = defineProps<{
        attributes: VariantAttrItem[]
        colorDict: string[]
        specsDict: string[]
        disabled?: boolean
    }>()

    const emits = defineEmits<{
        addAttr: [name: string]
        renameAttr: [index: number, oldName: string, newName: string]
        removeAttr: [index: number]
        addValues: [index: number, values: string[]]
        removeValue: [index: number, value: string]
    }>()

    // 所有输入草稿状态完全局部隔离在子组件内部，打字绝不触发父页和 SKU 表格重渲染
    const newAttrNameInput = ref('')
    const draftInputs = reactive<Record<number, string>>({})

    const hasAttr = (name: string): boolean => {
        const target = name.trim()
        return props.attributes.some(a => a.name.trim() === target)
    }

    const addAttribute = (rawName: string) => {
        const cleanName = rawName.trim()
        if (!cleanName) return
        if (hasAttr(cleanName)) {
            ElMessage.warning(`属性【${cleanName}】已存在`)
            return
        }
        emits('addAttr', cleanName)
        ElMessage.success(`已添加属性【${cleanName}】，请在下方输入属性值`)
    }

    const handleAddCustomAttribute = () => {
        const name = newAttrNameInput.value.trim() || `自定义属性${props.attributes.length + 1}`
        addAttribute(name)
        newAttrNameInput.value = ''
    }

    const handleRename = (gIdx: number) => {
        const group = props.attributes[gIdx]
        if (!group) return
        const nextName = (group.name || '').trim()
        if (!nextName) {
            group.name = group.prevName
            ElMessage.warning('属性名称不能为空')
            return
        }
        const duplicate = props.attributes.some((a, idx) => idx !== gIdx && a.name.trim() === nextName)
        if (duplicate) {
            group.name = group.prevName
            ElMessage.warning(`属性【${nextName}】已存在`)
            return
        }
        if (group.prevName !== nextName) {
            const oldName = group.prevName
            group.prevName = nextName
            emits('renameAttr', gIdx, oldName, nextName)
        }
    }

    const handleRemoveAttr = (gIdx: number) => {
        const target = props.attributes[gIdx]
        if (!target) return
        delete draftInputs[target.id]
        emits('removeAttr', gIdx)
    }

    const handleAddValue = (gIdx: number, attrId: number) => {
        const raw = draftInputs[attrId] || ''
        const parts = raw
            .split(/[,，;；\n]+/)
            .map(s => s.trim())
            .filter(Boolean)
        if (parts.length === 0) return
        draftInputs[attrId] = ''
        emits('addValues', gIdx, parts)
    }

    const handleSelectSuggestion = (gIdx: number, attrId: number, item: Record<string, any>) => {
        if (item && item.value) {
            draftInputs[attrId] = ''
            emits('addValues', gIdx, [String(item.value)])
        }
    }

    const handleRemoveValue = (gIdx: number, optVal: string) => {
        emits('removeValue', gIdx, optVal)
    }

    const getSuggestionsPool = (attrName: string): string[] => {
        if (isColorAttrName(attrName)) {
            return Array.from(new Set([...props.colorDict, ...COMMON_COLOR_SUGGESTIONS]))
        }
        if (isSpecsAttrName(attrName)) {
            return Array.from(new Set([...props.specsDict, ...COMMON_SPEC_SUGGESTIONS]))
        }
        return []
    }

    const hasSuggestions = (attrName: string): boolean => {
        return getSuggestionsPool(attrName).length > 0
    }

    const querySuggestions = (
        attrName: string,
        existingValues: string[],
        queryString: string,
        cb: (items: Array<{ value: string }>) => void
    ) => {
        const pool = getSuggestionsPool(attrName).filter(v => !existingValues.includes(v))
        const q = (queryString || '').trim().toLowerCase()
        const filtered = q ? pool.filter(v => v.toLowerCase().includes(q)) : pool
        cb(filtered.slice(0, 20).map(v => ({ value: v })))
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
        flex-wrap: wrap;
    }
    .empty-spec-tip {
        font-size: 12px;
        color: var(--el-text-color-secondary);
        padding: 12px;
        text-align: center;
    }
    .variant-dim-box {
        background: var(--el-fill-color-light);
        border: 1px solid var(--el-border-color-lighter);
        border-radius: 6px;
        padding: 10px 14px;
    }
    .variant-dim-header {
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 10px;
        font-size: 13px;
        flex-wrap: wrap;
    }
    .dim-badge {
        padding: 2px 7px;
        font-size: 11px;
        background: var(--el-color-primary);
        color: #fff;
        border-radius: 4px;

        &.spec {
            background: var(--el-color-success);
        }
        &.extra {
            background: var(--el-color-warning);
        }
    }
    .dim-count {
        margin-left: auto;
        font-size: 12px;
        color: var(--el-text-color-secondary);
    }
    .variant-values-grid {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px 10px;
        min-height: 28px;
    }
    .variant-values-empty {
        font-size: 12px;
        color: var(--el-text-color-placeholder);
    }
    .variant-opt-chip {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        padding: 4px 8px 4px 10px;
        border-radius: 5px;
        border: 1px solid var(--el-color-primary-light-5);
        background: var(--el-color-primary-light-9);
        font-size: 12px;
        color: var(--el-text-color-primary);
    }
    .variant-opt-text {
        line-height: 1.2;
    }
    .opt-remove-btn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 16px;
        height: 16px;
        border-radius: 50%;
        font-size: 12px;
        line-height: 1;
        color: var(--el-text-color-secondary);
        cursor: pointer;
        transition: background-color 0.15s, color 0.15s;

        &:hover {
            background: var(--el-color-danger);
            color: #fff;
        }
    }
    .color-dot {
        display: inline-block;
        width: 11px;
        height: 11px;
        border-radius: 50%;
        border: 1px solid rgba(0, 0, 0, 0.2);
        flex-shrink: 0;
    }
    .variant-add-bar {
        margin-top: 10px;
        display: flex;
        align-items: center;
        gap: 8px;
    }
</style>
