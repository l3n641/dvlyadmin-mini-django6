<template>
    <LyDialog
        v-model="visible"
        title="添加商品"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        :bodyPadding="18"
        width="760px"
        :showFullScreen="false"
        @closed="handleClosed"
        @onChangeFullScreen="(val) => (isFullScreen = val)"
    >
        <div class="goods-picker-body">
            <!-- 顶部搜索栏（复刻 UpSeller 添加商品弹窗样式） -->
            <div class="picker-search-bar">
                <div class="search-combo">
                    <el-select
                        v-model="searchField"
                        class="search-field-select"
                        @change="handleSearch"
                    >
                        <el-option label="SKU / SPU / 标题" value="all" />
                        <el-option label="SKU" value="sku" />
                        <el-option label="SPU" value="spu" />
                        <el-option label="商品标题" value="title" />
                    </el-select>
                    <el-input
                        v-model.trim="keyword"
                        :placeholder="searchPlaceholder"
                        clearable
                        class="search-keyword-input"
                        @keyup.enter="handleSearch"
                        @clear="handleSearch"
                    >
                        <template #suffix>
                            <el-icon class="search-trigger-icon" @click="handleSearch">
                                <Search />
                            </el-icon>
                        </template>
                    </el-input>
                </div>

                <el-tag
                    :type="isMultiple ? 'success' : 'primary'"
                    size="small"
                    effect="light"
                >
                    {{ isMultiple ? '组合装：可多选' : '物理单品：仅可选 1 个' }}
                </el-tag>
            </div>

            <!-- 紧凑分页信息条 -->
            <div class="picker-pager-bar">
                <span class="selected-hint">
                    已选 <strong>{{ selectedMap.size }}</strong> 个商品
                    <span v-if="!isMultiple" class="single-tip">（单品模式下切换选择将替换已选商品）</span>
                </span>
                <div class="pager-controls">
                    <span class="total-text">总计 {{ total }}</span>
                    <el-button
                        link
                        size="small"
                        :icon="ArrowLeft"
                        :disabled="page <= 1 || loading"
                        @click="goPage(page - 1)"
                    />
                    <span class="page-fraction">{{ page }}/{{ totalPages }}</span>
                    <el-button
                        link
                        size="small"
                        :icon="ArrowRight"
                        :disabled="page >= totalPages || loading"
                        @click="goPage(page + 1)"
                    />
                    <el-select
                        v-model="limit"
                        size="small"
                        style="width: 92px"
                        @change="handleLimitChange"
                    >
                        <el-option label="20条/页" :value="20" />
                        <el-option label="50条/页" :value="50" />
                        <el-option label="100条/页" :value="100" />
                    </el-select>
                </div>
            </div>

            <!-- 列表表头 -->
            <div class="picker-list-header">
                <div class="col-check">
                    <el-checkbox
                        v-if="isMultiple"
                        :model-value="isPageAllSelected"
                        :indeterminate="isPageIndeterminate"
                        :disabled="goodsList.length === 0"
                        @change="handleTogglePageAll"
                    />
                </div>
                <div class="col-sku">SKU / 商品标题</div>
                <div class="col-cost">采购成本</div>
                <div class="col-weight">克重(g)</div>
                <div class="col-stock">可售库存</div>
            </div>

            <!-- 商品列表主体 -->
            <div class="picker-list-scroll" v-loading="loading">
                <div
                    v-for="item in goodsList"
                    :key="item.goods_code"
                    class="picker-item-row"
                    :class="{ 'is-selected': isSelected(item.goods_code) }"
                    @click="toggleSelect(item)"
                >
                    <div class="col-check" @click.stop>
                        <el-checkbox
                            :model-value="isSelected(item.goods_code)"
                            @change="() => toggleSelect(item)"
                        />
                    </div>

                    <div class="col-sku">
                        <div class="item-thumb">
                            <img
                                v-if="item.goods_image"
                                :src="resolveMediaUrl(item.goods_image)"
                                alt="商品图"
                            />
                            <el-icon v-else :size="20" class="thumb-placeholder">
                                <Picture />
                            </el-icon>
                        </div>
                        <div class="item-meta">
                            <div class="item-code-line">
                                <span class="item-sku">{{ item.goods_code }}</span>
                                <el-tag v-if="item.spu" size="small" type="info" effect="plain">
                                    SPU: {{ item.spu }}
                                </el-tag>
                                <el-tag
                                    v-if="item.goods_images && item.goods_images.length > 0"
                                    size="small"
                                    type="primary"
                                    effect="plain"
                                >
                                    {{ item.goods_images.length }} 图
                                </el-tag>
                            </div>
                            <div class="item-title" :title="item.goods_desc">
                                {{ item.goods_desc || '暂无商品标题描述' }}
                            </div>
                        </div>
                    </div>

                    <div class="col-cost">{{ formatCost(item.goods_cost) }}</div>
                    <div class="col-weight">{{ item.goods_weight || 0 }}</div>
                    <div class="col-stock">
                        <el-tag
                            size="small"
                            :type="item.available_stock > 0 ? 'success' : 'info'"
                            effect="plain"
                        >
                            {{ item.available_stock }}
                        </el-tag>
                    </div>
                </div>

                <el-empty
                    v-if="!loading && goodsList.length === 0"
                    description="未在商品库 (goods) 中找到匹配商品"
                    :image-size="68"
                />
            </div>
        </div>

        <template #footer>
            <div class="picker-footer">
                <el-button @click="visible = false">取消</el-button>
                <el-button
                    type="primary"
                    class="btn-confirm"
                    :disabled="selectedMap.size === 0"
                    @click="handleConfirm"
                >
                    添加{{ selectedMap.size > 0 ? ` (${selectedMap.size})` : '' }}
                </el-button>
            </div>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { ArrowLeft, ArrowRight, Picture, Search } from '@element-plus/icons-vue'
import LyDialog from '@/components/dialog/dialog.vue'
import { useSiteThemeStore } from '@/store/siteTheme'
import { resolveMediaUrl } from '@/views/productCrawl/crawlProduct/components/specHelper'
import pimApi, { type GoodsSearchItem, type TargetType } from '../api'

const emit = defineEmits<{
    (e: 'confirm', items: GoodsSearchItem[]): void
    (e: 'closed'): void
}>()

const siteThemeStore = useSiteThemeStore()
const ismobile = computed(() => siteThemeStore.ismobile)

const visible = ref(false)
const isFullScreen = ref(false)
const loading = ref(false)
const targetType = ref<TargetType>('SINGLE')

const searchField = ref<'all' | 'sku' | 'spu' | 'title'>('all')
const keyword = ref('')
const page = ref(1)
const limit = ref(20)
const total = ref(0)
const goodsList = ref<GoodsSearchItem[]>([])
const selectedMap = ref<Map<string, GoodsSearchItem>>(new Map())

const isMultiple = computed(() => targetType.value === 'BUNDLE')

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / limit.value)))

const searchPlaceholder = computed(() => {
    if (searchField.value === 'sku') return '请输入商品 SKU 或条形码搜索'
    if (searchField.value === 'spu') return '请输入商品 SPU 搜索'
    if (searchField.value === 'title') return '请输入商品标题/描述关键字搜索'
    return '输入 SKU / SPU / 商品标题搜索商品库'
})

const isSelected = (code: string) => selectedMap.value.has(code)

const isPageAllSelected = computed(() => {
    if (goodsList.value.length === 0) return false
    return goodsList.value.every((item) => selectedMap.value.has(item.goods_code))
})

const isPageIndeterminate = computed(() => {
    const count = goodsList.value.filter((item) => selectedMap.value.has(item.goods_code)).length
    return count > 0 && count < goodsList.value.length
})

const formatCost = (val?: number) => {
    const num = Number(val || 0)
    return Number.isFinite(num) ? num.toFixed(2) : '0.00'
}

const loadGoods = async () => {
    loading.value = true
    try {
        const res = await pimApi.searchGoodsForProfile({
            search_field: searchField.value,
            keyword: keyword.value,
            page: page.value,
            limit: limit.value,
        })
        if (res.code === 2000 && res.data) {
            goodsList.value = res.data.data || []
            total.value = res.data.total || 0
            page.value = res.data.page || 1
        }
    } finally {
        loading.value = false
    }
}

const handleSearch = () => {
    page.value = 1
    loadGoods()
}

const handleLimitChange = () => {
    page.value = 1
    loadGoods()
}

const goPage = (nextPage: number) => {
    if (nextPage < 1 || nextPage > totalPages.value) return
    page.value = nextPage
    loadGoods()
}

const toggleSelect = (item: GoodsSearchItem) => {
    const next = new Map(selectedMap.value)
    if (next.has(item.goods_code)) {
        next.delete(item.goods_code)
    } else {
        if (!isMultiple.value) {
            // 物理单品严格只允许选 1 个
            next.clear()
        }
        next.set(item.goods_code, item)
    }
    selectedMap.value = next
}

const handleTogglePageAll = (checked: string | number | boolean) => {
    if (!isMultiple.value) return
    const next = new Map(selectedMap.value)
    if (checked) {
        for (const item of goodsList.value) {
            next.set(item.goods_code, item)
        }
    } else {
        for (const item of goodsList.value) {
            next.delete(item.goods_code)
        }
    }
    selectedMap.value = next
}

const open = async (modeType: TargetType = 'SINGLE', existingCodes: string[] = []) => {
    targetType.value = modeType
    searchField.value = 'all'
    keyword.value = ''
    page.value = 1
    selectedMap.value = new Map()
    visible.value = true
    await loadGoods()

    // 若当前页命中已有商品，预回显勾选（单品模式最多回显 1 个）
    if (existingCodes.length > 0) {
        const next = new Map<string, GoodsSearchItem>()
        for (const item of goodsList.value) {
            if (existingCodes.includes(item.goods_code)) {
                next.set(item.goods_code, item)
                if (modeType === 'SINGLE') break
            }
        }
        selectedMap.value = next
    }
}

const handleConfirm = () => {
    const list = Array.from(selectedMap.value.values())
    if (list.length === 0) return
    const finalList = isMultiple.value ? list : list.slice(0, 1)
    visible.value = false
    emit('confirm', finalList)
}

const handleClosed = () => {
    emit('closed')
}

defineExpose({ open })
</script>

<style lang="scss" scoped>
.goods-picker-body {
    display: flex;
    flex-direction: column;
    gap: 12px;
}

.picker-search-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
}

.search-combo {
    display: flex;
    align-items: center;
    flex: 1;
    min-width: 300px;

    .search-field-select {
        width: 155px;

        :deep(.el-select__wrapper) {
            border-top-right-radius: 0;
            border-bottom-right-radius: 0;
        }
    }

    .search-keyword-input {
        flex: 1;

        :deep(.el-input__wrapper) {
            border-top-left-radius: 0;
            border-bottom-left-radius: 0;
            margin-left: -1px;
        }
    }

    .search-trigger-icon {
        cursor: pointer;
        color: #6b7280;

        &:hover {
            color: #1677ff;
        }
    }
}

.picker-pager-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
    font-size: 13px;
    color: #6b7280;

    .selected-hint {
        strong {
            color: #1677ff;
        }

        .single-tip {
            font-size: 12px;
            color: #9ca3af;
            margin-left: 4px;
        }
    }

    .pager-controls {
        display: flex;
        align-items: center;
        gap: 6px;
    }

    .page-fraction {
        min-width: 32px;
        text-align: center;
        color: #374151;
    }
}

.picker-list-header {
    display: grid;
    grid-template-columns: 38px 1fr 90px 80px 86px;
    align-items: center;
    gap: 10px;
    padding: 9px 12px;
    background: #f8fafc;
    border: 1px solid #ebeef5;
    border-radius: 6px 6px 0 0;
    font-size: 13px;
    font-weight: 600;
    color: #4b5563;
}

.picker-list-scroll {
    max-height: 360px;
    min-height: 180px;
    overflow-y: auto;
    border: 1px solid #ebeef5;
    border-top: none;
    border-radius: 0 0 6px 6px;
}

.picker-item-row {
    display: grid;
    grid-template-columns: 38px 1fr 90px 80px 86px;
    align-items: center;
    gap: 10px;
    padding: 10px 12px;
    border-bottom: 1px solid #f1f5f9;
    cursor: pointer;
    transition: background-color 0.15s ease;

    &:last-child {
        border-bottom: none;
    }

    &:hover {
        background: #f8fbff;
    }

    &.is-selected {
        background: #eef6ff;
    }
}

.col-check {
    display: flex;
    justify-content: center;
}

.col-sku {
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
}

.col-cost,
.col-weight,
.col-stock {
    text-align: right;
    font-size: 13px;
    color: #374151;
}

.item-thumb {
    width: 46px;
    height: 46px;
    border-radius: 6px;
    border: 1px solid #e5e7eb;
    background: #f9fafb;
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;

    img {
        width: 100%;
        height: 100%;
        object-fit: cover;
    }

    .thumb-placeholder {
        color: #cbd5e1;
    }
}

.item-meta {
    min-width: 0;
    flex: 1;
}

.item-code-line {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 3px;

    .item-sku {
        font-weight: 600;
        color: #111827;
        font-size: 13.5px;
    }
}

.item-title {
    font-size: 12.5px;
    color: #6b7280;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

.picker-footer {
    display: flex;
    justify-content: flex-end;
    gap: 10px;

    .btn-confirm {
        min-width: 82px;
        background-color: #0052d9;
        border-color: #0052d9;

        &:hover,
        &:focus {
            background-color: #1677ff;
            border-color: #1677ff;
        }
    }
}
</style>
