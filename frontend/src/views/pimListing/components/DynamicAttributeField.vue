<template>
    <el-form-item
        class="dynamic-attr-item"
        :required="effectiveRequired"
    >
        <template #label>
            <span class="attr-label-wrap">
                <span class="attr-label-name">{{ field.name }}</span>
                <span class="attr-label-id">{{ field.id }}</span>
            </span>
        </template>

        <div class="attr-control-row">
            <!-- 1. 文本输入框 (text) -->
            <template v-if="field.type === 'text'">
                <el-input
                    :model-value="stringValue"
                    :disabled="disabled || (isMeliGtin && gtinExempt)"
                    :placeholder="
                        isMeliGtin && gtinExempt
                            ? '已启用无原厂条码豁免（EMPTY_GTIN_REASON = 17055160）'
                            : `请输入 ${field.name}`
                    "
                    clearable
                    class="attr-main-control"
                    @update:model-value="emitValue"
                />
            </template>

            <!-- 2. 带搜索下拉框 (select) -->
            <template v-else-if="field.type === 'select'">
                <el-select
                    :model-value="stringValue"
                    :disabled="disabled"
                    :placeholder="`搜索或选择 ${field.name}`"
                    filterable
                    clearable
                    allow-create
                    default-first-option
                    class="attr-main-control"
                    @update:model-value="emitValue"
                >
                    <el-option
                        v-for="opt in field.options"
                        :key="opt.id"
                        :label="opt.name"
                        :value="opt.id"
                    >
                        <span class="opt-name">{{ opt.name }}</span>
                        <span v-if="opt.id && opt.id !== opt.name" class="opt-id">{{ opt.id }}</span>
                    </el-option>
                </el-select>
            </template>

            <!-- 3. 带搜索多选下拉框 (multi_select) -->
            <template v-else-if="field.type === 'multi_select'">
                <el-select
                    :model-value="arrayValue"
                    :disabled="disabled"
                    :placeholder="`选择一项或多项 ${field.name}`"
                    multiple
                    filterable
                    clearable
                    allow-create
                    default-first-option
                    collapse-tags
                    collapse-tags-tooltip
                    class="attr-main-control"
                    @update:model-value="emitValue"
                >
                    <el-option
                        v-for="opt in field.options"
                        :key="opt.id"
                        :label="opt.name"
                        :value="opt.id"
                    />
                </el-select>
            </template>

            <!-- 4. 数字 + 单位组合框 (number_unit) -->
            <template v-else-if="field.type === 'number_unit'">
                <div class="number-unit-group attr-main-control">
                    <el-input-number
                        :model-value="numberUnitValue.number"
                        :disabled="disabled"
                        :controls="false"
                        placeholder="数值"
                        class="num-part"
                        @update:model-value="handleNumberChange"
                    />
                    <el-select
                        :model-value="numberUnitValue.unit"
                        :disabled="disabled"
                        placeholder="单位"
                        filterable
                        allow-create
                        default-first-option
                        class="unit-part"
                        @update:model-value="handleUnitChange"
                    >
                        <el-option
                            v-for="u in field.units"
                            :key="u.id"
                            :label="u.name"
                            :value="u.id"
                        />
                    </el-select>
                </div>
            </template>

            <!-- 5. 开关 (boolean) -->
            <template v-else-if="field.type === 'boolean'">
                <el-switch
                    :model-value="booleanValue"
                    :disabled="disabled"
                    inline-prompt
                    active-text="是"
                    inactive-text="否"
                    @update:model-value="emitValue"
                />
            </template>

            <!-- 巴西站 MeLi GTIN 豁免防呆勾选框 -->
            <div v-if="isMeliGtin" class="gtin-exempt-box">
                <el-checkbox
                    :model-value="gtinExempt"
                    :disabled="disabled"
                    @update:model-value="handleGtinExemptChange"
                >
                    无原厂条码
                </el-checkbox>
                <el-tag
                    v-if="gtinExempt"
                    size="small"
                    type="warning"
                    effect="plain"
                >
                    EMPTY_GTIN_REASON: 17055160
                </el-tag>
            </div>
        </div>
    </el-form-item>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { NormalizedField, PlatformType } from '../api'

export interface NumberUnitValue {
    number: number | undefined
    unit: string
}

const props = withDefaults(
    defineProps<{
        field: NormalizedField
        modelValue: unknown
        platform: PlatformType
        gtinExempt?: boolean
        disabled?: boolean
    }>(),
    {
        gtinExempt: false,
        disabled: false,
    },
)

const emit = defineEmits<{
    (e: 'update:modelValue', value: unknown): void
    (e: 'update:gtinExempt', value: boolean): void
}>()

const isMeliGtin = computed(
    () => props.platform === 'MERCADO' && props.field.id.trim().toUpperCase() === 'GTIN',
)

const effectiveRequired = computed(
    () => props.field.is_required && !(isMeliGtin.value && props.gtinExempt),
)

const stringValue = computed<string>(() => {
    if (props.modelValue === null || props.modelValue === undefined) return ''
    if (typeof props.modelValue === 'object') {
        const obj = props.modelValue as Record<string, unknown>
        return String(obj.value_id ?? obj.value_name ?? '')
    }
    return String(props.modelValue)
})

const arrayValue = computed<string[]>(() => {
    if (Array.isArray(props.modelValue)) {
        return props.modelValue.map((v) => String(v))
    }
    if (props.modelValue !== null && props.modelValue !== undefined && props.modelValue !== '') {
        return [String(props.modelValue)]
    }
    return []
})

const booleanValue = computed<boolean>(() => {
    if (typeof props.modelValue === 'boolean') return props.modelValue
    if (typeof props.modelValue === 'string') {
        return ['true', '1', 'yes', 'sim'].includes(props.modelValue.trim().toLowerCase())
    }
    return Boolean(props.modelValue)
})

const numberUnitValue = computed<NumberUnitValue>(() => {
    const defaultUnit = props.field.units[0]?.id || ''
    if (props.modelValue && typeof props.modelValue === 'object' && !Array.isArray(props.modelValue)) {
        const obj = props.modelValue as Record<string, unknown>
        const rawNum = obj.number
        const parsedNum = rawNum === '' || rawNum === null || rawNum === undefined ? undefined : Number(rawNum)
        return {
            number: Number.isNaN(parsedNum as number) ? undefined : parsedNum,
            unit: String(obj.unit ?? defaultUnit),
        }
    }
    if (typeof props.modelValue === 'number') {
        return { number: props.modelValue, unit: defaultUnit }
    }
    if (typeof props.modelValue === 'string' && props.modelValue.trim()) {
        const match = props.modelValue.trim().match(/^(-?\d+(?:\.\d+)?)\s*(.*)$/)
        if (match) {
            return {
                number: Number(match[1]),
                unit: match[2].trim() || defaultUnit,
            }
        }
    }
    return { number: undefined, unit: defaultUnit }
})

const emitValue = (val: unknown) => {
    emit('update:modelValue', val)
}

const handleNumberChange = (num: number | undefined) => {
    const unit = numberUnitValue.value.unit || props.field.units[0]?.id || ''
    emit('update:modelValue', { number: num, unit })
}

const handleUnitChange = (unit: string) => {
    emit('update:modelValue', { number: numberUnitValue.value.number, unit })
}

const handleGtinExemptChange = (checked: unknown) => {
    const isChecked = Boolean(checked)
    emit('update:gtinExempt', isChecked)
    if (isChecked) {
        emit('update:modelValue', '')
    }
}
</script>

<style lang="scss" scoped>
.dynamic-attr-item {
    margin-bottom: 14px;
}

.attr-label-wrap {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    line-height: 1.3;
}

.attr-label-name {
    font-weight: 500;
    color: var(--el-text-color-primary);
}

.attr-label-id {
    font-size: 11px;
    color: var(--el-text-color-secondary);
    font-family: monospace;
}

.attr-control-row {
    display: flex;
    align-items: center;
    gap: 10px;
    width: 100%;
    flex-wrap: wrap;
}

.attr-main-control {
    flex: 1;
    min-width: 180px;
}

.number-unit-group {
    display: flex;
    align-items: center;
    gap: 8px;

    .num-part {
        flex: 1;
    }

    .unit-part {
        width: 120px;
        flex-shrink: 0;
    }
}

.gtin-exempt-box {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
}

.opt-name {
    float: left;
}

.opt-id {
    float: right;
    font-size: 12px;
    color: var(--el-text-color-secondary);
}
</style>
