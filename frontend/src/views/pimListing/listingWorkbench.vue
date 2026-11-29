<template>
    <div class="pim-workbench-page" v-loading="loadingPage">
        <!-- 顶部吸顶操作栏 -->
        <div class="workbench-topbar">
            <div class="topbar-left">
                <span class="topbar-title">多平台 PIM 一键刊登工作台</span>
                <el-tag size="small" :type="platformTagType" effect="dark">
                    {{ formData.platform }}
                </el-tag>
                <el-tag size="small" :type="statusTagType" effect="plain">
                    {{ statusLabel }}
                </el-tag>
                <el-tag
                    v-if="formData.platform_item_id"
                    size="small"
                    type="success"
                    effect="light"
                >
                    线上ID: {{ formData.platform_item_id }}
                </el-tag>
            </div>
            <div class="topbar-right">
                <el-button :icon="FolderOpened" @click="openDraftDrawer">
                    草稿箱
                </el-button>
                <el-button :icon="Refresh" @click="resetForm">
                    新建草稿
                </el-button>
                <el-button
                    v-if="canSplitToSingles"
                    type="warning"
                    plain
                    :icon="CopyDocument"
                    :loading="splitting"
                    @click="handleSplitToSingles()"
                >
                    一键拆分为独立草稿
                </el-button>
                <el-button
                    type="primary"
                    plain
                    :icon="Document"
                    :loading="saving"
                    @click="handleSaveDraft()"
                >
                    保存草稿
                </el-button>
                <el-button
                    type="success"
                    :icon="Upload"
                    :loading="publishing"
                    @click="handlePublish"
                >
                    一键刊登发布
                </el-button>
            </div>
        </div>

        <!-- 发布报错 / 美客多一键拆分引导横幅 -->
        <el-alert
            v-if="lastPublishError"
            type="error"
            show-icon
            closable
            class="workbench-error-banner"
            :title="showMeliSplitPrompt ? '美客多发布拦截：传统多变体不支持不同价格' : '刊登发布失败'"
            @close="lastPublishError = ''"
        >
            <template #default>
                <div class="error-banner-body">
                    <span>{{ lastPublishError }}</span>
                    <el-button
                        v-if="showMeliSplitPrompt && canSplitToSingles"
                        type="warning"
                        size="small"
                        :loading="splitting"
                        @click="handleSplitToSingles()"
                    >
                        立即一键拆分为 {{ variantRows.length }} 条独立草稿
                    </el-button>
                </div>
            </template>
        </el-alert>

        <!-- 主体内容区 -->
        <div class="workbench-body">
            <!-- 1. 平台店铺、母档案与类目预测区 -->
            <div class="section-card">
                <div class="section-header">
                    <span class="section-title">1. 目标平台、产品母档案与类目选择</span>
                    <el-tag v-if="prefilledCount > 0" size="small" type="success" effect="plain">
                        已按母档案自动预填 {{ prefilledCount }} 项平台属性
                    </el-tag>
                </div>

                <el-form label-width="110px" size="default">
                    <el-row :gutter="16">
                        <el-col :xs="24" :sm="8">
                            <el-form-item label="目标平台" required>
                                <el-select
                                    v-model="formData.platform"
                                    style="width: 100%"
                                    @change="handlePlatformChange"
                                >
                                    <el-option
                                        v-for="opt in PLATFORM_OPTIONS"
                                        :key="opt.value"
                                        :label="opt.label"
                                        :value="opt.value"
                                    />
                                </el-select>
                            </el-form-item>
                        </el-col>

                        <el-col :xs="24" :sm="8">
                            <el-form-item label="授权店铺" required>
                                <el-select
                                    v-model="formData.shop"
                                    placeholder="请选择该平台已授权店铺"
                                    filterable
                                    style="width: 100%"
                                >
                                    <el-option
                                        v-for="shop in filteredShops"
                                        :key="shop.id"
                                        :label="`${shop.shop_name} (${shop.shop_id})`"
                                        :value="shop.id"
                                    />
                                </el-select>
                            </el-form-item>
                        </el-col>

                        <el-col :xs="24" :sm="8">
                            <el-form-item label="关联母档案">
                                <el-select
                                    v-model="selectedProfileId"
                                    placeholder="选择母档案自动带出资料并预填属性"
                                    filterable
                                    clearable
                                    style="width: 100%"
                                    @change="handleSelectMasterProfile"
                                >
                                    <el-option
                                        v-for="p in profiles"
                                        :key="p.id"
                                        :label="`[${p.target_type === 'BUNDLE' ? '组合装' : '单品'}] ${p.target_sku} - ${p.standard_title}`"
                                        :value="p.id"
                                    />
                                </el-select>
                            </el-form-item>
                        </el-col>

                        <el-col :xs="24" :sm="16">
                            <el-form-item label="刊登标题" required>
                                <el-input
                                    v-model="formData.title"
                                    :maxlength="currentTitleLimit"
                                    show-word-limit
                                    placeholder="输入葡语标题（MeLi 限 60 字，Shopee 限 120 字）"
                                    clearable
                                >
                                    <template #append>
                                        <el-button
                                            :icon="Search"
                                            :loading="predictingCategory"
                                            @click="handlePredictCategory"
                                        >
                                            智能预测类目
                                        </el-button>
                                    </template>
                                </el-input>
                            </el-form-item>
                        </el-col>

                        <el-col :xs="24" :sm="8">
                            <el-form-item label="平台类目 ID" required>
                                <el-input
                                    v-model.trim="formData.category_id"
                                    placeholder="如 MLB1055 / 100630"
                                    clearable
                                >
                                    <template #append>
                                        <el-button
                                            :loading="loadingSchema"
                                            @click="loadCategorySchema(false)"
                                        >
                                            加载属性
                                        </el-button>
                                    </template>
                                </el-input>
                            </el-form-item>
                        </el-col>
                    </el-row>

                    <!-- 类目预测候选结果 -->
                    <div v-if="predictedCategories.length > 0" class="predict-result-bar">
                        <span class="predict-label">推荐类目（点击选中并拉取动态属性）：</span>
                        <el-tag
                            v-for="cat in predictedCategories"
                            :key="cat.category_id"
                            :type="formData.category_id === cat.category_id ? 'primary' : 'info'"
                            :effect="formData.category_id === cat.category_id ? 'dark' : 'plain'"
                            class="predict-tag"
                            @click="selectPredictedCategory(cat)"
                        >
                            {{ cat.category_name || cat.category_id }} ({{ cat.category_id }})
                        </el-tag>
                    </div>
                </el-form>
            </div>

            <!-- 2. 平台动态类目属性表单区（必填置顶标红星 + 选填折叠面板） -->
            <div class="section-card" v-loading="loadingSchema">
                <div class="section-header">
                    <div class="header-title-group">
                        <span class="section-title">2. 平台类目动态属性（统一表单协议）</span>
                        <el-tag v-if="schemaCacheMeta.loaded" size="small" :type="schemaCacheMeta.fromCache ? 'info' : 'success'" effect="plain">
                            {{ schemaCacheMeta.fromCache ? '命中 7 天缓存' : '已实时拉取' }}
                            <template v-if="schemaCacheMeta.syncedAt"> · {{ schemaCacheMeta.syncedAt }}</template>
                        </el-tag>
                    </div>
                    <div class="header-actions">
                        <el-button
                            v-if="formData.category_id"
                            size="small"
                            link
                            type="primary"
                            :icon="Refresh"
                            :loading="loadingSchema"
                            @click="loadCategorySchema(true)"
                        >
                            强制刷新类目缓存
                        </el-button>
                    </div>
                </div>

                <el-empty
                    v-if="!hasLoadedFields"
                    :image-size="56"
                    description="请先输入或预测平台类目 ID 并点击「加载属性」，系统将自动渲染动态属性表单"
                />

                <el-form v-else label-width="180px" size="default" class="dynamic-schema-form">
                    <!-- 必填属性置顶标红星 -->
                    <div v-if="normalizedSchema.required_fields.length > 0" class="attr-group-block">
                        <div class="attr-group-title required-title">
                            <span>必填属性</span>
                            <el-tag size="small" type="danger" effect="plain">
                                {{ normalizedSchema.required_fields.length }} 项
                            </el-tag>
                        </div>
                        <el-row :gutter="20">
                            <el-col
                                v-for="field in normalizedSchema.required_fields"
                                :key="field.id"
                                :xs="24"
                                :md="12"
                            >
                                <DynamicAttributeField
                                    :field="field"
                                    :platform="formData.platform"
                                    v-model="attributeValues[field.id]"
                                    v-model:gtin-exempt="meliGtinExempt"
                                />
                            </el-col>
                        </el-row>
                    </div>

                    <!-- 可选属性放入折叠面板 -->
                    <el-collapse
                        v-if="normalizedSchema.optional_fields.length > 0"
                        v-model="expandedOptionalPanels"
                        class="optional-collapse"
                    >
                        <el-collapse-item name="optional">
                            <template #title>
                                <div class="collapse-title-row">
                                    <span>选填扩展属性</span>
                                    <el-tag size="small" type="info" effect="plain">
                                        {{ normalizedSchema.optional_fields.length }} 项
                                    </el-tag>
                                </div>
                            </template>
                            <el-row :gutter="20">
                                <el-col
                                    v-for="field in normalizedSchema.optional_fields"
                                    :key="field.id"
                                    :xs="24"
                                    :md="12"
                                >
                                    <DynamicAttributeField
                                        :field="field"
                                        :platform="formData.platform"
                                        v-model="attributeValues[field.id]"
                                        v-model:gtin-exempt="meliGtinExempt"
                                    />
                                </el-col>
                            </el-row>
                        </el-collapse-item>
                    </el-collapse>
                </el-form>

                <!-- 平台独有配置（extra_config） -->
                <div class="extra-config-box">
                    <div class="attr-group-title">平台专属发品配置</div>
                    <el-form label-width="130px" size="small">
                        <el-row v-if="formData.platform === 'MERCADO'" :gutter="16">
                            <el-col :xs="24" :sm="8">
                                <el-form-item label="刊登类型">
                                    <el-select v-model="extraConfig.listing_type_id" style="width: 100%">
                                        <el-option label="Clássico (gold_special)" value="gold_special" />
                                        <el-option label="Premium (gold_pro)" value="gold_pro" />
                                    </el-select>
                                </el-form-item>
                            </el-col>
                            <el-col :xs="24" :sm="8">
                                <el-form-item label="商品成色">
                                    <el-select v-model="extraConfig.condition" style="width: 100%">
                                        <el-option label="全新 (new)" value="new" />
                                        <el-option label="二手 (used)" value="used" />
                                    </el-select>
                                </el-form-item>
                            </el-col>
                            <el-col :xs="24" :sm="8">
                                <el-form-item label="GTIN 豁免状态">
                                    <el-checkbox v-model="meliGtinExempt">
                                        无原厂条码 (EMPTY_GTIN_REASON=17055160)
                                    </el-checkbox>
                                </el-form-item>
                            </el-col>
                        </el-row>

                        <el-row v-else-if="formData.platform === 'SHOPEE'" :gutter="16">
                            <el-col :xs="24" :sm="8">
                                <el-form-item label="物流渠道 ID">
                                    <el-input-number
                                        v-model="extraConfig.logistic_id"
                                        :controls="false"
                                        placeholder="如 90001"
                                        style="width: 100%"
                                    />
                                </el-form-item>
                            </el-col>
                            <el-col :xs="24" :sm="8">
                                <el-form-item label="备货天数 (DTS)">
                                    <el-input-number
                                        v-model="extraConfig.days_to_ship"
                                        :min="1"
                                        :max="30"
                                        style="width: 100%"
                                    />
                                </el-form-item>
                            </el-col>
                            <el-col :xs="24" :sm="8">
                                <el-form-item label="包裹重量 (kg)">
                                    <el-input-number
                                        v-model="extraConfig.weight"
                                        :min="0.01"
                                        :precision="3"
                                        :step="0.1"
                                        style="width: 100%"
                                    />
                                </el-form-item>
                            </el-col>
                        </el-row>

                        <el-alert
                            v-else
                            type="info"
                            show-icon
                            :closable="false"
                            title="Amazon BR SP-API 为二期预留接入平台，当前可先保存刊登草稿"
                        />
                    </el-form>
                </div>
            </div>

            <!-- 3. 多变体混编表格区（单品 SINGLE 与组合装 BUNDLE 自由混编） -->
            <div class="section-card">
                <div class="section-header">
                    <div class="header-title-group">
                        <span class="section-title">3. 价格、库存与多变体混编表格（SINGLE / BUNDLE）</span>
                        <el-switch
                            v-model="formData.has_variations"
                            inline-prompt
                            active-text="多变体链接"
                            inactive-text="单品链接"
                        />
                    </div>
                    <span class="section-sub-tip">
                        支持同一链接内自由混编物理单品与组合装 BOM，自动带出参考库存并独立定价
                    </span>
                </div>

                <VariantMixTable
                    v-model="variantRows"
                    :profiles="profiles"
                    :platform="formData.platform"
                    :has-variations="formData.has_variations"
                    :variation-fields="normalizedSchema.variation_fields"
                />
            </div>

            <!-- 4. 主图与纯文本详情描述 -->
            <div class="section-card">
                <div class="section-header">
                    <span class="section-title">4. 商品主图与详情描述</span>
                </div>

                <el-form label-width="100px" size="default">
                    <el-form-item label="主图列表">
                        <div class="pictures-editor">
                            <div class="picture-add-bar">
                                <el-input
                                    v-model.trim="newPictureUrl"
                                    placeholder="粘贴公网 HTTPS 图片 URL，回车或点击添加"
                                    clearable
                                    @keyup.enter="addPictureUrl"
                                >
                                    <template #append>
                                        <el-button :icon="Plus" @click="addPictureUrl">添加图片</el-button>
                                    </template>
                                </el-input>
                            </div>
                            <div v-if="formData.pictures.length > 0" class="picture-thumb-list">
                                <div
                                    v-for="(pic, idx) in formData.pictures"
                                    :key="`${pic}-${idx}`"
                                    class="picture-thumb-card"
                                >
                                    <el-image
                                        :src="pic"
                                        :preview-src-list="formData.pictures"
                                        :initial-index="idx"
                                        preview-teleported
                                        fit="cover"
                                        class="thumb-img"
                                    />
                                    <el-button
                                        type="danger"
                                        circle
                                        size="small"
                                        :icon="Delete"
                                        class="thumb-del-btn"
                                        @click="removePictureUrl(idx)"
                                    />
                                </div>
                            </div>
                        </div>
                    </el-form-item>

                    <el-form-item label="纯文本描述">
                        <el-input
                            v-model="formData.description"
                            type="textarea"
                            :rows="5"
                            placeholder="填写葡语商品详情纯文本描述（MeLi 建品后将自动通过 /items/{id}/description 提交）"
                        />
                    </el-form-item>
                </el-form>
            </div>
        </div>

        <!-- 草稿箱抽屉 -->
        <el-drawer
            v-model="draftDrawerVisible"
            title="刊登草稿箱与历史记录"
            size="680px"
            destroy-on-close
        >
            <div class="draft-drawer-toolbar">
                <el-select
                    v-model="draftFilterPlatform"
                    placeholder="按平台筛选"
                    clearable
                    size="small"
                    style="width: 160px"
                    @change="loadDraftList"
                >
                    <el-option
                        v-for="opt in PLATFORM_OPTIONS"
                        :key="opt.value"
                        :label="opt.label"
                        :value="opt.value"
                    />
                </el-select>
                <el-button size="small" :icon="Refresh" :loading="loadingDrafts" @click="loadDraftList">
                    刷新
                </el-button>
            </div>

            <el-table :data="draftList" v-loading="loadingDrafts" border size="small">
                <el-table-column label="平台" width="95">
                    <template #default="{ row }">
                        <el-tag size="small">{{ row.platform }}</el-tag>
                    </template>
                </el-table-column>
                <el-table-column prop="title" label="刊登标题" min-width="180" show-overflow-tooltip />
                <el-table-column label="变体" width="76" align="center">
                    <template #default="{ row }">
                        {{ row.variant_count ?? row.variants?.length ?? 0 }}
                    </template>
                </el-table-column>
                <el-table-column label="状态" width="90" align="center">
                    <template #default="{ row }">
                        <el-tag
                            size="small"
                            :type="row.status === 'PUBLISHED' ? 'success' : row.status === 'FAILED' ? 'danger' : 'info'"
                        >
                            {{ row.status }}
                        </el-tag>
                    </template>
                </el-table-column>
                <el-table-column label="操作" width="130" align="center">
                    <template #default="{ row }">
                        <el-button type="primary" link size="small" @click="loadListingIntoWorkbench(row.id)">
                            载入编辑
                        </el-button>
                        <el-button type="danger" link size="small" @click="handleDeleteDraft(row.id)">
                            删除
                        </el-button>
                    </template>
                </el-table-column>
            </el-table>
        </el-drawer>
    </div>
</template>

<script setup lang="ts" name="listingWorkbench">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
    CopyDocument,
    Delete,
    Document,
    FolderOpened,
    Plus,
    Refresh,
    Search,
    Upload,
} from '@element-plus/icons-vue'
import pimApi, {
    MELI_EMPTY_GTIN_ATTR,
    PLATFORM_OPTIONS,
    type CategoryPredictionItem,
    type ChannelListing,
    type ChannelListingAttribute,
    type ChannelListingVariant,
    type ChannelShopConfig,
    type ListingStatus,
    type MasterProductProfile,
    type NormalizedField,
    type NormalizedSchema,
    type PlatformType,
} from './api'
import DynamicAttributeField from './components/DynamicAttributeField.vue'
import VariantMixTable, { type VariantTableRow } from './components/VariantMixTable.vue'

const route = useRoute()

const loadingPage = ref(false)
const saving = ref(false)
const publishing = ref(false)
const splitting = ref(false)
const predictingCategory = ref(false)
const loadingSchema = ref(false)

const profiles = ref<MasterProductProfile[]>([])
const shops = ref<ChannelShopConfig[]>([])
const selectedProfileId = ref<string>('')
const predictedCategories = ref<CategoryPredictionItem[]>([])
const newPictureUrl = ref('')

const expandedOptionalPanels = ref<string[]>([])
const prefilledCount = ref(0)
const meliGtinExempt = ref(false)
const lastPublishError = ref('')
const showMeliSplitPrompt = ref(false)

// 草稿箱状态
const draftDrawerVisible = ref(false)
const loadingDrafts = ref(false)
const draftFilterPlatform = ref<string>('')
const draftList = ref<ChannelListing[]>([])

const schemaCacheMeta = reactive({
    loaded: false,
    fromCache: false,
    syncedAt: '' as string,
})

const normalizedSchema = ref<NormalizedSchema>({
    platform: 'MERCADO',
    category_id: '',
    required_fields: [],
    variation_fields: [],
    optional_fields: [],
})

const attributeValues = reactive<Record<string, unknown>>({})

const formData = reactive<{
    id: string
    platform: PlatformType
    shop: string
    category_id: string
    title: string
    description: string
    pictures: string[]
    has_variations: boolean
    platform_item_id: string
    status: ListingStatus
}>({
    id: '',
    platform: 'MERCADO',
    shop: '',
    category_id: '',
    title: '',
    description: '',
    pictures: [],
    has_variations: false,
    platform_item_id: '',
    status: 'DRAFT',
})

const extraConfig = reactive<{
    listing_type_id: string
    condition: string
    logistic_id: number | undefined
    days_to_ship: number
    weight: number | undefined
}>({
    listing_type_id: 'gold_special',
    condition: 'new',
    logistic_id: undefined,
    days_to_ship: 2,
    weight: undefined,
})

const createDefaultVariantRow = (): VariantTableRow => ({
    master_profile: null,
    target_type: 'SINGLE',
    target_sku: '',
    seller_sku: '',
    variation_attr_name: 'Opção',
    variation_attr_value: '',
    price: 99.9,
    available_quantity: 0,
    reference_stock: 0,
    picture_url: '',
})

const variantRows = ref<VariantTableRow[]>([createDefaultVariantRow()])

const filteredShops = computed(() =>
    shops.value.filter((s) => s.platform === formData.platform && s.is_active),
)

const currentTitleLimit = computed(() => {
    return PLATFORM_OPTIONS.find((p) => p.value === formData.platform)?.titleLimit || 120
})

const hasLoadedFields = computed(
    () =>
        normalizedSchema.value.required_fields.length > 0 ||
        normalizedSchema.value.optional_fields.length > 0,
)

const canSplitToSingles = computed(
    () =>
        Boolean(formData.id) &&
        formData.status !== 'PUBLISHED' &&
        variantRows.value.length >= 2,
)

const platformTagType = computed(() => {
    if (formData.platform === 'MERCADO') return 'warning'
    if (formData.platform === 'SHOPEE') return 'danger'
    return 'info'
})

const statusTagType = computed(() => {
    if (formData.status === 'PUBLISHED') return 'success'
    if (formData.status === 'FAILED') return 'danger'
    return 'info'
})

const statusLabel = computed(() => {
    const map: Record<ListingStatus, string> = {
        DRAFT: '草稿',
        PUBLISHED: '已发布',
        FAILED: '发布失败',
    }
    return map[formData.status] || formData.status
})

// 超过 1 条变体时自动切换为多变体模式
watch(
    () => variantRows.value.length,
    (len) => {
        if (len > 1 && !formData.has_variations) {
            formData.has_variations = true
        }
    },
)

const clearAttributeValues = () => {
    Object.keys(attributeValues).forEach((k) => {
        delete attributeValues[k]
    })
}

const getAllSchemaFields = (): NormalizedField[] => [
    ...normalizedSchema.value.required_fields,
    ...normalizedSchema.value.optional_fields,
]

const fetchInitialOptions = async () => {
    loadingPage.value = true
    try {
        const [profileRes, shopRes] = await Promise.all([
            pimApi.listProfiles({ page: 1, limit: 500 }),
            pimApi.listShops({ page: 1, limit: 200 }),
        ])
        if (profileRes.code === 2000) {
            profiles.value = profileRes.data?.data || []
        }
        if (shopRes.code === 2000) {
            shops.value = shopRes.data?.data || []
            if (!formData.shop && filteredShops.value.length > 0) {
                formData.shop = String(filteredShops.value[0].id)
            }
        }
    } finally {
        loadingPage.value = false
    }
}

const handlePlatformChange = () => {
    formData.category_id = ''
    predictedCategories.value = []
    schemaCacheMeta.loaded = false
    normalizedSchema.value = {
        platform: formData.platform,
        category_id: '',
        required_fields: [],
        variation_fields: [],
        optional_fields: [],
    }
    clearAttributeValues()
    prefilledCount.value = 0
    lastPublishError.value = ''
    showMeliSplitPrompt.value = false

    const matchedShop = filteredShops.value[0]
    formData.shop = matchedShop ? String(matchedShop.id) : ''
}

const handleSelectMasterProfile = async (profileId: string) => {
    if (!profileId) {
        prefilledCount.value = 0
        return
    }
    const profile = profiles.value.find((p) => String(p.id) === String(profileId))
    if (!profile) return

    // 1. 回填基础资料（标题、描述、图片与包装重量）
    if (profile.standard_title) {
        formData.title = profile.standard_title.slice(0, currentTitleLimit.value)
    }
    if (profile.description_plain && !formData.description) {
        formData.description = profile.description_plain
    }
    if (Array.isArray(profile.images) && profile.images.length > 0 && formData.pictures.length === 0) {
        formData.pictures = [...profile.images]
    }
    if (profile.weight_g && formData.platform === 'SHOPEE') {
        extraConfig.weight = Number((profile.weight_g / 1000).toFixed(3))
    }

    // 2. 自动将第一行空变体绑定至所选母档案并带出参考库存
    if (variantRows.value.length === 0 || !variantRows.value[0].target_sku) {
        const refStock = Number(profile.max_sellable_qty ?? 0)
        variantRows.value[0] = {
            ...(variantRows.value[0] || createDefaultVariantRow()),
            master_profile: String(profile.id),
            target_type: profile.target_type,
            target_sku: profile.target_sku,
            seller_sku: profile.target_sku,
            reference_stock: refStock,
            available_quantity: refStock,
            picture_url: Array.isArray(profile.images) && profile.images[0] ? profile.images[0] : '',
        }
    }

    // 3. 若类目已选，立即基于 ChannelAttributeMapping 拉取并预填动态属性
    if (formData.category_id) {
        await loadCategorySchema(false)
    } else if (profile.gtin_ean) {
        attributeValues.GTIN = profile.gtin_ean
    }
}

const handlePredictCategory = async () => {
    const query = formData.title.trim()
    if (!query) {
        ElMessage.warning('请先输入商品标题，再进行类目预测')
        return
    }
    predictingCategory.value = true
    try {
        const selectedShop = shops.value.find((s) => String(s.id) === formData.shop)
        const res = await pimApi.predictCategories({
            platform: formData.platform,
            q: query,
            shop_id: selectedShop?.shop_id,
        })
        if (res.code === 2000) {
            predictedCategories.value = res.data?.categories || []
            if (predictedCategories.value.length === 0) {
                ElMessage.info('未匹配到推荐类目，可尝试精简标题或手动输入类目 ID')
            }
        } else {
            ElMessage.error(res.msg || '类目预测失败')
        }
    } finally {
        predictingCategory.value = false
    }
}

const selectPredictedCategory = async (cat: CategoryPredictionItem) => {
    formData.category_id = cat.category_id
    await loadCategorySchema(false)
}

const applyPrefilledValues = (prefilled: Record<string, unknown>) => {
    let count = 0
    Object.entries(prefilled || {}).forEach(([attrId, val]) => {
        if (attrId.toUpperCase() === MELI_EMPTY_GTIN_ATTR.id) {
            meliGtinExempt.value = true
            return
        }
        if (val !== null && val !== undefined && val !== '') {
            attributeValues[attrId] = val
            count += 1
        }
    })
    prefilledCount.value = count
}

const loadCategorySchema = async (forceRefresh = false) => {
    const cid = formData.category_id.trim()
    if (!cid) {
        ElMessage.warning('请先填写或选择平台类目 ID')
        return
    }
    loadingSchema.value = true
    try {
        const selectedShop = shops.value.find((s) => String(s.id) === formData.shop)
        const res = await pimApi.getCategorySchema({
            platform: formData.platform,
            category_id: cid,
            profile_id: selectedProfileId.value || undefined,
            shop_id: selectedShop?.shop_id,
            refresh: forceRefresh || undefined,
        })
        if (res.code === 2000 && res.data) {
            normalizedSchema.value = res.data.normalized_schema || {
                platform: formData.platform,
                category_id: cid,
                required_fields: [],
                variation_fields: [],
                optional_fields: [],
            }
            schemaCacheMeta.loaded = true
            schemaCacheMeta.fromCache = Boolean(res.data.from_cache)
            schemaCacheMeta.syncedAt = res.data.synced_at || ''
            applyPrefilledValues(res.data.prefilled_values || {})
            if (prefilledCount.value > 0) {
                ElMessage.success(`已加载类目属性，并自动预填 ${prefilledCount.value} 项字段`)
            }
        } else {
            ElMessage.error(res.msg || '加载类目 Schema 失败')
        }
    } finally {
        loadingSchema.value = false
    }
}

const addPictureUrl = () => {
    const url = newPictureUrl.value.trim()
    if (!url) return
    if (!formData.pictures.includes(url)) {
        formData.pictures.push(url)
    }
    newPictureUrl.value = ''
}

const removePictureUrl = (idx: number) => {
    formData.pictures.splice(idx, 1)
}

const serializeSpuAttributes = (): ChannelListingAttribute[] => {
    const result: ChannelListingAttribute[] = []
    const fieldMap = new Map<string, NormalizedField>()
    getAllSchemaFields().forEach((f) => fieldMap.set(f.id, f))

    const allKeys = new Set<string>([
        ...Array.from(fieldMap.keys()),
        ...Object.keys(attributeValues),
    ])

    allKeys.forEach((attrId) => {
        // 美客多勾选 GTIN 豁免时跳过空 GTIN，统一提交 EMPTY_GTIN_REASON
        if (
            formData.platform === 'MERCADO' &&
            meliGtinExempt.value &&
            attrId.trim().toUpperCase() === 'GTIN'
        ) {
            return
        }

        const rawVal = attributeValues[attrId]
        if (rawVal === null || rawVal === undefined || rawVal === '') return

        const field = fieldMap.get(attrId)
        if (!field) {
            result.push({ id: attrId, value_name: String(rawVal) })
            return
        }

        if (field.type === 'select') {
            const valStr = String(rawVal)
            const matchedOpt = field.options.find((o) => o.id === valStr || o.name === valStr)
            if (matchedOpt) {
                result.push({
                    id: field.id,
                    name: field.name,
                    value_id: matchedOpt.id,
                    value_name: matchedOpt.name,
                })
            } else {
                result.push({ id: field.id, name: field.name, value_name: valStr })
            }
        } else if (field.type === 'multi_select') {
            const arr = Array.isArray(rawVal) ? rawVal : [rawVal]
            if (arr.length === 0) return
            const values = arr.map((item) => {
                const s = String(item)
                const matchedOpt = field.options.find((o) => o.id === s || o.name === s)
                return matchedOpt ? { id: matchedOpt.id, name: matchedOpt.name } : { name: s }
            })
            result.push({
                id: field.id,
                name: field.name,
                values,
                value_name: values.map((v) => v.name).join(', '),
            })
        } else if (field.type === 'number_unit') {
            const obj = rawVal as { number?: number; unit?: string }
            if (obj?.number === undefined || obj?.number === null || Number.isNaN(Number(obj.number))) {
                return
            }
            const unit = obj.unit || field.units[0]?.id || ''
            result.push({
                id: field.id,
                name: field.name,
                value_name: unit ? `${obj.number} ${unit}` : String(obj.number),
                value_unit: unit,
                value_struct: { number: Number(obj.number), unit },
            })
        } else if (field.type === 'boolean') {
            result.push({
                id: field.id,
                name: field.name,
                value_name: Boolean(rawVal) ? 'Sim' : 'Não',
            })
        } else {
            result.push({
                id: field.id,
                name: field.name,
                value_name: String(rawVal),
            })
        }
    })

    // 巴西站 MeLi GTIN 豁免防呆：勾选“无原厂条码”后自动附加 EMPTY_GTIN_REASON
    if (formData.platform === 'MERCADO' && meliGtinExempt.value) {
        result.push({
            id: MELI_EMPTY_GTIN_ATTR.id,
            value_id: MELI_EMPTY_GTIN_ATTR.value_id,
        })
    }

    return result
}

const serializeVariants = (): ChannelListingVariant[] => {
    return variantRows.value.map((row) => {
        const variantAttrs: ChannelListingAttribute[] = []
        if (formData.has_variations && row.variation_attr_value.trim()) {
            variantAttrs.push({
                id: row.variation_attr_name.trim() || 'Opção',
                name: row.variation_attr_name.trim() || 'Opção',
                value_name: row.variation_attr_value.trim(),
            })
        }
        return {
            ...(row.id ? { id: row.id } : {}),
            master_profile: row.master_profile || null,
            target_type: row.target_type,
            target_sku: row.target_sku.trim(),
            seller_sku: (row.seller_sku || row.target_sku).trim(),
            variant_attributes: variantAttrs,
            price: Number(row.price || 0).toFixed(2),
            available_quantity: Number(row.available_quantity || 0),
            picture_url: row.picture_url.trim(),
        }
    })
}

const buildListingPayload = (): Partial<ChannelListing> => {
    const extra: Record<string, unknown> = {}
    if (formData.platform === 'MERCADO') {
        extra.listing_type_id = extraConfig.listing_type_id || 'gold_special'
        extra.condition = extraConfig.condition || 'new'
        extra.currency_id = 'BRL'
    } else if (formData.platform === 'SHOPEE') {
        if (extraConfig.logistic_id) extra.logistic_id = extraConfig.logistic_id
        if (extraConfig.days_to_ship) extra.days_to_ship = extraConfig.days_to_ship
        if (extraConfig.weight) extra.weight = extraConfig.weight
    }

    return {
        ...(formData.id ? { id: formData.id } : {}),
        shop: formData.shop,
        platform: formData.platform,
        category_id: formData.category_id.trim(),
        title: formData.title.trim(),
        description: formData.description,
        pictures: [...formData.pictures],
        has_variations: formData.has_variations,
        spu_attributes: serializeSpuAttributes(),
        extra_config: extra,
        variants: serializeVariants(),
    }
}

const validateBeforeSave = (): boolean => {
    if (!formData.shop) {
        ElMessage.warning('请选择目标平台的授权店铺')
        return false
    }
    if (!formData.category_id.trim()) {
        ElMessage.warning('请填写或预测平台类目 ID')
        return false
    }
    if (!formData.title.trim()) {
        ElMessage.warning('请输入刊登标题')
        return false
    }
    if (variantRows.value.length === 0) {
        ElMessage.warning('请至少保留 1 条变体明细')
        return false
    }
    for (const row of variantRows.value) {
        if (!row.target_sku.trim()) {
            ElMessage.warning('每一条变体都必须绑定目标 SKU（单品或组合装）')
            return false
        }
        if (!row.price || Number(row.price) <= 0) {
            ElMessage.warning(`变体 ${row.target_sku} 的售价必须大于 0`)
            return false
        }
    }
    return true
}

const hydrateFromListing = (listing: ChannelListing) => {
    formData.id = String(listing.id || '')
    formData.platform = listing.platform
    formData.shop = String(listing.shop || '')
    formData.category_id = listing.category_id || ''
    formData.title = listing.title || ''
    formData.description = listing.description || ''
    formData.pictures = Array.isArray(listing.pictures) ? [...listing.pictures] : []
    formData.has_variations = Boolean(listing.has_variations)
    formData.platform_item_id = listing.platform_item_id || ''
    formData.status = listing.status || 'DRAFT'
    lastPublishError.value = listing.status === 'FAILED' ? (listing.error_message || '') : ''
    showMeliSplitPrompt.value = false

    const cfg = listing.extra_config || {}
    extraConfig.listing_type_id = String(cfg.listing_type_id || 'gold_special')
    extraConfig.condition = String(cfg.condition || 'new')
    extraConfig.logistic_id = cfg.logistic_id ? Number(cfg.logistic_id) : undefined
    extraConfig.days_to_ship = cfg.days_to_ship ? Number(cfg.days_to_ship) : 2
    extraConfig.weight = cfg.weight ? Number(cfg.weight) : undefined

    clearAttributeValues()
    meliGtinExempt.value = false
    for (const attr of listing.spu_attributes || []) {
        if (
            attr.id?.toUpperCase() === MELI_EMPTY_GTIN_ATTR.id &&
            String(attr.value_id) === MELI_EMPTY_GTIN_ATTR.value_id
        ) {
            meliGtinExempt.value = true
            continue
        }
        if (attr.value_struct) {
            attributeValues[attr.id] = {
                number: attr.value_struct.number,
                unit: attr.value_struct.unit,
            }
        } else if (Array.isArray(attr.values) && attr.values.length > 0) {
            attributeValues[attr.id] = attr.values.map((v) => v.id || v.name || '')
        } else {
            attributeValues[attr.id] = attr.value_id || attr.value_name || ''
        }
    }

    variantRows.value = (listing.variants || []).map((v) => {
        const firstAttr = Array.isArray(v.variant_attributes) ? v.variant_attributes[0] : undefined
        return {
            id: v.id ? String(v.id) : undefined,
            master_profile: v.master_profile ? String(v.master_profile) : null,
            target_type: v.target_type || 'SINGLE',
            target_sku: v.target_sku || '',
            seller_sku: v.seller_sku || v.target_sku || '',
            variation_attr_name: firstAttr?.id || firstAttr?.name || 'Opção',
            variation_attr_value: firstAttr?.value_name || firstAttr?.value_id || '',
            price: Number(v.price || 0),
            available_quantity: Number(v.available_quantity || 0),
            reference_stock: Number(v.reference_stock ?? v.available_quantity ?? 0),
            picture_url: v.picture_url || '',
            platform_variation_id: v.platform_variation_id || '',
        }
    })
    if (variantRows.value.length === 0) {
        variantRows.value = [createDefaultVariantRow()]
    }
}

const handleSaveDraft = async (silent = false): Promise<ChannelListing | null> => {
    if (!validateBeforeSave()) return null
    saving.value = true
    try {
        const payload = buildListingPayload()
        const res = formData.id
            ? await pimApi.updateListing({ ...payload, id: formData.id })
            : await pimApi.createListing(payload)

        if (res.code === 2000 && res.data) {
            hydrateFromListing(res.data)
            if (!silent) {
                ElMessage.success(res.msg || '刊登草稿保存成功')
            }
            return res.data
        }
        ElMessage.error(res.msg || '保存草稿失败')
        return null
    } finally {
        saving.value = false
    }
}

const promptMeliSplitDialog = async (errorMsg: string) => {
    showMeliSplitPrompt.value = true
    try {
        await ElMessageBox.confirm(
            `${errorMsg}。\n\n是否立即将当前多变体草稿一键拆分为 ${variantRows.value.length} 条独立的单品/组合装草稿？`,
            '美客多变体不同价防呆提示',
            {
                confirmButtonText: `一键拆分为 ${variantRows.value.length} 条独立草稿`,
                cancelButtonText: '稍后手动调整价格',
                type: 'warning',
            },
        )
        await handleSplitToSingles()
    } catch {
        // 用户取消拆分，保留顶部横幅可随时再次点击
    }
}

const handlePublish = async () => {
    const saved = await handleSaveDraft(true)
    if (!saved || !saved.id) return

    publishing.value = true
    lastPublishError.value = ''
    showMeliSplitPrompt.value = false
    try {
        const res = await pimApi.publishListing(saved.id)
        if (res.code === 2000 && res.data) {
            if (res.data.listing) {
                hydrateFromListing(res.data.listing)
            } else {
                formData.status = 'PUBLISHED'
                formData.platform_item_id = res.data.platform_item_id
            }
            ElMessage.success(
                `刊登成功！线上 ID: ${res.data.platform_item_id}（已同步 ${res.data.sku_mappings_synced} 条 SKU 出单映射）`,
            )
            return
        }

        const errMsg = res.msg || '刊登发布失败'
        lastPublishError.value = errMsg

        // 命中美客多不同价变体报错 -> 弹出防呆一键拆分引导
        if (
            formData.platform === 'MERCADO' &&
            (errMsg.includes('不同价格') || errMsg.includes('拆分为独立链接'))
        ) {
            await promptMeliSplitDialog(errMsg)
        } else {
            ElMessage.error(errMsg)
        }
    } finally {
        publishing.value = false
    }
}

const handleSplitToSingles = async (deleteSource = false) => {
    if (!formData.id) {
        const saved = await handleSaveDraft(true)
        if (!saved?.id) return
    }
    splitting.value = true
    try {
        const res = await pimApi.splitListingToSingles(formData.id, {
            delete_source: deleteSource,
        })
        if (res.code === 2000 && res.data) {
            ElMessage.success(
                res.msg || `已成功拆分为 ${res.data.created_count} 条独立刊登草稿`,
            )
            showMeliSplitPrompt.value = false
            lastPublishError.value = ''
            // 自动打开草稿箱方便逐条查看与发布
            draftDrawerVisible.value = true
            await loadDraftList()
        } else {
            ElMessage.error(res.msg || '拆分独立草稿失败')
        }
    } finally {
        splitting.value = false
    }
}

const resetForm = () => {
    formData.id = ''
    formData.category_id = ''
    formData.title = ''
    formData.description = ''
    formData.pictures = []
    formData.has_variations = false
    formData.platform_item_id = ''
    formData.status = 'DRAFT'
    selectedProfileId.value = ''
    predictedCategories.value = []
    clearAttributeValues()
    meliGtinExempt.value = false
    prefilledCount.value = 0
    lastPublishError.value = ''
    showMeliSplitPrompt.value = false
    schemaCacheMeta.loaded = false
    normalizedSchema.value = {
        platform: formData.platform,
        category_id: '',
        required_fields: [],
        variation_fields: [],
        optional_fields: [],
    }
    variantRows.value = [createDefaultVariantRow()]
}

const loadDraftList = async () => {
    loadingDrafts.value = true
    try {
        const res = await pimApi.listListings({
            page: 1,
            limit: 50,
            ...(draftFilterPlatform.value ? { platform: draftFilterPlatform.value } : {}),
        })
        if (res.code === 2000) {
            draftList.value = res.data?.data || []
        }
    } finally {
        loadingDrafts.value = false
    }
}

const openDraftDrawer = async () => {
    draftDrawerVisible.value = true
    await loadDraftList()
}

const loadListingIntoWorkbench = async (id: string) => {
    loadingPage.value = true
    try {
        const res = await pimApi.getListingDetail(id)
        if (res.code === 2000 && res.data) {
            hydrateFromListing(res.data)
            draftDrawerVisible.value = false
            if (formData.category_id) {
                await loadCategorySchema(false)
                // 回填已有属性，保留草稿中手工改过的值
                hydrateFromListing(res.data)
            }
            ElMessage.success('已载入刊登草稿')
        }
    } finally {
        loadingPage.value = false
    }
}

const handleDeleteDraft = async (id: string) => {
    try {
        await ElMessageBox.confirm('确定删除该刊登草稿？删除后不可恢复。', '删除确认', {
            type: 'warning',
        })
        const res = await pimApi.deleteListing(id)
        if (res.code === 2000) {
            ElMessage.success('已删除')
            if (formData.id === id) {
                resetForm()
            }
            await loadDraftList()
        } else {
            ElMessage.error(res.msg || '删除失败')
        }
    } catch {
        // 取消删除
    }
}

onMounted(async () => {
    await fetchInitialOptions()
    const routeId = route.params.id ? String(route.params.id) : ''
    if (routeId) {
        await loadListingIntoWorkbench(routeId)
        return
    }
    const queryProfileId = route.query.profile_id ? String(route.query.profile_id) : ''
    if (queryProfileId) {
        selectedProfileId.value = queryProfileId
        await handleSelectMasterProfile(queryProfileId)
    }
})
</script>

<style lang="scss" scoped>
.pim-workbench-page {
    padding: 12px 16px 32px;
    background: var(--el-bg-color-page);
    min-height: calc(100vh - 90px);
}

.workbench-topbar {
    position: sticky;
    top: 0;
    z-index: 20;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    padding: 12px 16px;
    margin-bottom: 14px;
    background: var(--el-bg-color);
    border: 1px solid var(--el-border-color-lighter);
    border-radius: 8px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.topbar-left,
.topbar-right {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}

.topbar-title {
    font-size: 16px;
    font-weight: 600;
    color: var(--el-text-color-primary);
    margin-right: 4px;
}

.workbench-error-banner {
    margin-bottom: 14px;
}

.error-banner-body {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
}

.section-card {
    background: var(--el-bg-color);
    border: 1px solid var(--el-border-color-lighter);
    border-radius: 8px;
    padding: 16px 18px;
    margin-bottom: 14px;
}

.section-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    padding-bottom: 12px;
    margin-bottom: 14px;
    border-bottom: 1px solid var(--el-border-color-extra-light);
}

.header-title-group {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
}

.section-title {
    font-size: 15px;
    font-weight: 600;
    color: var(--el-text-color-primary);
}

.section-sub-tip {
    font-size: 12px;
    color: var(--el-text-color-secondary);
}

.predict-result-bar {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    padding: 10px 12px;
    background: var(--el-fill-color-lighter);
    border-radius: 6px;
    margin-top: 4px;

    .predict-label {
        font-size: 12px;
        color: var(--el-text-color-secondary);
    }

    .predict-tag {
        cursor: pointer;
    }
}

.attr-group-block {
    margin-bottom: 12px;
}

.attr-group-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    font-weight: 600;
    color: var(--el-text-color-primary);
    margin-bottom: 12px;

    &.required-title::before {
        content: '*';
        color: var(--el-color-danger);
        font-weight: 700;
    }
}

.optional-collapse {
    margin-top: 8px;
    border-radius: 6px;

    .collapse-title-row {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        font-weight: 500;
    }
}

.extra-config-box {
    margin-top: 16px;
    padding-top: 14px;
    border-top: 1px dashed var(--el-border-color);
}

.pictures-editor {
    width: 100%;
}

.picture-add-bar {
    max-width: 560px;
    margin-bottom: 10px;
}

.picture-thumb-list {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
}

.picture-thumb-card {
    position: relative;
    width: 84px;
    height: 84px;
    border-radius: 6px;
    overflow: hidden;
    border: 1px solid var(--el-border-color-lighter);

    .thumb-img {
        width: 100%;
        height: 100%;
    }

    .thumb-del-btn {
        position: absolute;
        top: 4px;
        right: 4px;
        padding: 4px;
        opacity: 0.85;
    }
}

.draft-drawer-toolbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 12px;
}
</style>
