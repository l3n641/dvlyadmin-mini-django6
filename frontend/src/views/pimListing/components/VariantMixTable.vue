<template>
    <div class="variant-mix-table">
        <!-- 顶部工具条 -->
        <div class="variant-toolbar">
            <div class="toolbar-left">
                <el-button
                    type="primary"
                    size="small"
                    plain
                    :icon="Plus"
                    @click="addVariantRow('SINGLE')"
                >
                    添加物理单品 (SINGLE)
                </el-button>
                <el-button
                    type="success"
                    size="small"
                    plain
                    :icon="Plus"
                    @click="addVariantRow('BUNDLE')"
                >
                    添加组合装 (BUNDLE)
                </el-button>
                <el-tag size="small" type="info" effect="plain">
                    共 {{ rows.length }} 条变体（单品 {{ singleCount }} / 组合装 {{ bundleCount }}）
                </el-tag>
            </div>
            <div class="toolbar-right">
                <el-button
                    v-if="hasMeliPriceConflict"
                    size="small"
                    type="warning"
                    plain
                    @click="unifyAllPrices"
                >
                    一键统一为首行售价
                </el-button>
            </div>
        </div>

        <!-- 美客多不同价变体实时风险提示 -->
        <el-alert
            v-if="hasMeliPriceConflict"
            type="warning"
            show-icon
            :closable="false"
            class="price-conflict-alert"
            title="检测到美客多（Mercado Libre）多变体存在不同售价"
            description="美客多传统变体不支持不同价格。您可以点击右侧「一键统一为首行售价」，或在保存后点击「一键拆分为独立草稿」将每个变体裂变为独立单品/组合装链接。"
        />

        <!-- 变体混编表格 -->
        <el-table
            :data="rows"
            border
            size="small"
            class="mix-el-table"
            empty-text="请点击上方按钮添加至少 1 条单品或组合装变体"
        >
            <el-table-column type="index" label="#" width="44" align="center" />

            <!-- 类型：SINGLE / BUNDLE -->
            <el-table-column label="绑定类型" width="128">
                <template #default="{ row }">
                    <el-select
                        v-model="row.target_type"
                        size="small"
                        style="width: 100%"
                        @change="handleTargetTypeChange(row)"
                    >
                        <el-option label="物理单品" value="SINGLE" />
                        <el-option label="组合装 BOM" value="BUNDLE" />
                    </el-select>
                </template>
            </el-table-column>

            <!-- 绑定母档案 / 仓库 SKU -->
            <el-table-column label="绑定母档案 / 目标 SKU" min-width="220">
                <template #default="{ row }">
                    <el-select
                        v-model="row.target_sku"
                        size="small"
                        filterable
                        allow-create
                        default-first-option
                        placeholder="选择或输入单品/组合装 SKU"
                        style="width: 100%"
                        @change="handleProfileOrSkuSelect(row, $event)"
                    >
                        <el-option
                            v-for="p in getProfilesByType(row.target_type)"
                            :key="p.id"
                            :label="`${p.target_sku} - ${p.standard_title}`"
                            :value="p.target_sku"
                        >
                            <div class="profile-option-line">
                                <span class="sku-code">{{ p.target_sku }}</span>
                                <span class="stock-hint">可售: {{ p.max_sellable_qty ?? 0 }}</span>
                            </div>
                        </el-option>
                    </el-select>
                    <div class="sub-sku-row">
                        <span class="sub-label">Seller SKU:</span>
                        <el-input
                            v-model.trim="row.seller_sku"
                            size="small"
                            placeholder="默认等于目标SKU"
                            class="seller-sku-input"
                        />
                    </div>
                </template>
            </el-table-column>

            <!-- 变体规格属性（仅多变体模式展示） -->
            <el-table-column v-if="hasVariations" label="变体规格名 / 规格值" min-width="220">
                <template #default="{ row }">
                    <div class="variation-attr-inputs">
                        <el-select
                            v-model="row.variation_attr_name"
                            size="small"
                            filterable
                            allow-create
                            default-first-option
                            placeholder="规格维度（如 Opção）"
                            class="var-name-select"
                        >
                            <el-option
                                v-for="vf in variationAxisOptions"
                                :key="vf.id"
                                :label="vf.name"
                                :value="vf.id"
                            />
                        </el-select>
                        <el-input
                            v-model.trim="row.variation_attr_value"
                            size="small"
                            placeholder="规格值，如 1x Secador + Escova"
                            class="var-val-input"
                        />
                    </div>
                </template>
            </el-table-column>

            <!-- 独立售价 (BRL) -->
            <el-table-column label="独立售价 (BRL)" width="136">
                <template #default="{ row }">
                    <el-input-number
                        v-model="row.price"
                        size="small"
                        :min="0.01"
                        :precision="2"
                        :step="1"
                        :controls="false"
                        placeholder="R$"
                        style="width: 100%"
                    />
                </template>
            </el-table-column>

            <!-- 参考库存与刊登可售库存 -->
            <el-table-column label="可售库存 / 参考库存" width="165">
                <template #default="{ row }">
                    <el-input-number
                        v-model="row.available_quantity"
                        size="small"
                        :min="0"
                        :step="1"
                        :controls="false"
                        style="width: 100%"
                    />
                    <div class="ref-stock-line">
                        <span>
                            {{ row.target_type === 'BUNDLE' ? 'BOM套数' : '仓库库存' }}:
                            <b>{{ row.reference_stock ?? 0 }}</b>
                        </span>
                        <el-link
                            type="primary"
                            :underline="false"
                            class="sync-stock-link"
                            @click="row.available_quantity = row.reference_stock ?? 0"
                        >
                            套用
                        </el-link>
                    </div>
                </template>
            </el-table-column>

            <!-- 变体专属图 -->
            <el-table-column label="变体专属图 URL" min-width="210">
                <template #default="{ $index }">
                    <div v-if="rows[$index]" class="variant-pic-cell">
                        <el-image
                            v-if="rows[$index].picture_url"
                            :src="rows[$index].picture_url"
                            :preview-src-list="[rows[$index].picture_url]"
                            preview-teleported
                            fit="cover"
                            class="var-thumb"
                        />
                        <div v-else class="var-thumb-placeholder">无图</div>
                        <el-input
                            v-model.trim="rows[$index].picture_url"
                            size="small"
                            clearable
                            placeholder="https://..."
                        />
                    </div>
                </template>
            </el-table-column>

            <!-- 操作 -->
            <el-table-column label="操作" width="68" align="center" fixed="right">
                <template #default="{ $index }">
                    <el-button
                        type="danger"
                        link
                        size="small"
                        :icon="Delete"
                        :disabled="rows.length <= 1"
                        @click="removeVariantRow($index)"
                    >
                        删
                    </el-button>
                </template>
            </el-table-column>
        </el-table>
    </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Delete, Plus } from '@element-plus/icons-vue'
import type {
    MasterProductProfile,
    NormalizedField,
    PlatformType,
    TargetType,
} from '../api'

export interface VariantTableRow {
    id?: string
    master_profile?: string | null
    target_type: TargetType
    target_sku: string
    seller_sku: string
    variation_attr_name: string
    variation_attr_value: string
    price: number
    available_quantity: number
    reference_stock: number
    picture_url: string
    platform_variation_id?: string
}

const props = withDefaults(
    defineProps<{
        modelValue: VariantTableRow[]
        profiles: MasterProductProfile[]
        platform: PlatformType
        hasVariations: boolean
        variationFields?: NormalizedField[]
    }>(),
    {
        variationFields: () => [],
    },
)

const emit = defineEmits<{
    (e: 'update:modelValue', value: VariantTableRow[]): void
}>()

const rows = computed({
    get: () => props.modelValue,
    set: (val) => emit('update:modelValue', val),
})

const singleCount = computed(() => rows.value.filter((r) => r.target_type === 'SINGLE').length)
const bundleCount = computed(() => rows.value.filter((r) => r.target_type === 'BUNDLE').length)

const variationAxisOptions = computed(() => {
    const base = (props.variationFields || []).map((f) => ({
        id: f.id,
        name: `${f.name} (${f.id})`,
    }))
    if (!base.some((b) => b.id === 'Opção')) {
        base.push({ id: 'Opção', name: 'Opção (自定义组合选项)' })
    }
    return base
})

const hasMeliPriceConflict = computed(() => {
    if (props.platform !== 'MERCADO' || !props.hasVariations || rows.value.length < 2) {
        return false
    }
    const priceSet = new Set(
        rows.value
            .filter((r) => Number(r.price) > 0)
            .map((r) => Number(r.price).toFixed(2)),
    )
    return priceSet.size > 1
})

const getProfilesByType = (type: TargetType): MasterProductProfile[] => {
    return props.profiles.filter((p) => p.target_type === type)
}

const addVariantRow = (targetType: TargetType) => {
    const defaultAxis = props.variationFields?.[0]?.id || 'Opção'
    const firstPrice = rows.value[0]?.price || 99.9
    const nextRows: VariantTableRow[] = [
        ...rows.value,
        {
            master_profile: null,
            target_type: targetType,
            target_sku: '',
            seller_sku: '',
            variation_attr_name: defaultAxis,
            variation_attr_value: '',
            price: Number(firstPrice) || 99.9,
            available_quantity: 0,
            reference_stock: 0,
            picture_url: '',
        },
    ]
    emit('update:modelValue', nextRows)
}

const removeVariantRow = (index: number) => {
    if (rows.value.length <= 1) return
    const nextRows = rows.value.filter((_, idx) => idx !== index)
    emit('update:modelValue', nextRows)
}

const handleTargetTypeChange = (row: VariantTableRow) => {
    row.master_profile = null
    row.target_sku = ''
    row.seller_sku = ''
    row.reference_stock = 0
}

const handleProfileOrSkuSelect = (row: VariantTableRow, skuValue: string) => {
    const matched = props.profiles.find(
        (p) => p.target_sku === skuValue && p.target_type === row.target_type,
    ) || props.profiles.find((p) => p.target_sku === skuValue)

    if (matched) {
        row.master_profile = String(matched.id)
        row.target_type = matched.target_type
        row.target_sku = matched.target_sku
        if (!row.seller_sku) {
            row.seller_sku = matched.target_sku
        }
        const refStock = Number(matched.max_sellable_qty ?? 0)
        row.reference_stock = refStock
        row.available_quantity = refStock
        if (!row.picture_url && Array.isArray(matched.images) && matched.images.length > 0) {
            row.picture_url = matched.images[0]
        }
    } else {
        row.master_profile = null
        if (!row.seller_sku && skuValue) {
            row.seller_sku = skuValue
        }
    }
}

const unifyAllPrices = () => {
    if (!rows.value.length) return
    const targetPrice = Number(rows.value[0].price) || 99.9
    rows.value.forEach((row) => {
        row.price = targetPrice
    })
}
</script>

<style lang="scss" scoped>
.variant-mix-table {
    width: 100%;
}

.variant-toolbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 10px;
    flex-wrap: wrap;
    gap: 8px;
}

.toolbar-left,
.toolbar-right {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}

.price-conflict-alert {
    margin-bottom: 12px;
}

.profile-option-line {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;

    .sku-code {
        font-weight: 500;
    }

    .stock-hint {
        font-size: 12px;
        color: var(--el-color-success);
    }
}

.sub-sku-row {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-top: 6px;

    .sub-label {
        font-size: 11px;
        color: var(--el-text-color-secondary);
        white-space: nowrap;
    }

    .seller-sku-input {
        flex: 1;
    }
}

.variation-attr-inputs {
    display: flex;
    flex-direction: column;
    gap: 6px;
}

.ref-stock-line {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 4px;
    font-size: 11px;
    color: var(--el-text-color-secondary);

    b {
        color: var(--el-color-primary);
    }

    .sync-stock-link {
        font-size: 11px;
    }
}

.variant-pic-cell {
    display: flex;
    align-items: center;
    gap: 8px;
}

.var-thumb,
.var-thumb-placeholder {
    width: 36px;
    height: 36px;
    border-radius: 4px;
    flex-shrink: 0;
    border: 1px solid var(--el-border-color-lighter);
}

.var-thumb-placeholder {
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 11px;
    color: var(--el-text-color-placeholder);
    background: var(--el-fill-color-light);
}
</style>
