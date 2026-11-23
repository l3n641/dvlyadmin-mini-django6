<template>
    <div class="crawl-edit-page" v-loading="loadingDetail">
        <!-- 顶部吸顶操作栏 -->
        <div class="edit-topbar">
            <div class="topbar-left">
                <el-button size="small" icon="ArrowLeft" @click="goBackToList(false)">
                    返回采集箱
                </el-button>
                <span class="topbar-title">
                    {{ isEditMode ? '编辑采集商品' : '新增采集商品' }}
                </span>
                <el-tag v-if="formData.spu" size="small" type="primary" effect="plain">
                    {{ formData.spu }}
                </el-tag>
                <el-tag size="small" type="info">
                    {{ platformNameMap[formData.spider_name || 'yiwugo_cn'] || '义乌购' }}
                </el-tag>
                <el-tag size="small" type="success" effect="plain">
                    共 {{ skuRows.length }} 个 SKU
                </el-tag>
            </div>
            <div class="topbar-right">
                <el-button @click="goBackToList(false)">取 消</el-button>
                <el-button
                    type="primary"
                    plain
                    :loading="isSaving"
                    @click="submit(false)"
                >
                    保存采集草稿
                </el-button>
                <el-button
                    type="success"
                    :loading="isSaving"
                    @click="submit(true)"
                >
                    保存并认领到商品库
                </el-button>
            </div>
        </div>

        <!-- 主体内容区：左侧自由宽屏滚动 + 右侧悬浮快速定位 -->
        <div class="dxm-editor-layout">
            <div class="dxm-main-scroll" ref="scrollContainerRef">
                <!-- 仅将需要表单校验的 1、2 区块放在 el-form 内，避免下方海量 SKU 节点被 el-form 上下文订阅 -->
                <el-form
                    :model="formData"
                    :rules="rules"
                    ref="dialogForm"
                    label-width="115px"
                    size="default"
                >
                    <!-- 1. 采集来源与档口信息 -->
                    <div id="sec-source" class="dxm-section-card">
                        <div class="dxm-section-header">
                            <span class="dxm-section-title">采集来源与供应商档口</span>
                            <el-tag size="small" type="info">{{ platformNameMap[formData.spider_name || 'yiwugo_cn'] || '义乌购' }}</el-tag>
                        </div>
                        <el-row :gutter="16">
                            <el-col :span="6">
                                <el-form-item label="来源平台" prop="spider_name">
                                    <el-select v-model="formData.spider_name" style="width: 100%">
                                        <el-option
                                            v-for="(label, key) in platformNameMap"
                                            :key="key"
                                            :label="label"
                                            :value="key"
                                        />
                                    </el-select>
                                </el-form-item>
                            </el-col>
                            <el-col :span="18">
                                <el-form-item label="采集源链接" prop="spider_url">
                                    <el-input v-model.trim="formData.spider_url" placeholder="例如 https://www.yiwugo.com/product/detail/xxx.html" clearable>
                                        <template #append>
                                            <el-button :disabled="!formData.spider_url" @click="openExternalUrl(formData.spider_url)">
                                                访问源网页
                                            </el-button>
                                        </template>
                                    </el-input>
                                </el-form-item>
                            </el-col>
                            <el-col :span="8">
                                <el-form-item label="供应商/档口" prop="supplier_name">
                                    <el-select
                                        v-model="formData.supplier_name"
                                        placeholder="选择或输入采集档口名称"
                                        filterable
                                        allow-create
                                        default-first-option
                                        clearable
                                        style="width: 100%"
                                        @change="handleSupplierChange"
                                    >
                                        <el-option
                                            v-for="item in supplierList"
                                            :key="item.id"
                                            :label="item.supplier_name"
                                            :value="item.supplier_name"
                                        />
                                    </el-select>
                                </el-form-item>
                            </el-col>
                            <el-col :span="8">
                                <el-form-item label="实体档口地址" prop="shop_address">
                                    <el-input v-model.trim="formData.shop_address" placeholder="如：义乌国际商贸城二区G区15882" clearable />
                                </el-form-item>
                            </el-col>
                            <el-col :span="8">
                                <el-form-item label="档口联系电话" prop="shop_contact">
                                    <el-input v-model.trim="formData.shop_contact" placeholder="档口电话或微信号" clearable />
                                </el-form-item>
                            </el-col>
                        </el-row>
                    </div>

                    <!-- 2. 基本信息与商品管理属性 -->
                    <div id="sec-basic" class="dxm-section-card">
                        <div class="dxm-section-header">
                            <span class="dxm-section-title">基本信息与商品库属性</span>
                            <span class="dxm-section-sub">与「商品管理」字典实时联动，认领入库时若字典不存在将自动创建</span>
                        </div>
                        <el-row :gutter="16">
                            <el-col :span="16">
                                <el-form-item label="产品标题" prop="title">
                                    <el-input
                                        v-model="formData.title"
                                        maxlength="250"
                                        show-word-limit
                                        placeholder="请输入产品标题（认领后将作为商品描述）"
                                        clearable
                                    />
                                </el-form-item>
                            </el-col>
                            <el-col :span="8">
                                <el-form-item label="SPU主编码" prop="spu">
                                    <el-input v-model.trim="formData.spu" placeholder="不填则自动生成如 YWG-xxx" clearable />
                                </el-form-item>
                            </el-col>
                            <el-col :span="8">
                                <el-form-item label="商品类别" prop="goods_class">
                                    <el-tree-select
                                        v-model="formData.goods_class"
                                        node-key="goods_class"
                                        :data="goodsClassTree"
                                        default-expand-all
                                        check-strictly
                                        filterable
                                        allow-create
                                        default-first-option
                                        clearable
                                        :render-after-expand="false"
                                        :props="{ label: 'goods_class', value: 'goods_class', children: 'children' }"
                                        placeholder="请选择或输入商品类别"
                                        style="width: 100%"
                                    />
                                </el-form-item>
                            </el-col>
                            <el-col :span="8">
                                <el-form-item label="商品品牌" prop="goods_brand">
                                    <el-select
                                        v-model="formData.goods_brand"
                                        placeholder="选择或输入商品品牌"
                                        filterable
                                        allow-create
                                        default-first-option
                                        clearable
                                        style="width: 100%"
                                    >
                                        <el-option
                                            v-for="item in goodsBrandList"
                                            :key="item.id"
                                            :label="item.goods_brand"
                                            :value="item.goods_brand"
                                        />
                                    </el-select>
                                </el-form-item>
                            </el-col>
                            <el-col :span="8">
                                <el-form-item label="商品单位" prop="goods_unit">
                                    <el-select
                                        v-model="formData.goods_unit"
                                        placeholder="选择或输入商品单位"
                                        filterable
                                        allow-create
                                        default-first-option
                                        clearable
                                        style="width: 100%"
                                    >
                                        <el-option
                                            v-for="item in goodsUnitList"
                                            :key="item.id"
                                            :label="item.goods_unit"
                                            :value="item.goods_unit"
                                        />
                                    </el-select>
                                </el-form-item>
                            </el-col>
                            <el-col :span="8">
                                <el-form-item label="商品产地" prop="goods_origin">
                                    <el-select
                                        v-model="formData.goods_origin"
                                        placeholder="选择或输入商品产地"
                                        filterable
                                        allow-create
                                        default-first-option
                                        clearable
                                        style="width: 100%"
                                    >
                                        <el-option
                                            v-for="item in goodsOriginList"
                                            :key="item.id"
                                            :label="item.goods_origin"
                                            :value="item.goods_origin"
                                        />
                                    </el-select>
                                </el-form-item>
                            </el-col>
                            <el-col :span="8">
                                <el-form-item label="商品形状" prop="goods_shape">
                                    <el-select
                                        v-model="formData.goods_shape"
                                        placeholder="选择或输入商品形状"
                                        filterable
                                        allow-create
                                        default-first-option
                                        clearable
                                        style="width: 100%"
                                    >
                                        <el-option
                                            v-for="item in goodsShapeList"
                                            :key="item.id"
                                            :label="item.goods_shape"
                                            :value="item.goods_shape"
                                        />
                                    </el-select>
                                </el-form-item>
                            </el-col>
                            <el-col :span="8">
                                <el-form-item label="最小起批量" prop="min_order_qty">
                                    <el-input-number v-model="formData.min_order_qty" :min="1" :precision="0" style="width: 100%" />
                                </el-form-item>
                            </el-col>
                        </el-row>

                        <!-- 产品自定义属性参数（如材质、装箱数、风格等） -->
                        <div class="custom-attr-panel">
                            <div class="attr-panel-bar">
                                <span class="attr-label">商品详情属性参数（材质 / 容量 / 装箱规格等）：</span>
                                <el-button type="primary" plain size="small" icon="Plus" @click="addCustomAttribute">
                                    添加属性参数
                                </el-button>
                            </div>
                            <div v-if="(formData.custom_attributes || []).length > 0" class="attr-grid">
                                <div
                                    v-for="(attr, idx) in formData.custom_attributes"
                                    :key="idx"
                                    class="attr-item-row"
                                >
                                    <el-input v-model="attr.name" placeholder="属性名(如:材质)" style="width: 140px" />
                                    <span class="attr-colon">:</span>
                                    <el-input v-model="attr.value" placeholder="属性值(如:304不锈钢)" style="flex: 1" />
                                    <el-button type="danger" link icon="Delete" @click="removeCustomAttribute(idx)" />
                                </div>
                            </div>
                        </div>
                    </div>
                </el-form>

                <!-- 3. 产品图片（轮播主图画廊） -->
                <div id="sec-images" class="dxm-section-card">
                    <div class="dxm-section-header">
                        <span class="dxm-section-title">产品图片（轮播主图）</span>
                        <div class="dxm-header-actions">
                            <el-input
                                v-model.trim="newImageUrlInput"
                                placeholder="粘贴网络图片 URL 添加"
                                size="small"
                                clearable
                                style="width: 260px"
                                @keyup.enter="handleAddNetworkImage"
                            />
                            <el-button size="small" type="primary" plain @click="handleAddNetworkImage">添加网络图</el-button>
                            <el-button size="small" icon="Picture" @click="openImageGallery('main')">从系统图册选择</el-button>
                        </div>
                    </div>
                    <div class="goods-image-manager">
                        <div class="goods-image-list">
                            <div
                                v-for="(imgUrl, idx) in formData.extra_images || []"
                                :key="`${imgUrl}_${idx}`"
                                class="goods-image-card"
                                :class="{ 'is-main': isMainImage(imgUrl, idx) }"
                            >
                                <div class="goods-image-thumb-wrap" @click="openMainPreview(idx)">
                                    <img
                                        :src="resolveMediaUrl(imgUrl)"
                                        loading="lazy"
                                        class="goods-image-thumb"
                                        alt="产品图"
                                    />
                                    <span v-if="isMainImage(imgUrl, idx)" class="goods-main-badge">主图</span>
                                </div>
                                <div class="goods-image-actions">
                                    <el-button
                                        v-if="!isMainImage(imgUrl, idx)"
                                        type="primary"
                                        link
                                        size="small"
                                        @click="setMainImage(imgUrl)"
                                    >
                                        设为主图
                                    </el-button>
                                    <span v-else class="goods-main-label">主图</span>
                                    <el-button
                                        type="danger"
                                        link
                                        size="small"
                                        @click="removeMainImage(idx)"
                                    >
                                        删除
                                    </el-button>
                                </div>
                            </div>
                            <el-upload
                                class="goods-image-uploader"
                                :show-file-list="false"
                                multiple
                                accept="image/jpeg,image/png,image/gif,image/bmp,image/webp"
                                :before-upload="beforeImageUpload"
                                :http-request="handleMainImageUpload"
                            >
                                <div class="goods-upload-trigger" v-loading="uploadingImages">
                                    <el-icon :size="22"><Plus /></el-icon>
                                    <span>本地上传</span>
                                </div>
                            </el-upload>
                        </div>
                        <div class="goods-image-tip">
                            共 {{ (formData.extra_images || []).length }} 张产品轮播图。第一张默认为主图，也可点击「设为主图」切换。
                        </div>
                    </div>
                </div>

                <!-- 4. 变体设置（独立子组件：打字完全隔离，零整页 Diff） -->
                <VariantGenerator
                    :attributes="variantAttributes"
                    :color-dict="colorDictNames"
                    :specs-dict="specsDictNames"
                    @add-attr="handleAddVariantAttr"
                    @rename-attr="handleRenameVariantAttr"
                    @remove-attr="handleRemoveVariantAttr"
                    @add-values="handleAddVariantValues"
                    @remove-value="handleRemoveVariantValue"
                />

                <!-- 5. 价格与库存（独立子组件：原生轻表 + 单例 Popover + 分页） -->
                <SkuMatrixTable
                    :sku-rows="skuRows"
                    :attr-names="activeTableAttrNames"
                    @generate-codes="autoGenerateSkuCodes"
                    @add-row="addBlankSkuRow"
                    @remove-row="removeSkuRow"
                />

                <!-- 6. 规格附图（独立子组件：分页 + 单例上传器 + 单例 Popover + 懒加载） -->
                <SpecImagePanel
                    :sku-rows="skuRows"
                    :attr-names="activeTableAttrNames"
                    :extra-images="formData.extra_images || []"
                    :main-image="formData.main_image || ''"
                    :upload-files="uploadMultipleFiles"
                    @open-gallery="(skuIdx) => openImageGallery(skuIdx)"
                />

                <!-- 7. 产品描述与默认包装尺寸 -->
                <div id="sec-desc" class="dxm-section-card">
                    <div class="dxm-section-header">
                        <span class="dxm-section-title">产品描述与包装重量</span>
                    </div>
                    <el-form :model="formData" label-width="115px" size="default">
                        <el-row :gutter="16">
                            <el-col :span="6">
                                <el-form-item label="默认重量(g)">
                                    <el-input-number v-model="formData.weight" :min="1" :precision="1" style="width: 100%" />
                                </el-form-item>
                            </el-col>
                            <el-col :span="6">
                                <el-form-item label="默认长度(mm)">
                                    <el-input-number v-model="formData.default_w" :min="1" :precision="1" style="width: 100%" />
                                </el-form-item>
                            </el-col>
                            <el-col :span="6">
                                <el-form-item label="默认宽度(mm)">
                                    <el-input-number v-model="formData.default_d" :min="1" :precision="1" style="width: 100%" />
                                </el-form-item>
                            </el-col>
                            <el-col :span="6">
                                <el-form-item label="默认高度(mm)">
                                    <el-input-number v-model="formData.default_h" :min="1" :precision="1" style="width: 100%" />
                                </el-form-item>
                            </el-col>
                            <el-col :span="24">
                                <el-form-item label="简短描述">
                                    <el-input
                                        v-model="formData.short_desc"
                                        type="textarea"
                                        :rows="2"
                                        placeholder="产品核心卖点、装箱说明或采购备注"
                                    />
                                </el-form-item>
                            </el-col>
                            <el-col :span="24">
                                <el-form-item label="图文详情描述">
                                    <div class="desc-editor-box">
                                        <div class="desc-editor-toolbar">
                                            <el-radio-group v-model="descEditorMode" size="small">
                                                <el-radio-button value="rich">富文本编辑</el-radio-button>
                                                <el-radio-button value="html">HTML 源码</el-radio-button>
                                            </el-radio-group>
                                            <el-button
                                                v-if="(formData.detail_images || []).length > 0"
                                                size="small"
                                                type="primary"
                                                plain
                                                @click="appendDetailImagesToDescription"
                                            >
                                                一键插入采集详情图 ({{ (formData.detail_images || []).length }}张)
                                            </el-button>
                                        </div>
                                        <WangEditor
                                            v-if="!loadingDetail && descEditorMode === 'rich'"
                                            v-model="formData.description"
                                        />
                                        <el-input
                                            v-else-if="descEditorMode === 'html'"
                                            v-model="formData.description"
                                            type="textarea"
                                            :rows="10"
                                            placeholder="支持输入或粘贴原始 HTML 代码、详情页链接"
                                        />
                                    </div>
                                </el-form-item>
                            </el-col>
                            <el-col :span="24" v-if="(formData.detail_images || []).length > 0">
                                <el-form-item label="采集详情长图">
                                    <div class="detail-images-strip">
                                        <div
                                            v-for="(dUrl, dIdx) in formData.detail_images"
                                            :key="`${dUrl}_${dIdx}`"
                                            class="detail-img-item"
                                            @click="openDetailPreview(dIdx)"
                                        >
                                            <img
                                                :src="resolveMediaUrl(dUrl)"
                                                loading="lazy"
                                                class="detail-thumb"
                                                alt="详情图"
                                            />
                                        </div>
                                    </div>
                                </el-form-item>
                            </el-col>
                        </el-row>
                    </el-form>
                </div>
            </div>

            <!-- 右侧悬浮快捷锚点导航 -->
            <div class="dxm-anchor-nav">
                <div class="anchor-title">快速定位</div>
                <div
                    v-for="nav in anchorNavList"
                    :key="nav.id"
                    class="anchor-item"
                    @click="scrollToSection(nav.id)"
                >
                    {{ nav.label }}
                </div>
            </div>
        </div>

        <imageGalleryDialog
            ref="galleryDialogRef"
            v-if="isGalleryVisible"
            @confirm="handleGalleryConfirm"
            @closed="isGalleryVisible = false"
        />

        <SkuGenerateDialog
            ref="skuGenDialogRef"
            v-if="isSkuGenVisible"
            @generated="handleSkuCodesGenerated"
            @closed="isSkuGenVisible = false"
        />

        <el-image-viewer
            v-if="imgPreviewVisible"
            :url-list="imgPreviewList"
            :initial-index="imgPreviewIndex"
            teleported
            hide-on-click-modal
            @close="imgPreviewVisible = false"
        />
    </div>
</template>

<script setup lang="ts" name="crawlProductEdit">
    import { computed, defineAsyncComponent, nextTick, onMounted, ref } from 'vue'
    import { useRoute, useRouter } from 'vue-router'
    import { ElMessage, ElMessageBox } from 'element-plus'
    import { Plus } from '@element-plus/icons-vue'
    import type { FormInstance, FormRules, UploadRawFile, UploadRequestOptions } from 'element-plus'
    import XEUtils from 'xe-utils'
    import Api from '@/api/api'
    import { deepClone } from '@/utils/util'
    import { useTabsStore } from '@/store/tabs'
    import imageGalleryDialog from '@/views/goods/goodsList/components/imageGalleryDialog.vue'
    import VariantGenerator from './components/VariantGenerator.vue'
    import SkuMatrixTable from './components/SkuMatrixTable.vue'
    import SpecImagePanel from './components/SpecImagePanel.vue'
    import SkuGenerateDialog from './components/SkuGenerateDialog.vue'

    const WangEditor = defineAsyncComponent(() => import('@/components/editor/wangEditor.vue'))
    import {
        resolveMediaUrl,
        type EditableSkuRow,
        type VariantAttrItem,
    } from './components/specHelper'
    import crawlApi, { type CrawlProduct, type GoodsClassOption } from './api'
    import type { Id } from '@/types/api'

    const route = useRoute()
    const router = useRouter()
    const tabsStore = useTabsStore()

    const productId = computed(() => (route.params.id ? String(route.params.id) : ''))
    const isEditMode = computed(() => Boolean(productId.value))

    const platformNameMap: Record<string, string> = {
        yiwugo_cn: '义乌购(中文站)',
        yiwugo_en: '义乌购(英文站)',
        '1688': '1688(阿里巴巴)',
        aliexpress: '速卖通',
        pingduoduo: '拼多多批发',
        vvic: '搜款网(VVIC)',
        vova: 'VOVA',
        manual: '手动录入',
    }

    const anchorNavList = [
        { id: 'sec-source', label: '1. 来源与档口' },
        { id: 'sec-basic', label: '2. 基本属性' },
        { id: 'sec-images', label: '3. 产品图片' },
        { id: 'sec-variants', label: '4. 变体设置' },
        { id: 'sec-skus', label: '5. 价格与库存' },
        { id: 'sec-spec-images', label: '6. 规格附图' },
        { id: 'sec-desc', label: '7. 描述与包装' },
    ]

    const loadingDetail = ref(false)
    const isSaving = ref(false)
    const uploadingImages = ref(false)
    const isGalleryVisible = ref(false)
    const galleryTarget = ref<'main' | number>('main')
    const galleryDialogRef = ref<InstanceType<typeof imageGalleryDialog> | null>(null)
    const isSkuGenVisible = ref(false)
    const skuGenDialogRef = ref<InstanceType<typeof SkuGenerateDialog> | null>(null)
    const dialogForm = ref<FormInstance | null>(null)
    const scrollContainerRef = ref<HTMLElement | null>(null)
    const newImageUrlInput = ref('')
    const descEditorMode = ref<'rich' | 'html'>('rich')

    const appendDetailImagesToDescription = () => {
        const imgs = (formData.value.detail_images || []).filter(Boolean)
        if (!imgs.length) return
        const htmlBlock = imgs.map(u => `<p><img src="${resolveMediaUrl(u)}" style="max-width:100%;" /></p>`).join('')
        formData.value.description = (formData.value.description || '') + htmlBlock
        ElMessage.success(`已插入 ${imgs.length} 张详情图到图文描述`)
    }

    // 主图/详情图预览
    const imgPreviewVisible = ref(false)
    const imgPreviewList = ref<string[]>([])
    const imgPreviewIndex = ref(0)

    const openMainPreview = (idx: number) => {
        const list = (formData.value.extra_images || []).map(u => resolveMediaUrl(u))
        if (!list.length) return
        imgPreviewList.value = list
        imgPreviewIndex.value = idx
        imgPreviewVisible.value = true
    }

    const openDetailPreview = (idx: number) => {
        const list = (formData.value.detail_images || []).map(u => resolveMediaUrl(u))
        if (!list.length) return
        imgPreviewList.value = list
        imgPreviewIndex.value = idx
        imgPreviewVisible.value = true
    }

    // 商品管理字典列表
    const goodsUnitList = ref<Array<{ id: Id; goods_unit: string }>>([])
    const goodsClassList = ref<GoodsClassOption[]>([])
    const goodsClassTree = computed(() =>
        XEUtils.toArrayTree(goodsClassList.value, { parentKey: 'parent', strict: false }) as GoodsClassOption[]
    )
    const goodsColorList = ref<Array<{ id: Id; goods_color: string }>>([])
    const goodsBrandList = ref<Array<{ id: Id; goods_brand: string }>>([])
    const goodsShapeList = ref<Array<{ id: Id; goods_shape: string }>>([])
    const goodsSpecsList = ref<Array<{ id: Id; goods_specs: string }>>([])
    const goodsOriginList = ref<Array<{ id: Id; goods_origin: string }>>([])
    const supplierList = ref<Array<{ id: Id; supplier_name: string }>>([])

    const colorDictNames = computed(() => goodsColorList.value.map(i => i.goods_color).filter(Boolean))
    const specsDictNames = computed(() => goodsSpecsList.value.map(i => i.goods_specs).filter(Boolean))

    // 变体属性维度与 SKU 列表
    let nextAttrUid = 1
    let nextSkuUid = 1
    const variantAttributes = ref<VariantAttrItem[]>([])
    const skuRows = ref<EditableSkuRow[]>([])

    const activeTableAttrNames = computed<string[]>(() => {
        const names: string[] = []
        for (const attr of variantAttributes.value) {
            const n = (attr.name || '').trim()
            if (n && attr.values.length > 0 && !names.includes(n)) {
                names.push(n)
            }
        }
        for (const row of skuRows.value) {
            if (row.spec_attrs && typeof row.spec_attrs === 'object') {
                for (const k of Object.keys(row.spec_attrs)) {
                    const keyStr = k.trim()
                    if (keyStr && row.spec_attrs[k] && !names.includes(keyStr)) {
                        names.push(keyStr)
                    }
                }
            }
        }
        return names
    })

    const defaultForm = (): Partial<CrawlProduct> => ({
        spider_name: 'yiwugo_cn',
        spider_url: '',
        spu: '',
        title: '',
        supplier_name: '',
        supplier_site: '',
        shop_address: '',
        shop_contact: '',
        goods_class: '日用百货',
        goods_brand: '通用品牌',
        goods_unit: '件',
        goods_origin: '中国义乌',
        goods_shape: '',
        goods_suppliers: [],
        min_order_qty: 1,
        price_ranges: [],
        cost: 10,
        cost_premium: 5,
        default_price: 15,
        custom_attributes: [],
        main_image: '',
        extra_images: [],
        short_desc: '',
        description: '',
        detail_images: [],
        weight: 100,
        default_w: 100,
        default_d: 100,
        default_h: 100,
        crawl_status: 0,
    })

    const formData = ref<Partial<CrawlProduct>>(defaultForm())

    const rules: FormRules = {
        title: [{ required: true, message: '请输入产品标题', trigger: 'blur' }],
        supplier_name: [{ required: true, message: '请输入或选择供应商/档口名称', trigger: 'change' }],
        goods_class: [{ required: true, message: '请选择或输入商品类别', trigger: 'change' }],
        goods_unit: [{ required: true, message: '请选择或输入商品单位', trigger: 'change' }],
    }

    const scrollToSection = (secId: string) => {
        const container = scrollContainerRef.value
        const target = container?.querySelector<HTMLElement>(`#${secId}`)
        if (target && container) {
            container.scrollTo({ top: target.offsetTop - 12, behavior: 'smooth' })
        }
    }

    const openExternalUrl = (url?: string) => {
        if (!url) return
        window.open(url, '_blank', 'noopener,noreferrer')
    }

    const handleSupplierChange = (val: string) => {
        if (val) {
            formData.value.goods_suppliers = [val]
        }
    }

    const addCustomAttribute = () => {
        if (!Array.isArray(formData.value.custom_attributes)) {
            formData.value.custom_attributes = []
        }
        formData.value.custom_attributes.push({ name: '', value: '' })
    }

    const removeCustomAttribute = (idx: number) => {
        formData.value.custom_attributes?.splice(idx, 1)
    }

    // 主图与轮播图管理
    const isMainImage = (url: string, idx: number) => {
        if (formData.value.main_image) {
            return formData.value.main_image === url
        }
        return idx === 0
    }

    const setMainImage = (url: string) => {
        const list = [...(formData.value.extra_images || [])].filter(item => item !== url)
        formData.value.extra_images = [url, ...list]
        formData.value.main_image = url
    }

    const removeMainImage = (idx: number) => {
        const list = [...(formData.value.extra_images || [])]
        const [removed] = list.splice(idx, 1)
        formData.value.extra_images = list
        if (!list.length) {
            formData.value.main_image = ''
        } else if (!formData.value.main_image || formData.value.main_image === removed) {
            formData.value.main_image = list[0]
        }
    }

    const handleAddNetworkImage = () => {
        const url = newImageUrlInput.value.trim()
        if (!url) return
        const list = [...(formData.value.extra_images || [])]
        if (!list.includes(url)) {
            list.push(url)
            formData.value.extra_images = list
            if (!formData.value.main_image) {
                formData.value.main_image = url
            }
        }
        newImageUrlInput.value = ''
    }

    const beforeImageUpload = (rawFile: UploadRawFile) => {
        const allowedTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/bmp', 'image/webp']
        if (!allowedTypes.includes(rawFile.type)) {
            ElMessage.error('仅支持 jpg、png、gif、bmp、webp 格式的图片')
            return false
        }
        if (rawFile.size / 1024 / 1024 > 10) {
            ElMessage.error('单张图片大小不能超过 10MB')
            return false
        }
        return true
    }

    const uploadFileToServer = async (file: File): Promise<string[]> => {
        const res = await Api.apiSysImgUpload<{ data?: string[] } | string[]>({ file })
        const uploadedUrls = Array.isArray(res.data) ? res.data : (res.data?.data || [])
        if (res.code == 2000 && Array.isArray(uploadedUrls)) {
            return uploadedUrls.filter(Boolean)
        }
        throw new Error(res.msg || '图片上传失败')
    }

    const uploadMultipleFiles = async (files: File[]): Promise<string[]> => {
        const allUrls: string[] = []
        for (const f of files) {
            const urls = await uploadFileToServer(f)
            allUrls.push(...urls)
        }
        return allUrls
    }

    const handleMainImageUpload = async (options: UploadRequestOptions) => {
        uploadingImages.value = true
        try {
            const urls = await uploadFileToServer(options.file as File)
            const current = [...(formData.value.extra_images || [])]
            for (const u of urls) {
                if (!current.includes(u)) current.push(u)
            }
            formData.value.extra_images = current
            if (!formData.value.main_image && current.length > 0) {
                formData.value.main_image = current[0]
            }
        } catch (err: any) {
            ElMessage.error(err?.message || '图片上传失败')
        } finally {
            uploadingImages.value = false
        }
    }

    const openImageGallery = (target: 'main' | number) => {
        galleryTarget.value = target
        isGalleryVisible.value = true
        nextTick(() => {
            if (target === 'main') {
                galleryDialogRef.value?.handleOpen(formData.value.extra_images || [], formData.value.main_image || '')
            } else {
                const row = skuRows.value[target]
                const currentImgs = row?.sku_images || []
                galleryDialogRef.value?.handleOpen(currentImgs, currentImgs[0] || '')
            }
        })
    }

    const handleGalleryConfirm = (selectedUrls: string[]) => {
        if (galleryTarget.value === 'main') {
            formData.value.extra_images = [...selectedUrls]
            formData.value.main_image = selectedUrls[0] || ''
        } else {
            const row = skuRows.value[galleryTarget.value]
            if (row) {
                const cleaned = Array.from(new Set(selectedUrls.map(u => (u || '').trim()).filter(Boolean))).slice(0, 50)
                row.sku_images = cleaned
                row.sku_image = cleaned[0] || formData.value.main_image || ''
            }
        }
    }

    // SKU 编码生成（默认：{SPU}-{5位不重复随机数}）与笛卡尔积生成
    const makeRandomSkuCode = (prefix: string, usedCodes?: Set<string>): string => {
        const cleanPrefix = (prefix || '').trim().replace(/-+$/, '').trim() || 'SPU'
        const occupied = usedCodes || new Set<string>()
        for (const r of skuRows.value) {
            const c = (r.sku_code || '').trim()
            if (c) occupied.add(c)
        }
        for (let attempt = 0; attempt < 500; attempt++) {
            const rand5 = Math.floor(10000 + Math.random() * 90000)
            const candidate = `${cleanPrefix}-${rand5}`
            if (!occupied.has(candidate)) {
                occupied.add(candidate)
                return candidate
            }
        }
        const fallback = `${cleanPrefix}-${String(Date.now()).slice(-5)}`
        occupied.add(fallback)
        return fallback
    }

    const createDefaultSkuRow = (
        specAttrs: Record<string, string>,
        idx: number,
        inheritFrom?: EditableSkuRow,
        usedCodes?: Set<string>
    ): EditableSkuRow => {
        const initialImgs =
            inheritFrom && Array.isArray(inheritFrom.sku_images) && inheritFrom.sku_images.length > 0
                ? [...inheritFrom.sku_images]
                : (formData.value.main_image ? [formData.value.main_image] : [])
        return {
            _uid: nextSkuUid++,
            sku_code: makeRandomSkuCode(formData.value.spu || 'YWG', usedCodes),
            spec_attrs: { ...specAttrs },
            goods_barcode: '',
            sku_image: initialImgs[0] || formData.value.main_image || '',
            sku_images: initialImgs,
            goods_cost: Number(inheritFrom?.goods_cost ?? formData.value.cost ?? 10),
            goods_price: Number(inheritFrom?.goods_price ?? formData.value.default_price ?? 15),
            stock_qty: Number(inheritFrom?.stock_qty ?? 999),
            safety_stock: Number(inheritFrom?.safety_stock ?? 10),
            goods_weight: Number(inheritFrom?.goods_weight ?? formData.value.weight ?? 100),
            goods_w: Number(inheritFrom?.goods_w ?? formData.value.default_w ?? 100),
            goods_d: Number(inheritFrom?.goods_d ?? formData.value.default_d ?? 100),
            goods_h: Number(inheritFrom?.goods_h ?? formData.value.default_h ?? 100),
            sort: idx,
        }
    }

    const cartesianProduct = (arrays: string[][]): string[][] => {
        if (arrays.length === 0) return [[]]
        return arrays.reduce<string[][]>(
            (acc, curr) => acc.flatMap(prefix => curr.map(item => [...prefix, item])),
            [[]]
        )
    }

    const buildAttrsKey = (specAttrs: Record<string, string>, attrNames: string[]): string => {
        return attrNames.map(n => `${n}=${(specAttrs?.[n] || '').trim()}`).join('\u0001')
    }

    const syncSkuRowsFromVariants = () => {
        const activeGroups = variantAttributes.value.filter(g => g.name.trim() && g.values.length > 0)
        if (activeGroups.length === 0) {
            const firstRow = skuRows.value[0]
            if (firstRow) {
                firstRow.spec_attrs = {}
                firstRow.sort = 1
                skuRows.value = [firstRow]
            } else {
                skuRows.value = [createDefaultSkuRow({}, 1)]
            }
            return
        }

        const attrNames = activeGroups.map(g => g.name.trim())
        const combos = cartesianProduct(activeGroups.map(g => g.values))

        const existingMap = new Map<string, EditableSkuRow>()
        for (const row of skuRows.value) {
            existingMap.set(buildAttrsKey(row.spec_attrs || {}, attrNames), row)
        }

        const findPartialMatch = (targetAttrs: Record<string, string>): EditableSkuRow | undefined => {
            if (skuRows.value.length === 1 && Object.keys(skuRows.value[0].spec_attrs || {}).length === 0) {
                return skuRows.value[0]
            }
            return skuRows.value.find(row => {
                const rowKeys = Object.keys(row.spec_attrs || {}).filter(k => row.spec_attrs[k])
                if (rowKeys.length === 0) return false
                return rowKeys.every(k => targetAttrs[k] === row.spec_attrs[k])
            })
        }

        const usedCodes = new Set<string>()
        for (const row of skuRows.value) {
            const c = (row.sku_code || '').trim()
            if (c) usedCodes.add(c)
        }

        const nextRows: EditableSkuRow[] = []
        combos.forEach((vals, idx) => {
            const specAttrs: Record<string, string> = {}
            attrNames.forEach((name, i) => {
                specAttrs[name] = vals[i]
            })
            const key = buildAttrsKey(specAttrs, attrNames)
            const exist = existingMap.get(key)
            if (exist) {
                exist.spec_attrs = specAttrs
                exist.sort = idx + 1
                if (!Array.isArray(exist.sku_images)) {
                    exist.sku_images = exist.sku_image ? [exist.sku_image] : []
                }
                nextRows.push(exist)
            } else {
                const partial = findPartialMatch(specAttrs)
                nextRows.push(createDefaultSkuRow(specAttrs, idx + 1, partial, usedCodes))
            }
        })
        skuRows.value = nextRows
    }

    // VariantGenerator 事件响应
    const handleAddVariantAttr = (name: string) => {
        variantAttributes.value.push({
            id: nextAttrUid++,
            name,
            prevName: name,
            values: [],
        })
    }

    const handleRenameVariantAttr = (_gIdx: number, oldName: string, newName: string) => {
        for (const row of skuRows.value) {
            if (row.spec_attrs && oldName in row.spec_attrs) {
                const val = row.spec_attrs[oldName]
                delete row.spec_attrs[oldName]
                row.spec_attrs[newName] = val
            }
        }
    }

    const handleRemoveVariantAttr = (gIdx: number) => {
        const removed = variantAttributes.value.splice(gIdx, 1)[0]
        if (removed) {
            for (const row of skuRows.value) {
                if (row.spec_attrs && removed.name in row.spec_attrs) {
                    delete row.spec_attrs[removed.name]
                }
            }
            syncSkuRowsFromVariants()
            ElMessage.success(`已移除属性【${removed.name}】`)
        }
    }

    const handleAddVariantValues = (gIdx: number, values: string[]) => {
        const group = variantAttributes.value[gIdx]
        if (!group) return
        let added = false
        for (const v of values) {
            if (!group.values.includes(v)) {
                group.values.push(v)
                added = true
            }
        }
        if (added) {
            syncSkuRowsFromVariants()
        }
    }

    const handleRemoveVariantValue = (gIdx: number, value: string) => {
        const group = variantAttributes.value[gIdx]
        if (!group) return
        group.values = group.values.filter(v => v !== value)
        syncSkuRowsFromVariants()
    }

    // SkuMatrixTable 事件响应
    const autoGenerateSkuCodes = () => {
        if (skuRows.value.length === 0) {
            ElMessage.warning('当前没有可生成编码的 SKU 行')
            return
        }
        const currentCodes = skuRows.value
            .map(r => (r.sku_code || '').trim())
            .filter(Boolean)
        isSkuGenVisible.value = true
        nextTick(() => {
            skuGenDialogRef.value?.handleOpen({
                defaultPrefix: (formData.value.spu || '').trim(),
                count: skuRows.value.length,
                excludeCodes: currentCodes,
            })
        })
    }

    const handleSkuCodesGenerated = (skuCodes: string[]) => {
        skuRows.value.forEach((row, index) => {
            if (skuCodes[index]) {
                row.sku_code = skuCodes[index]
            }
        })
    }

    const addBlankSkuRow = () => {
        const nextIdx = skuRows.value.length + 1
        const blankAttrs: Record<string, string> = {}
        for (const name of activeTableAttrNames.value) {
            blankAttrs[name] = ''
        }
        skuRows.value.push(createDefaultSkuRow(blankAttrs, nextIdx))
    }

    const removeSkuRow = (globalIdx: number) => {
        if (skuRows.value.length <= 1) return
        skuRows.value.splice(globalIdx, 1)
    }

    // 初始化与回显
    const loadOptions = async () => {
        const res = await crawlApi.options()
        if (res.code == 2000 && res.data) {
            goodsUnitList.value = res.data.goods_unit_list || []
            goodsClassList.value = res.data.goods_class_list || []
            goodsColorList.value = res.data.goods_color_list || []
            goodsBrandList.value = res.data.goods_brand_list || []
            goodsShapeList.value = res.data.goods_shape_list || []
            goodsSpecsList.value = res.data.goods_specs_list || []
            goodsOriginList.value = res.data.goods_origin_list || []
            supplierList.value = res.data.supplier_list || []
        }
    }

    const updateCurrentTabTitle = (title: string) => {
        const tab = tabsStore.tabsList.find(t => t.path === route.path)
        if (tab) {
            tab.title = title
        }
    }

    const hydrateEditorFromProduct = (product: CrawlProduct) => {
        const cloned = deepClone(product)
        const images = Array.isArray(cloned.extra_images)
            ? cloned.extra_images.filter(Boolean)
            : (cloned.main_image ? [cloned.main_image] : [])
        const mainImg = cloned.main_image && images.includes(cloned.main_image)
            ? cloned.main_image
            : (images[0] || '')
        cloned.extra_images = mainImg ? [mainImg, ...images.filter(u => u !== mainImg)] : images
        cloned.main_image = mainImg
        if (!Array.isArray(cloned.custom_attributes)) {
            cloned.custom_attributes = []
        }

        formData.value = cloned

        if (cloned.spu) {
            updateCurrentTabTitle(`编辑: ${cloned.spu}`)
        }

        const rawSkus = Array.isArray(cloned.sku_list) ? deepClone(cloned.sku_list) : []
        const editableSkus: EditableSkuRow[] = rawSkus.map(s => {
            const specAttrs =
                s.spec_attrs && typeof s.spec_attrs === 'object' && !Array.isArray(s.spec_attrs)
                    ? { ...s.spec_attrs }
                    : {}
            let imgs = Array.isArray(s.sku_images) ? [...s.sku_images] : []
            if (imgs.length === 0 && s.sku_image && s.sku_image !== cloned.main_image) {
                imgs = [s.sku_image]
            }
            return {
                ...s,
                _uid: nextSkuUid++,
                spec_attrs: specAttrs,
                sku_images: imgs,
                sku_image: imgs[0] || s.sku_image || cloned.main_image || '',
            }
        })
        skuRows.value = editableSkus.length > 0 ? editableSkus : [createDefaultSkuRow({}, 1)]

        const dimMap = new Map<string, string[]>()
        const savedDefs = Array.isArray(cloned.spec_definitions) ? cloned.spec_definitions : []
        for (const def of savedDefs) {
            const name = (def?.name || '').trim()
            if (!name) continue
            const vals = Array.isArray(def.values)
                ? def.values.map(v => String(v || '').trim()).filter(Boolean)
                : []
            if (!dimMap.has(name)) dimMap.set(name, [])
            const list = dimMap.get(name)!
            for (const v of vals) {
                if (!list.includes(v)) list.push(v)
            }
        }
        for (const s of editableSkus) {
            for (const [k, rawV] of Object.entries(s.spec_attrs || {})) {
                const name = k.trim()
                const val = String(rawV || '').trim()
                if (!name || !val) continue
                if (!dimMap.has(name)) dimMap.set(name, [])
                const list = dimMap.get(name)!
                if (!list.includes(val)) list.push(val)
            }
        }

        variantAttributes.value = Array.from(dimMap.entries()).map(([name, values]) => ({
            id: nextAttrUid++,
            name,
            prevName: name,
            values,
        }))
    }

    const goBackToList = (saved = false) => {
        const currentPath = route.path
        if (saved) {
            window.dispatchEvent(new CustomEvent('crawl-product-saved'))
        }
        router.push('/crawlProduct').then(() => {
            if (tabsStore.tabsList.length > 1) {
                tabsStore.removeTab(currentPath)
            }
        })
    }

    const submit = (claimImmediately = false) => {
        dialogForm.value?.validate(async (valid: boolean) => {
            if (!valid) {
                scrollToSection('sec-basic')
                return
            }

            // 前端前置校验：当前商品内 SKU 编码不能重复
            const seenCodes = new Set<string>()
            for (const row of skuRows.value) {
                const code = (row.sku_code || '').trim()
                if (!code) continue
                if (seenCodes.has(code)) {
                    ElMessage.warning(`SKU 编码不能重复：${code}，请修改或点击「一键生成」重新生成`)
                    scrollToSection('sec-skus')
                    return
                }
                seenCodes.add(code)
            }

            isSaving.value = true
            try {
                const cleanedSkus = skuRows.value.map((row, idx) => {
                    const { _uid, ...rest } = row
                    const imgs = Array.isArray(rest.sku_images) ? rest.sku_images.filter(Boolean) : []
                    const cleanedAttrs: Record<string, string> = {}
                    for (const [k, v] of Object.entries(rest.spec_attrs || {})) {
                        const ks = k.trim()
                        const vs = String(v || '').trim()
                        if (ks && vs) cleanedAttrs[ks] = vs
                    }
                    return {
                        ...rest,
                        spec_attrs: cleanedAttrs,
                        sku_images: imgs,
                        sku_image: imgs[0] || rest.sku_image || formData.value.main_image || '',
                        sort: idx + 1,
                    }
                })

                const payload: Partial<CrawlProduct> = {
                    ...formData.value,
                    goods_suppliers: formData.value.supplier_name ? [formData.value.supplier_name] : [],
                    spec_definitions: variantAttributes.value
                        .filter(attr => attr.name.trim())
                        .map(attr => ({
                            name: attr.name.trim(),
                            values: [...attr.values],
                        })),
                    skus: cleanedSkus,
                }
                const apiObj = isEditMode.value ? crawlApi.edit : crawlApi.add
                const res = await apiObj(payload)
                if (res.code == 2000 && res.data) {
                    if (claimImmediately) {
                        const claimRes = await crawlApi.claim({ ids: [res.data.id] })
                        if (claimRes.code == 2000) {
                            ElMessage.success(claimRes.msg || '保存并认领入库成功')
                        } else {
                            ElMessage.warning(claimRes.msg || '保存成功，但认领入库失败')
                        }
                    } else {
                        ElMessage.success('保存成功')
                    }
                    goBackToList(true)
                } else {
                    ElMessageBox.alert(res.msg || '保存失败', '提示', { type: 'error' })
                }
            } finally {
                isSaving.value = false
            }
        })
    }

    onMounted(async () => {
        loadingDetail.value = true
        try {
            // 并行拉取字典与详情，减少首屏等待时间
            if (isEditMode.value) {
                const [, detailRes] = await Promise.all([
                    loadOptions(),
                    crawlApi.detail({ id: productId.value }),
                ])
                if (detailRes.code == 2000 && detailRes.data) {
                    hydrateEditorFromProduct(detailRes.data)
                } else {
                    ElMessage.error(detailRes.msg || '加载采集商品详情失败')
                }
            } else {
                await loadOptions()
                formData.value = defaultForm()
                variantAttributes.value = []
                skuRows.value = [createDefaultSkuRow({}, 1)]
            }
        } finally {
            loadingDetail.value = false
        }
    })
</script>

<style scoped lang="scss">
    .crawl-edit-page {
        display: flex;
        flex-direction: column;
        height: 100%;
        padding: 10px 12px 12px;
        box-sizing: border-box;
        background: var(--el-bg-color-page);
        overflow: hidden;
    }
    .edit-topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        padding: 10px 16px;
        margin-bottom: 12px;
        background: var(--el-bg-color);
        border: 1px solid var(--el-border-color-lighter);
        border-radius: 8px;
        flex-shrink: 0;
        flex-wrap: wrap;
    }
    .topbar-left {
        display: flex;
        align-items: center;
        gap: 10px;
        flex-wrap: wrap;
    }
    .topbar-title {
        font-size: 15px;
        font-weight: 600;
        color: var(--el-text-color-primary);
    }
    .topbar-right {
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .dxm-editor-layout {
        display: flex;
        gap: 14px;
        align-items: flex-start;
        flex: 1;
        min-height: 0;
    }
    .dxm-main-scroll {
        flex: 1;
        min-width: 0;
        height: 100%;
        overflow-y: auto;
        padding-right: 4px;
    }
    .dxm-anchor-nav {
        width: 136px;
        flex-shrink: 0;
        background: var(--el-bg-color);
        border: 1px solid var(--el-border-color-lighter);
        border-radius: 8px;
        padding: 10px 8px;
    }
    .anchor-title {
        font-size: 12px;
        font-weight: 600;
        color: var(--el-text-color-secondary);
        padding: 0 6px 8px;
        border-bottom: 1px solid var(--el-border-color-lighter);
        margin-bottom: 6px;
    }
    .anchor-item {
        padding: 7px 8px;
        font-size: 12px;
        color: var(--el-text-color-regular);
        border-radius: 5px;
        cursor: pointer;
        transition: background-color 0.15s, color 0.15s;

        &:hover {
            background: var(--el-color-primary-light-9);
            color: var(--el-color-primary);
        }
    }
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

    /* 自定义属性表 */
    .custom-attr-panel {
        margin-top: 4px;
        padding: 10px 12px;
        background: var(--el-fill-color-blank);
        border: 1px dashed var(--el-border-color);
        border-radius: 6px;
    }
    .attr-panel-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 8px;
    }
    .attr-label {
        font-size: 12px;
        font-weight: 500;
        color: var(--el-text-color-regular);
    }
    .attr-grid {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 8px 16px;
    }
    .attr-item-row {
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .attr-colon {
        color: var(--el-text-color-secondary);
    }

    /* 产品轮播图画廊 */
    .goods-image-list {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        align-items: flex-start;
    }
    .goods-image-card {
        position: relative;
        width: 104px;
        border: 1px solid var(--el-border-color);
        border-radius: 6px;
        overflow: hidden;
        background: var(--el-fill-color-blank);

        &.is-main {
            border-color: var(--el-color-primary);
            box-shadow: 0 0 0 1px var(--el-color-primary-light-5);
        }
    }
    .goods-image-thumb-wrap {
        position: relative;
        width: 104px;
        height: 104px;
        cursor: zoom-in;
    }
    .goods-image-thumb {
        width: 104px;
        height: 104px;
        object-fit: cover;
        display: block;
    }
    .goods-main-badge {
        position: absolute;
        top: 4px;
        left: 4px;
        padding: 1px 6px;
        font-size: 11px;
        color: #fff;
        background: var(--el-color-primary);
        border-radius: 4px;
    }
    .goods-image-actions {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 3px 6px;
        background: var(--el-fill-color-light);
        border-top: 1px solid var(--el-border-color-lighter);
    }
    .goods-main-label {
        font-size: 12px;
        color: var(--el-color-primary);
    }
    .goods-upload-trigger {
        width: 104px;
        height: 104px;
        border: 1px dashed var(--el-border-color);
        border-radius: 6px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 6px;
        color: var(--el-text-color-secondary);
        font-size: 12px;
        cursor: pointer;

        &:hover {
            border-color: var(--el-color-primary);
            color: var(--el-color-primary);
        }
    }
    .goods-image-tip {
        margin-top: 8px;
        font-size: 12px;
        color: var(--el-text-color-secondary);
    }

    /* 图文详情富文本容器 */
    .desc-editor-box {
        width: 100%;
    }
    .desc-editor-toolbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 8px;
        gap: 8px;
        flex-wrap: wrap;
    }

    /* 详情长图条 */
    .detail-images-strip {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
    }
    .detail-img-item {
        width: 84px;
        height: 84px;
        border: 1px solid var(--el-border-color);
        border-radius: 4px;
        overflow: hidden;
        cursor: zoom-in;
    }
    .detail-thumb {
        width: 84px;
        height: 84px;
        object-fit: cover;
        display: block;
    }
</style>
