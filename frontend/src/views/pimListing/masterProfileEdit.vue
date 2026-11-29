<template>
    <div class="profile-edit-page" v-loading="loadingDetail">
        <!-- 顶部吸顶操作栏 -->
        <div class="edit-topbar">
            <div class="topbar-left">
                <el-button size="small" :icon="ArrowLeft" @click="goBackToList(false)">
                    返回母档案列表
                </el-button>
                <span class="topbar-title">
                    {{ isEditMode ? '编辑产品母档案' : '新增产品母档案' }}
                </span>
                <el-tag
                    size="small"
                    :type="form.target_type === 'BUNDLE' ? 'success' : 'primary'"
                    effect="light"
                >
                    {{ form.target_type === 'BUNDLE' ? '组合装 BOM' : '物理单品' }}
                </el-tag>
                <el-tag v-if="form.target_sku" size="small" type="info" effect="plain">
                    {{ form.target_sku }}
                </el-tag>
            </div>
            <div class="topbar-right">
                <el-button @click="goBackToList(false)" :disabled="saving">取消</el-button>
                <el-button
                    type="primary"
                    class="btn-save-primary"
                    :loading="saving"
                    @click="handleSave"
                >
                    保存母档案
                </el-button>
            </div>
        </div>

        <!-- 主体布局：左侧内容区 + 右侧锚点导航（复刻 UpSeller 编辑页结构） -->
        <div class="profile-editor-layout">
            <div class="profile-main-col">
                <el-form
                    ref="formRef"
                    :model="form"
                    :rules="rules"
                    label-width="125px"
                    label-position="left"
                    size="default"
                >
                    <!-- 1. 关联商品信息 / 组合信息（置顶：先选类型与商品，自动回填基本信息与图册） -->
                    <div id="sec-goods" class="section-card">
                        <div class="section-header">
                            <div class="section-title-group">
                                <span class="section-title">
                                    {{ form.target_type === 'BUNDLE' ? '组合信息' : '关联商品信息' }}
                                </span>
                                <el-tag
                                    size="small"
                                    :type="form.target_type === 'BUNDLE' ? 'success' : 'primary'"
                                    effect="plain"
                                >
                                    {{
                                        form.target_type === 'BUNDLE'
                                            ? '组合装可添加多个商品 SKU 并设置数量'
                                            : '单品仅可关联 1 个商品 SKU'
                                    }}
                                </el-tag>
                            </div>
                            <div v-if="selectedGoodsList.length > 0" class="goods-summary-pills">
                                <span>
                                    总成本：<strong>{{ totalEstimatedCost.toFixed(2) }}</strong>
                                </span>
                                <span>
                                    汇总克重：<strong>{{ totalCalculatedWeight }} g</strong>
                                </span>
                                <span>
                                    预计可售：<strong>{{ estimatedSellableStock }}</strong>
                                </span>
                            </div>
                        </div>

                        <el-form-item label="目标类型" prop="target_type" required class="goods-type-form-item">
                            <el-radio-group
                                v-model="form.target_type"
                                @change="handleTargetTypeChange"
                            >
                                <el-radio-button value="SINGLE">
                                    物理单品 (SINGLE)
                                </el-radio-button>
                                <el-radio-button value="BUNDLE">
                                    组合装 BOM (BUNDLE)
                                </el-radio-button>
                            </el-radio-group>
                        </el-form-item>

                        <!-- 点击弹出添加商品弹窗（按 SKU / SPU / 标题搜索 goods） -->
                        <div class="add-sku-bar">
                            <button
                                type="button"
                                class="add-sku-link-btn"
                                @click="openGoodsPicker"
                            >
                                <el-icon><Plus /></el-icon>
                                <span>添加商品SKU</span>
                            </button>
                            <span v-if="form.target_type === 'SINGLE' && selectedGoodsList.length > 0" class="add-sku-note">
                                （再次选择将替换当前单品）
                            </span>
                        </div>

                        <el-table
                            :data="selectedGoodsList"
                            border
                            class="selected-goods-table"
                            empty-text="暂未添加商品 SKU，请点击上方「+ 添加商品SKU」从商品库选择"
                        >
                            <el-table-column label="SKU / 商品标题" min-width="280">
                                <template #default="{ row }">
                                    <div class="goods-cell">
                                        <div class="goods-thumb">
                                            <img
                                                v-if="row.goods_image"
                                                :src="resolveMediaUrl(row.goods_image)"
                                                alt="SKU图"
                                            />
                                            <el-icon v-else :size="18" class="thumb-empty">
                                                <Picture />
                                            </el-icon>
                                        </div>
                                        <div class="goods-info">
                                            <div class="goods-code-row">
                                                <span class="goods-sku-text">{{ row.goods_code }}</span>
                                                <el-tag
                                                    v-if="row.spu"
                                                    size="small"
                                                    type="info"
                                                    effect="plain"
                                                >
                                                    SPU: {{ row.spu }}
                                                </el-tag>
                                            </div>
                                            <div class="goods-title-text" :title="row.goods_desc">
                                                {{ row.goods_desc || '-' }}
                                            </div>
                                        </div>
                                    </div>
                                </template>
                            </el-table-column>

                            <el-table-column label="采购成本" width="110" align="right">
                                <template #default="{ row }">
                                    {{ Number(row.goods_cost || 0).toFixed(2) }}
                                </template>
                            </el-table-column>

                            <el-table-column label="单件克重(g)" width="110" align="right">
                                <template #default="{ row }">
                                    {{ row.goods_weight || 0 }}
                                </template>
                            </el-table-column>

                            <el-table-column label="可售库存" width="100" align="right">
                                <template #default="{ row }">
                                    <el-tag
                                        size="small"
                                        :type="(row.available_stock || 0) > 0 ? 'success' : 'info'"
                                        effect="plain"
                                    >
                                        {{ row.available_stock ?? '-' }}
                                    </el-tag>
                                </template>
                            </el-table-column>

                            <el-table-column label="数量" width="160" align="center">
                                <template #default="{ row }">
                                    <el-input-number
                                        v-model="row.quantity"
                                        :min="1"
                                        :max="99999"
                                        :step="1"
                                        step-strictly
                                        controls-position="right"
                                        size="small"
                                        style="width: 120px"
                                        @change="syncPurchaseCostFromGoods"
                                    />
                                </template>
                            </el-table-column>

                            <el-table-column label="操作" width="90" align="center">
                                <template #default="{ $index }">
                                    <el-button
                                        type="danger"
                                        link
                                        size="small"
                                        @click="removeSelectedGoods($index)"
                                    >
                                        移除
                                    </el-button>
                                </template>
                            </el-table-column>
                        </el-table>
                    </div>

                    <!-- 2. 基本信息 -->
                    <div id="sec-basic" class="section-card">
                        <div class="section-header">
                            <span class="section-title">基本信息</span>
                            <span class="section-sub">
                                填写跨平台通用产品基础信息，单品与组合装均在此建档
                            </span>
                        </div>

                        <el-row :gutter="20">
                            <el-col :xs="24" :md="12">
                                <el-form-item label="目标 SKU" prop="target_sku" required>
                                    <el-input
                                        v-model.trim="form.target_sku"
                                        placeholder="仓库单品编码或组合装 SKU（单品选货后自动填充）"
                                        clearable
                                    />
                                </el-form-item>
                            </el-col>

                            <el-col :xs="24" :md="12">
                                <el-form-item label="品牌名称" prop="brand_name">
                                    <el-input
                                        v-model.trim="form.brand_name"
                                        placeholder="选填，如 Mondial / Generic"
                                        clearable
                                    />
                                </el-form-item>
                            </el-col>

                            <el-col :span="24">
                                <el-form-item label="葡语标准标题" prop="standard_title" required>
                                    <el-input
                                        v-model.trim="form.standard_title"
                                        placeholder="请输入产品标准标题"
                                        maxlength="200"
                                        show-word-limit
                                        clearable
                                    />
                                </el-form-item>
                            </el-col>

                            <el-col :xs="24" :md="12">
                                <el-form-item label="国际条形码" prop="gtin_ean">
                                    <el-input
                                        v-model.trim="form.gtin_ean"
                                        placeholder="GTIN / EAN（无码可留空）"
                                        clearable
                                    />
                                </el-form-item>
                            </el-col>

                            <el-col :xs="24" :md="12">
                                <el-form-item label="零售价" prop="retail_price">
                                    <el-input-number
                                        v-model="form.retail_price"
                                        :min="0"
                                        :precision="2"
                                        :controls="false"
                                        placeholder="请输入零售价"
                                        style="width: 100%"
                                    />
                                </el-form-item>
                            </el-col>

                            <el-col :xs="24" :md="12">
                                <el-form-item label="采购成本" prop="purchase_cost">
                                    <div class="cost-field-wrap">
                                        <el-input-number
                                            v-model="form.purchase_cost"
                                            :min="0"
                                            :precision="2"
                                            :controls="false"
                                            placeholder="自动按关联商品计算，可手动调整"
                                            style="width: 100%"
                                        />
                                        <div
                                            v-if="selectedGoodsList.length > 0 && isPurchaseCostManualAdjusted"
                                            class="cost-adjust-hint"
                                        >
                                            <span>按商品明细合计：{{ totalEstimatedCost.toFixed(2) }}</span>
                                            <el-button
                                                type="primary"
                                                link
                                                size="small"
                                                @click="syncPurchaseCostFromGoods"
                                            >
                                                恢复自动计算
                                            </el-button>
                                        </div>
                                    </div>
                                </el-form-item>
                            </el-col>

                            <el-col :span="24">
                                <el-form-item label="纯文本描述" prop="description_plain">
                                    <el-input
                                        v-model="form.description_plain"
                                        type="textarea"
                                        :rows="3"
                                        placeholder="通用产品纯文本描述，刊登时将自动带入各平台"
                                    />
                                </el-form-item>
                            </el-col>
                        </el-row>
                    </div>

                    <!-- 3. 产品图册（自动同步所选商品图片 + 本地上传 + 系统图册 + 网络图） -->
                    <div id="sec-gallery" class="section-card">
                        <div class="section-header">
                            <div class="section-title-group">
                                <span class="section-title">产品图册</span>
                                <el-tag size="small" type="info" effect="plain">
                                    共 {{ form.images.length }} 张
                                </el-tag>
                            </div>
                            <div class="section-actions">
                                <el-input
                                    v-model.trim="newImageUrlInput"
                                    placeholder="粘贴网络图片 URL 添加"
                                    size="small"
                                    clearable
                                    style="width: 240px"
                                    @keyup.enter="handleAddNetworkImage"
                                />
                                <el-button
                                    size="small"
                                    type="primary"
                                    plain
                                    @click="handleAddNetworkImage"
                                >
                                    添加网络图
                                </el-button>
                                <el-button
                                    size="small"
                                    :icon="Picture"
                                    @click="openSystemGallery"
                                >
                                    从系统图册选择
                                </el-button>
                                <el-button
                                    v-if="selectedGoodsList.length > 0"
                                    size="small"
                                    :icon="Refresh"
                                    @click="syncImagesFromSelectedGoods(true)"
                                >
                                    从已选商品同步图片
                                </el-button>
                            </div>
                        </div>

                        <div class="gallery-grid">
                            <div
                                v-for="(imgUrl, idx) in form.images"
                                :key="`${imgUrl}_${idx}`"
                                class="gallery-card"
                                :class="{ 'is-cover': idx === 0 }"
                            >
                                <div class="gallery-thumb-wrap" @click="openImagePreview(idx)">
                                    <img
                                        :src="resolveMediaUrl(imgUrl)"
                                        loading="lazy"
                                        alt="产品图"
                                        class="gallery-thumb"
                                    />
                                    <span v-if="idx === 0" class="cover-badge">主图</span>
                                </div>
                                <div class="gallery-card-actions">
                                    <el-button
                                        v-if="idx !== 0"
                                        type="primary"
                                        link
                                        size="small"
                                        @click="setAsCoverImage(idx)"
                                    >
                                        设为主图
                                    </el-button>
                                    <span v-else class="cover-text">首图</span>
                                    <el-button
                                        type="danger"
                                        link
                                        size="small"
                                        @click="removeGalleryImage(idx)"
                                    >
                                        删除
                                    </el-button>
                                </div>
                            </div>

                            <!-- 本地上传卡片（呼应 UpSeller 图片区 + 按钮） -->
                            <el-upload
                                class="gallery-uploader"
                                :show-file-list="false"
                                multiple
                                accept="image/jpeg,image/png,image/gif,image/bmp,image/webp"
                                :before-upload="beforeImageUpload"
                                :http-request="handleLocalImageUpload"
                            >
                                <div class="upload-trigger-box" v-loading="uploadingImages">
                                    <el-icon :size="24"><Plus /></el-icon>
                                    <span>上传图片</span>
                                </div>
                            </el-upload>
                        </div>

                        <div class="gallery-tip">
                            <el-icon class="tip-icon"><InfoFilled /></el-icon>
                            <span>
                                选择仓库商品后会自动将商品图片同步至图册（自动去重）；您也可以直接点击「+ 上传图片」上传本地图片，第一张默认作为主图。
                            </span>
                        </div>
                    </div>

                    <!-- 4. 包装尺寸与通用物理参数 -->
                    <div id="sec-spec" class="section-card">
                        <div class="section-header">
                            <span class="section-title">包装尺寸与通用物理参数</span>
                            <el-button
                                v-if="totalCalculatedWeight > 0"
                                type="primary"
                                link
                                size="small"
                                @click="applyCalculatedWeight"
                            >
                                同步商品汇总克重 ({{ totalCalculatedWeight }} g)
                            </el-button>
                        </div>

                        <el-row :gutter="16">
                            <el-col :xs="12" :sm="6">
                                <el-form-item label="克重(g)" label-width="80px">
                                    <el-input-number
                                        v-model="form.weight_g"
                                        :min="0"
                                        :controls="false"
                                        style="width: 100%"
                                    />
                                </el-form-item>
                            </el-col>
                            <el-col :xs="12" :sm="6">
                                <el-form-item label="长(cm)" label-width="80px">
                                    <el-input-number
                                        v-model="form.length_cm"
                                        :min="0"
                                        :precision="2"
                                        :controls="false"
                                        style="width: 100%"
                                    />
                                </el-form-item>
                            </el-col>
                            <el-col :xs="12" :sm="6">
                                <el-form-item label="宽(cm)" label-width="80px">
                                    <el-input-number
                                        v-model="form.width_cm"
                                        :min="0"
                                        :precision="2"
                                        :controls="false"
                                        style="width: 100%"
                                    />
                                </el-form-item>
                            </el-col>
                            <el-col :xs="12" :sm="6">
                                <el-form-item label="高(cm)" label-width="80px">
                                    <el-input-number
                                        v-model="form.height_cm"
                                        :min="0"
                                        :precision="2"
                                        :controls="false"
                                        style="width: 100%"
                                    />
                                </el-form-item>
                            </el-col>
                            <el-col :span="24">
                                <el-form-item label="通用物理参数" label-width="115px">
                                    <el-input
                                        v-model="commonAttrsText"
                                        type="textarea"
                                        :rows="3"
                                        placeholder='JSON 格式，如 {"color": "Preto", "voltage": "110V", "material": "ABS"}'
                                    />
                                </el-form-item>
                            </el-col>
                        </el-row>
                    </div>
                </el-form>
            </div>

            <!-- 右侧锚点快速导航（呼应 UpSeller 右侧边栏） -->
            <div class="profile-anchor-col">
                <div class="anchor-card">
                    <div
                        v-for="item in anchorNavList"
                        :key="item.id"
                        class="anchor-item"
                        :class="{ 'is-active': activeAnchor === item.id }"
                        @click="scrollToSection(item.id)"
                    >
                        {{ item.label }}
                    </div>
                </div>
            </div>
        </div>

        <!-- 添加商品 SKU 弹窗 -->
        <GoodsSkuPickerDialog
            v-if="goodsPickerVisible"
            ref="goodsPickerRef"
            @closed="goodsPickerVisible = false"
            @confirm="handleGoodsPicked"
        />

        <!-- 系统图册弹窗 -->
        <imageGalleryDialog
            v-if="systemGalleryVisible"
            ref="systemGalleryRef"
            @closed="systemGalleryVisible = false"
            @confirm="handleSystemGalleryConfirm"
        />

        <!-- 全屏大图预览 -->
        <el-image-viewer
            v-if="previewVisible"
            :url-list="previewUrlList"
            :initial-index="previewIndex"
            @close="previewVisible = false"
        />
    </div>
</template>

<script setup lang="ts" name="masterProfileEdit">
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { FormInstance, FormRules, UploadRawFile, UploadRequestOptions } from 'element-plus'
import { ElMessage } from 'element-plus'
import { ArrowLeft, InfoFilled, Picture, Plus, Refresh } from '@element-plus/icons-vue'
import Api from '@/api/api'
import { useTabsStore } from '@/store/tabs'
import imageGalleryDialog from '@/views/goods/goodsList/components/imageGalleryDialog.vue'
import { resolveMediaUrl } from '@/views/productCrawl/crawlProduct/components/specHelper'
import GoodsSkuPickerDialog from './components/GoodsSkuPickerDialog.vue'
import pimApi, {
    type GoodsSearchItem,
    type MasterProductProfile,
    type ProfileBomItem,
    type TargetType,
} from './api'

const route = useRoute()
const router = useRouter()
const tabsStore = useTabsStore()

const profileId = computed(() => (route.params.id ? String(route.params.id) : ''))
const isEditMode = computed(() => Boolean(profileId.value))

const loadingDetail = ref(false)
const saving = ref(false)
const uploadingImages = ref(false)
const formRef = ref<FormInstance | null>(null)
const activeAnchor = ref('sec-goods')

const anchorNavList = computed(() => [
    { id: 'sec-goods', label: form.target_type === 'BUNDLE' ? '组合信息' : '关联商品' },
    { id: 'sec-basic', label: '基本信息' },
    { id: 'sec-gallery', label: '产品图册' },
    { id: 'sec-spec', label: '包装与参数' },
])

const form = reactive<{
    target_type: TargetType
    target_sku: string
    standard_title: string
    brand_name: string
    gtin_ean: string
    retail_price: number
    purchase_cost: number
    weight_g: number
    length_cm: number
    width_cm: number
    height_cm: number
    images: string[]
    description_plain: string
}>({
    target_type: 'SINGLE',
    target_sku: '',
    standard_title: '',
    brand_name: '',
    gtin_ean: '',
    retail_price: 0,
    purchase_cost: 0,
    weight_g: 0,
    length_cm: 0,
    width_cm: 0,
    height_cm: 0,
    images: [],
    description_plain: '',
})

const commonAttrsText = ref('{}')
const newImageUrlInput = ref('')
const selectedGoodsList = ref<ProfileBomItem[]>([])

const goodsPickerVisible = ref(false)
const goodsPickerRef = ref<InstanceType<typeof GoodsSkuPickerDialog> | null>(null)
const systemGalleryVisible = ref(false)
const systemGalleryRef = ref<InstanceType<typeof imageGalleryDialog> | null>(null)

const previewVisible = ref(false)
const previewIndex = ref(0)
const previewUrlList = computed(() => form.images.map((u) => resolveMediaUrl(u)))

const rules = computed<FormRules>(() => ({
    target_type: [{ required: true, message: '请选择目标类型', trigger: 'change' }],
    target_sku: [{ required: true, message: '请填写目标 SKU', trigger: 'blur' }],
    standard_title: [{ required: true, message: '请填写葡语标准标题', trigger: 'blur' }],
}))

const totalEstimatedCost = computed(() =>
    selectedGoodsList.value.reduce(
        (sum, item) => sum + Number(item.goods_cost || 0) * Math.max(1, Number(item.quantity || 1)),
        0
    )
)

const isPurchaseCostManualAdjusted = computed(() => {
    const expected = Number(totalEstimatedCost.value.toFixed(2))
    const current = Number(Number(form.purchase_cost || 0).toFixed(2))
    return Math.abs(expected - current) >= 0.005
})

const syncPurchaseCostFromGoods = () => {
    form.purchase_cost = Number(totalEstimatedCost.value.toFixed(2))
}

const totalCalculatedWeight = computed(() =>
    selectedGoodsList.value.reduce(
        (sum, item) => sum + Math.round(Number(item.goods_weight || 0)) * Math.max(1, Number(item.quantity || 1)),
        0
    )
)

const estimatedSellableStock = computed(() => {
    if (selectedGoodsList.value.length === 0) return 0
    const candidates = selectedGoodsList.value.map((item) => {
        const stock = Number(item.available_stock || 0)
        const qty = Math.max(1, Number(item.quantity || 1))
        return Math.floor(stock / qty)
    })
    return Math.min(...candidates)
})

const scrollToSection = (id: string) => {
    activeAnchor.value = id
    const el = document.getElementById(id)
    if (el) {
        el.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
}

const handleTargetTypeChange = (nextType: string | number | boolean | undefined) => {
    if (nextType === 'SINGLE' && selectedGoodsList.value.length > 1) {
        selectedGoodsList.value = selectedGoodsList.value.slice(0, 1)
        syncPurchaseCostFromGoods()
        ElMessage.info('切换为物理单品模式，已自动保留第 1 个关联商品 SKU 并重算采购成本')
    }
}

const openGoodsPicker = () => {
    goodsPickerVisible.value = true
    nextTick(() => {
        const existingCodes = selectedGoodsList.value.map((i) => i.goods_code)
        goodsPickerRef.value?.open(form.target_type, existingCodes)
    })
}

const appendUniqueImages = (urls: string[]): number => {
    let added = 0
    for (const raw of urls) {
        const u = String(raw || '').trim()
        if (u && !form.images.includes(u)) {
            form.images.push(u)
            added += 1
        }
    }
    return added
}

const collectGoodsImages = (goodsItems: Array<GoodsSearchItem | ProfileBomItem>): string[] => {
    const urls: string[] = []
    for (const item of goodsItems) {
        if (item.goods_image && String(item.goods_image).trim()) {
            urls.push(String(item.goods_image).trim())
        }
        if (Array.isArray(item.goods_images)) {
            for (const img of item.goods_images) {
                if (img && String(img).trim()) {
                    urls.push(String(img).trim())
                }
            }
        }
    }
    return urls
}

const syncImagesFromSelectedGoods = (showToast = false) => {
    const added = appendUniqueImages(collectGoodsImages(selectedGoodsList.value))
    if (showToast) {
        if (added > 0) {
            ElMessage.success(`已从已选商品同步 ${added} 张新图片到图册`)
        } else {
            ElMessage.info('已选商品的图片均已在图册中（或所选商品暂无图片）')
        }
    }
    return added
}

const handleGoodsPicked = (pickedItems: GoodsSearchItem[]) => {
    if (!pickedItems || pickedItems.length === 0) return

    if (form.target_type === 'SINGLE') {
        const g = pickedItems[0]
        const prev = selectedGoodsList.value.find((i) => i.goods_code === g.goods_code)
        selectedGoodsList.value = [
            {
                goods_id: g.id,
                goods_code: g.goods_code,
                child_sku: g.goods_code,
                spu: g.spu,
                goods_desc: g.goods_desc,
                goods_image: g.goods_image,
                goods_images: g.goods_images || [],
                goods_cost: g.goods_cost,
                goods_weight: g.goods_weight,
                available_stock: g.available_stock,
                quantity: prev?.quantity || 1,
            },
        ]

        // 单品模式下，若主表基础字段为空，自动带入该商品基础资料
        if (!form.target_sku.trim()) form.target_sku = g.goods_code
        if (!form.standard_title.trim() && g.goods_desc) form.standard_title = g.goods_desc
        if (!form.brand_name.trim() && g.goods_brand) form.brand_name = g.goods_brand
        if (!form.gtin_ean.trim() && g.goods_barcode) form.gtin_ean = g.goods_barcode
        if (!form.retail_price && g.goods_price) {
            form.retail_price = Number((Number(g.goods_price) * (prev?.quantity || 1)).toFixed(2))
        }
        if (!form.weight_g && g.goods_weight) form.weight_g = g.goods_weight
        if (!form.length_cm && g.goods_w) form.length_cm = Number((g.goods_w / 10).toFixed(2))
        if (!form.width_cm && g.goods_d) form.width_cm = Number((g.goods_d / 10).toFixed(2))
        if (!form.height_cm && g.goods_h) form.height_cm = Number((g.goods_h / 10).toFixed(2))
    } else {
        const existingMap = new Map(selectedGoodsList.value.map((i) => [i.goods_code, i]))
        const merged: ProfileBomItem[] = [...selectedGoodsList.value]
        for (const g of pickedItems) {
            const existed = existingMap.get(g.goods_code)
            if (existed) {
                existed.goods_image = g.goods_image || existed.goods_image
                existed.goods_images = g.goods_images || existed.goods_images
                existed.goods_cost = g.goods_cost
                existed.goods_weight = g.goods_weight
                existed.available_stock = g.available_stock
            } else {
                const row: ProfileBomItem = {
                    goods_id: g.id,
                    goods_code: g.goods_code,
                    child_sku: g.goods_code,
                    spu: g.spu,
                    goods_desc: g.goods_desc,
                    goods_image: g.goods_image,
                    goods_images: g.goods_images || [],
                    goods_cost: g.goods_cost,
                    goods_weight: g.goods_weight,
                    available_stock: g.available_stock,
                    quantity: 1,
                }
                merged.push(row)
                existingMap.set(g.goods_code, row)
            }
        }
        selectedGoodsList.value = merged
        if (!form.weight_g && totalCalculatedWeight.value > 0) {
            form.weight_g = totalCalculatedWeight.value
        }
    }

    // 根据关联商品（单品采购价×数量 / 组合装全部商品采购价总和）自动更新采购成本
    syncPurchaseCostFromGoods()

    // 自动将所选商品的图片同步到产品图册
    const syncedImgCount = appendUniqueImages(collectGoodsImages(pickedItems))
    if (syncedImgCount > 0) {
        ElMessage.success(`已添加 ${pickedItems.length} 个商品，并自动同步 ${syncedImgCount} 张图片到图册`)
    } else {
        ElMessage.success(`已添加 ${pickedItems.length} 个商品`)
    }
}

const removeSelectedGoods = (idx: number) => {
    selectedGoodsList.value.splice(idx, 1)
    syncPurchaseCostFromGoods()
}

const applyCalculatedWeight = () => {
    form.weight_g = totalCalculatedWeight.value
    ElMessage.success(`已将包装克重更新为 ${totalCalculatedWeight.value} g`)
}

// 图册操作：本地上传 / 网络图 / 系统图册 / 主图切换 / 预览 / 删除
const beforeImageUpload = (rawFile: UploadRawFile) => {
    const validTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/bmp', 'image/webp']
    if (rawFile.type && !validTypes.includes(rawFile.type)) {
        ElMessage.error('仅支持 JPG / PNG / GIF / BMP / WebP 格式图片')
        return false
    }
    if (rawFile.size / 1024 / 1024 > 10) {
        ElMessage.error('单张图片大小不能超过 10MB')
        return false
    }
    return true
}

const handleLocalImageUpload = async (options: UploadRequestOptions) => {
    uploadingImages.value = true
    try {
        const res = await Api.apiSysImgUpload<{ data?: string[] } | string[]>({
            file: options.file as File,
        })
        const uploadedUrls = Array.isArray(res.data) ? res.data : res.data?.data || []
        if (res.code === 2000 && Array.isArray(uploadedUrls) && uploadedUrls.length > 0) {
            const added = appendUniqueImages(uploadedUrls.filter(Boolean))
            if (added > 0) {
                ElMessage.success(`上传成功，已添加 ${added} 张图片`)
            }
        } else {
            ElMessage.error(res.msg || '图片上传失败')
        }
    } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : '图片上传失败'
        ElMessage.error(msg)
    } finally {
        uploadingImages.value = false
    }
}

const handleAddNetworkImage = () => {
    const url = newImageUrlInput.value.trim()
    if (!url) return
    if (!/^https?:\/\/|^\/media\//i.test(url)) {
        ElMessage.warning('请输入以 http:// 或 https:// 开头的图片地址')
        return
    }
    const added = appendUniqueImages([url])
    if (added > 0) {
        newImageUrlInput.value = ''
        ElMessage.success('已添加到图册')
    } else {
        ElMessage.info('该图片已在图册中')
    }
}

const openSystemGallery = () => {
    systemGalleryVisible.value = true
    nextTick(() => {
        systemGalleryRef.value?.handleOpen(form.images, form.images[0] || '')
    })
}

const handleSystemGalleryConfirm = (urls: string[]) => {
    form.images = Array.from(new Set(urls.filter(Boolean)))
}

const setAsCoverImage = (idx: number) => {
    if (idx <= 0 || idx >= form.images.length) return
    const [target] = form.images.splice(idx, 1)
    form.images.unshift(target)
}

const removeGalleryImage = (idx: number) => {
    form.images.splice(idx, 1)
}

const openImagePreview = (idx: number) => {
    previewIndex.value = idx
    previewVisible.value = true
}

const goBackToList = (saved = false) => {
    const currentPath = route.path
    if (saved) {
        window.dispatchEvent(new CustomEvent('pim-profile-saved'))
    }
    router.push('/pimProfiles').then(() => {
        if (tabsStore.tabsList.length > 1) {
            tabsStore.removeTab(currentPath)
        }
    })
}

const loadDetail = async () => {
    if (!profileId.value) return
    loadingDetail.value = true
    try {
        const res = await pimApi.getProfileDetail(profileId.value)
        if (res.code === 2000 && res.data) {
            const row = res.data
            form.target_type = row.target_type
            form.target_sku = row.target_sku
            form.standard_title = row.standard_title
            form.brand_name = row.brand_name || ''
            form.gtin_ean = row.gtin_ean || ''
            form.retail_price = Number(row.retail_price || 0)
            form.purchase_cost = Number(row.purchase_cost || 0)
            form.weight_g = Number(row.weight_g || 0)
            form.length_cm = Number(row.length_cm || 0)
            form.width_cm = Number(row.width_cm || 0)
            form.height_cm = Number(row.height_cm || 0)
            form.images = Array.isArray(row.images) ? [...row.images] : []
            form.description_plain = row.description_plain || ''
            commonAttrsText.value = JSON.stringify(row.common_attributes || {}, null, 2)

            const stockMap = new Map(
                (row.bom_components || []).map((c) => [c.child_sku, c.available_stock])
            )
            selectedGoodsList.value = Array.isArray(row.bom_items)
                ? row.bom_items.map((item) => ({
                      ...item,
                      goods_code: item.goods_code || item.child_sku || '',
                      quantity: Math.max(1, Number(item.quantity || 1)),
                      available_stock: stockMap.get(item.goods_code || item.child_sku || ''),
                  }))
                : []
        }
    } finally {
        loadingDetail.value = false
    }
}

const handleSave = async () => {
    if (!formRef.value) return
    try {
        await formRef.value.validate()
    } catch {
        ElMessage.warning('请检查必填项是否填写完整')
        return
    }

    if (form.target_type === 'SINGLE' && selectedGoodsList.value.length > 1) {
        ElMessage.warning('物理单品最多只能关联 1 个商品 SKU')
        return
    }

    let parsedAttrs: Record<string, unknown> = {}
    if (commonAttrsText.value.trim()) {
        try {
            const parsed = JSON.parse(commonAttrsText.value)
            if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
                parsedAttrs = parsed
            } else {
                ElMessage.error('通用物理参数必须是合法的 JSON 对象')
                return
            }
        } catch {
            ElMessage.error('通用物理参数必须是合法的 JSON 对象')
            return
        }
    }

    const bomItemsPayload: ProfileBomItem[] = selectedGoodsList.value.map((item) => ({
        goods_id: item.goods_id || '',
        goods_code: item.goods_code,
        child_sku: item.goods_code,
        spu: item.spu || '',
        goods_desc: item.goods_desc || '',
        goods_image: item.goods_image || '',
        goods_cost: Number(item.goods_cost || 0),
        goods_weight: Math.round(Number(item.goods_weight || 0)),
        quantity: Math.max(1, Math.round(Number(item.quantity || 1))),
    }))

    saving.value = true
    try {
        const payload: Partial<MasterProductProfile> = {
            target_type: form.target_type,
            target_sku: form.target_sku.trim(),
            standard_title: form.standard_title.trim(),
            brand_name: form.brand_name.trim(),
            gtin_ean: form.gtin_ean.trim(),
            retail_price: Number(Number(form.retail_price || 0).toFixed(2)),
            purchase_cost: Number(Number(form.purchase_cost || 0).toFixed(2)),
            weight_g: Number(form.weight_g || 0),
            length_cm: Number(form.length_cm || 0),
            width_cm: Number(form.width_cm || 0),
            height_cm: Number(form.height_cm || 0),
            images: [...form.images],
            description_plain: form.description_plain,
            common_attributes: parsedAttrs,
            bom_items: bomItemsPayload,
        }

        const res = isEditMode.value
            ? await pimApi.updateProfile({ ...payload, id: profileId.value })
            : await pimApi.createProfile(payload)

        if (res.code === 2000) {
            ElMessage.success(isEditMode.value ? '母档案更新成功' : '母档案创建成功')
            goBackToList(true)
        } else {
            ElMessage.error(res.msg || '保存失败')
        }
    } finally {
        saving.value = false
    }
}

onMounted(() => {
    if (isEditMode.value) {
        loadDetail()
    }
})
</script>

<style lang="scss" scoped>
.profile-edit-page {
    min-height: calc(100vh - 90px);
    background: #f5f7fa;
    padding-bottom: 32px;
}

.edit-topbar {
    position: sticky;
    top: 0;
    z-index: 20;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    padding: 12px 20px;
    background: #ffffff;
    border-bottom: 1px solid #ebeef5;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);

    .topbar-left,
    .topbar-right {
        display: flex;
        align-items: center;
        gap: 10px;
        flex-wrap: wrap;
    }

    .topbar-title {
        font-size: 16px;
        font-weight: 600;
        color: #111827;
    }

    .btn-save-primary {
        background-color: #0052d9;
        border-color: #0052d9;

        &:hover,
        &:focus {
            background-color: #1677ff;
            border-color: #1677ff;
        }
    }
}

.profile-editor-layout {
    max-width: 1280px;
    margin: 16px auto 0;
    padding: 0 16px;
    display: flex;
    align-items: flex-start;
    gap: 18px;
}

.profile-main-col {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 16px;
}

.profile-anchor-col {
    width: 148px;
    flex-shrink: 0;
    position: sticky;
    top: 72px;
}

.anchor-card {
    background: #ffffff;
    border: 1px solid #ebeef5;
    border-radius: 8px;
    padding: 10px 0;

    .anchor-item {
        padding: 9px 16px;
        font-size: 13.5px;
        color: #6b7280;
        cursor: pointer;
        border-left: 3px solid transparent;
        transition: all 0.15s ease;

        &:hover {
            color: #1677ff;
            background: #f8fbff;
        }

        &.is-active {
            color: #1677ff;
            font-weight: 600;
            border-left-color: #1677ff;
            background: #f0f7ff;
        }
    }
}

.section-card {
    background: #ffffff;
    border: 1px solid #ebeef5;
    border-radius: 8px;
    padding: 18px 22px;
    scroll-margin-top: 72px;
}

.section-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    padding-bottom: 14px;
    margin-bottom: 18px;
    border-bottom: 1px solid #f1f5f9;

    .section-title-group {
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .section-title {
        font-size: 15.5px;
        font-weight: 600;
        color: #111827;
    }

    .section-sub {
        font-size: 12.5px;
        color: #9ca3af;
    }

    .section-actions {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
    }
}

.gallery-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
}

.gallery-card {
    width: 118px;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    overflow: hidden;
    background: #ffffff;
    transition: border-color 0.15s ease;

    &.is-cover {
        border-color: #1677ff;
        box-shadow: 0 0 0 2px rgba(22, 119, 255, 0.1);
    }

    .gallery-thumb-wrap {
        position: relative;
        width: 118px;
        height: 118px;
        background: #f9fafb;
        cursor: zoom-in;
        overflow: hidden;
    }

    .gallery-thumb {
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
    }

    .cover-badge {
        position: absolute;
        top: 6px;
        left: 6px;
        padding: 1px 6px;
        font-size: 11px;
        font-weight: 600;
        color: #ffffff;
        background: #1677ff;
        border-radius: 4px;
    }

    .gallery-card-actions {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 4px 8px;
        background: #f8fafc;
        border-top: 1px solid #f1f5f9;

        .cover-text {
            font-size: 12px;
            color: #1677ff;
            font-weight: 500;
        }
    }
}

.upload-trigger-box {
    width: 118px;
    height: 147px;
    border: 1.5px dashed #cbd5e1;
    border-radius: 8px;
    background: #f8fafc;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 6px;
    color: #64748b;
    font-size: 13px;
    cursor: pointer;
    transition: all 0.18s ease;

    &:hover {
        border-color: #1677ff;
        color: #1677ff;
        background: #f0f7ff;
    }
}

.gallery-tip {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-top: 12px;
    font-size: 12.5px;
    color: #6b7280;

    .tip-icon {
        color: #1677ff;
        flex-shrink: 0;
    }
}

.goods-summary-pills {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 14px;
    font-size: 13px;
    color: #4b5563;

    strong {
        color: #111827;
    }
}

.goods-type-form-item {
    margin-bottom: 14px;
}

.cost-field-wrap {
    width: 100%;
}

.cost-adjust-hint {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 4px;
    font-size: 12px;
    color: #9ca3af;
}

.add-sku-bar {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 12px;
}

.add-sku-link-btn {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 5px 10px;
    border: none;
    border-radius: 6px;
    background: transparent;
    color: #1677ff;
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
    transition: background-color 0.15s ease;

    &:hover {
        background: #eef6ff;
    }
}

.add-sku-note {
    font-size: 12.5px;
    color: #9ca3af;
}

.goods-cell {
    display: flex;
    align-items: center;
    gap: 10px;

    .goods-thumb {
        width: 44px;
        height: 44px;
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

        .thumb-empty {
            color: #cbd5e1;
        }
    }

    .goods-info {
        min-width: 0;
        flex: 1;
    }

    .goods-code-row {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 6px;
        margin-bottom: 2px;

        .goods-sku-text {
            font-weight: 600;
            color: #111827;
        }
    }

    .goods-title-text {
        font-size: 12.5px;
        color: #6b7280;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
}

@media (max-width: 960px) {
    .profile-anchor-col {
        display: none;
    }
}
</style>
