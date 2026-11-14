<template>
    <ly-dialog :title="titleMap[mode]" v-model="visible" width="760px" destroy-on-close @closed="emits('closed')">
        <el-form :model="formData" :rules="rules" :disabled="mode === 'detail'" ref="dialogForm" label-width="125px">
            <el-row :gutter="16">
                <el-col :span="12">
                    <el-form-item label="商品编码" prop="goods_code">
                        <el-input v-model.trim="formData.goods_code" placeholder="请输入商品编码" clearable />
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="SPU" prop="spu">
                        <el-input v-model.trim="formData.spu" placeholder="请输入商品SPU" clearable />
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="条形码" prop="goods_barcode">
                        <el-input v-model.trim="formData.goods_barcode" placeholder="请输入商品条形码" clearable />
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="商品描述" prop="goods_desc">
                        <el-input v-model.trim="formData.goods_desc" placeholder="请输入商品描述" clearable />
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="供应商" prop="goods_suppliers">
                        <el-select
                            v-model="formData.goods_suppliers"
                            multiple
                            collapse-tags
                            collapse-tags-tooltip
                            :max-collapse-tags="2"
                            placeholder="请选择供应商（可多选）"
                            filterable
                            clearable
                            style="width: 100%"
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
                <el-col :span="12">
                    <el-form-item label="商品单位" prop="goods_unit">
                        <el-select v-model="formData.goods_unit" placeholder="请选择商品单位" filterable clearable style="width: 100%">
                            <el-option
                                v-for="item in goodsUnitList"
                                :key="item.id"
                                :label="item.goods_unit"
                                :value="item.goods_unit"
                            />
                        </el-select>
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="商品类别" prop="goods_class">
                        <el-tree-select
                            v-model="formData.goods_class"
                            node-key="goods_class"
                            :data="goodsClassTree"
                            default-expand-all
                            check-strictly
                            filterable
                            clearable
                            :render-after-expand="false"
                            :props="{ label: 'goods_class', value: 'goods_class', children: 'children' }"
                            placeholder="请选择商品类别"
                            style="width: 100%"
                        />
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="商品品牌" prop="goods_brand">
                        <el-select v-model="formData.goods_brand" placeholder="请选择商品品牌" filterable clearable style="width: 100%">
                            <el-option
                                v-for="item in goodsBrandList"
                                :key="item.id"
                                :label="item.goods_brand"
                                :value="item.goods_brand"
                            />
                        </el-select>
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="商品颜色" prop="goods_color">
                        <el-select
                            v-model="formData.goods_color"
                            placeholder="请选择或直接输入商品颜色"
                            filterable
                            allow-create
                            default-first-option
                            clearable
                            style="width: 100%"
                            @blur="(e: FocusEvent) => { const val = (e.target as HTMLInputElement | null)?.value?.trim(); if (val) formData.goods_color = val }"
                        >
                            <el-option
                                v-for="item in goodsColorList"
                                :key="item.id"
                                :label="item.goods_color"
                                :value="item.goods_color"
                            />
                        </el-select>
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="商品形状" prop="goods_shape">
                        <el-select
                            v-model="formData.goods_shape"
                            placeholder="请选择或直接输入商品形状"
                            filterable
                            allow-create
                            default-first-option
                            clearable
                            style="width: 100%"
                            @blur="(e: FocusEvent) => { const val = (e.target as HTMLInputElement | null)?.value?.trim(); if (val) formData.goods_shape = val }"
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
                <el-col :span="12">
                    <el-form-item label="商品规格" prop="goods_specs">
                        <el-select v-model="formData.goods_specs" placeholder="请选择商品规格" filterable clearable style="width: 100%">
                            <el-option
                                v-for="item in goodsSpecsList"
                                :key="item.id"
                                :label="item.goods_specs"
                                :value="item.goods_specs"
                            />
                        </el-select>
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="商品产地" prop="goods_origin">
                        <el-select v-model="formData.goods_origin" placeholder="请选择商品产地" filterable clearable style="width: 100%">
                            <el-option
                                v-for="item in goodsOriginList"
                                :key="item.id"
                                :label="item.goods_origin"
                                :value="item.goods_origin"
                            />
                        </el-select>
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="商品重量(g)" prop="goods_weight">
                        <el-input-number v-model="formData.goods_weight" :min="0" :precision="2" :step="10" style="width: 100%" />
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="安全库存" prop="safety_stock">
                        <el-input-number v-model="formData.safety_stock" :min="0" :precision="0" :step="1" style="width: 100%" />
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="商品长度(mm)" prop="goods_w">
                        <el-input-number v-model="formData.goods_w" :min="0" :precision="2" :step="10" style="width: 100%" />
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="商品宽度(mm)" prop="goods_d">
                        <el-input-number v-model="formData.goods_d" :min="0" :precision="2" :step="10" style="width: 100%" />
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="商品高度(mm)" prop="goods_h">
                        <el-input-number v-model="formData.goods_h" :min="0" :precision="2" :step="10" style="width: 100%" />
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="最小单位体积(m³)">
                        <el-input :model-value="calcUnitVolume" disabled />
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="商品成本" prop="goods_cost">
                        <el-input-number v-model="formData.goods_cost" :min="0" :precision="2" :step="1" style="width: 100%" />
                    </el-form-item>
                </el-col>
                <el-col :span="12">
                    <el-form-item label="商品价格" prop="goods_price">
                        <el-input-number v-model="formData.goods_price" :min="0" :precision="2" :step="1" style="width: 100%" />
                    </el-form-item>
                </el-col>
                <el-col :span="24">
                    <el-form-item label="商品图片" prop="goods_images">
                        <div class="goods-image-manager">
                            <div class="goods-image-list">
                                <div
                                    v-for="(imgUrl, idx) in formData.goods_images || []"
                                    :key="imgUrl"
                                    class="goods-image-card"
                                    :class="{ 'is-main': isMainImage(imgUrl, idx) }"
                                >
                                    <ly-image
                                        :src="imgUrl"
                                        :preview-src-list="formData.goods_images || []"
                                        :initial-index="idx"
                                        fit="cover"
                                        preview-teleported
                                        hide-on-click-modal
                                        class="goods-image-thumb"
                                    />
                                    <span v-if="isMainImage(imgUrl, idx)" class="goods-main-badge">主图</span>
                                    <div v-if="mode !== 'detail'" class="goods-image-actions">
                                        <el-button
                                            v-if="!isMainImage(imgUrl, idx)"
                                            type="primary"
                                            link
                                            size="small"
                                            @click="setMainImage(imgUrl)"
                                        >
                                            设为主图
                                        </el-button>
                                        <span v-else class="goods-main-label">当前主图</span>
                                        <el-button
                                            type="danger"
                                            link
                                            size="small"
                                            @click="removeImage(idx)"
                                        >
                                            删除
                                        </el-button>
                                    </div>
                                </div>
                                <el-upload
                                    v-if="mode !== 'detail'"
                                    class="goods-image-uploader"
                                    :show-file-list="false"
                                    multiple
                                    accept="image/jpeg,image/png,image/gif,image/bmp"
                                    :before-upload="beforeImageUpload"
                                    :http-request="handleImageUpload"
                                >
                                    <div class="goods-upload-trigger" v-loading="uploadingImages">
                                        <el-icon :size="22"><Plus /></el-icon>
                                        <span>上传图片</span>
                                    </div>
                                </el-upload>
                                <div
                                    v-if="mode !== 'detail'"
                                    class="goods-upload-trigger"
                                    @click="openImageGallery"
                                >
                                    <el-icon :size="22"><Picture /></el-icon>
                                    <span>图册选择</span>
                                </div>
                            </div>
                            <div class="goods-image-tip">
                                支持多张图片上传（jpg/png/gif/bmp，单张不超过10MB），默认第一张为主图，可手动指定主图。
                            </div>
                        </div>
                    </el-form-item>
                </el-col>
            </el-row>
        </el-form>
        <template #footer>
            <el-button @click="visible = false">取 消</el-button>
            <el-button v-if="mode !== 'detail'" type="primary" :loading="isSaving" @click="submit()">保 存</el-button>
        </template>
    </ly-dialog>
    <imageGalleryDialog
        ref="galleryDialogRef"
        v-if="isGalleryVisible"
        @confirm="handleGalleryConfirm"
        @closed="isGalleryVisible = false"
    />
</template>

<script setup lang="ts">
    import { ref, computed, nextTick } from 'vue'
    import lyDialog from "@/components/dialog/dialog.vue"
    import imageGalleryDialog from './imageGalleryDialog.vue'
    import Api from '@/api/api'
    import { deepClone } from "@/utils/util"
    import { ElMessage, ElMessageBox } from 'element-plus'
    import { Picture, Plus } from '@element-plus/icons-vue'
    import type { FormInstance, FormItemRule, FormRules, UploadRawFile, UploadRequestOptions } from 'element-plus'
    import XEUtils from 'xe-utils'
    import { createCrudConfig } from '../crud'
    import type { Goods, GoodsClassOption } from '../api'
    import type { Id } from '@/types/api'
    import type { DialogMode } from '@/types/crud'

    const emits = defineEmits<{
        refreshData: []
        closed: []
    }>()

    const crudOptions = ref(createCrudConfig().crudOptions)
    const mode = ref<DialogMode>('add')
    const titleMap: Record<DialogMode, string> = {
        add: '新增商品',
        edit: '编辑商品',
        detail: '商品详情'
    }
    const visible = ref(false)
    const isSaving = ref(false)
    const uploadingImages = ref(false)
    const isGalleryVisible = ref(false)
    const galleryDialogRef = ref<InstanceType<typeof imageGalleryDialog> | null>(null)
    const dialogForm = ref<FormInstance | null>(null)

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

    const formData = ref<Partial<Goods>>({
        goods_code: '',
        spu: '',
        goods_desc: '',
        goods_supplier: '',
        goods_suppliers: [],
        goods_weight: 0,
        goods_w: 0,
        goods_d: 0,
        goods_h: 0,
        goods_unit: '',
        goods_class: '',
        goods_brand: '',
        goods_color: '',
        goods_shape: '',
        goods_specs: '',
        goods_origin: '',
        safety_stock: 0,
        goods_cost: 0,
        goods_price: 0,
        goods_barcode: '',
        goods_image: '',
        goods_images: []
    })

    const isMainImage = (url: string, idx: number) => {
        if (formData.value.goods_image) {
            return formData.value.goods_image === url
        }
        return idx === 0
    }

    const setMainImage = (url: string) => {
        const list = [...(formData.value.goods_images || [])].filter(item => item !== url)
        formData.value.goods_images = [url, ...list]
        formData.value.goods_image = url
    }

    const openImageGallery = () => {
        isGalleryVisible.value = true
        nextTick(() => {
            galleryDialogRef.value?.handleOpen(formData.value.goods_images || [], formData.value.goods_image || '')
        })
    }

    const handleGalleryConfirm = (selectedUrls: string[]) => {
        if (!selectedUrls.length) {
            formData.value.goods_images = []
            formData.value.goods_image = ''
            return
        }
        const currentMain = formData.value.goods_image
        if (currentMain && selectedUrls.includes(currentMain)) {
            formData.value.goods_images = [currentMain, ...selectedUrls.filter(u => u !== currentMain)]
            formData.value.goods_image = currentMain
        } else {
            formData.value.goods_images = [...selectedUrls]
            formData.value.goods_image = selectedUrls[0]
        }
    }

    const removeImage = (idx: number) => {
        const list = [...(formData.value.goods_images || [])]
        const [removed] = list.splice(idx, 1)
        formData.value.goods_images = list
        if (!list.length) {
            formData.value.goods_image = ''
        } else if (!formData.value.goods_image || formData.value.goods_image === removed || !list.includes(formData.value.goods_image)) {
            formData.value.goods_image = list[0]
        }
    }

    const beforeImageUpload = (rawFile: UploadRawFile) => {
        const allowedTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/bmp']
        if (!allowedTypes.includes(rawFile.type)) {
            ElMessage.error('仅支持 jpg、png、gif、bmp 格式的图片')
            return false
        }
        if (rawFile.size / 1024 / 1024 > 10) {
            ElMessage.error('单张图片大小不能超过 10MB')
            return false
        }
        return true
    }

    const handleImageUpload = async (options: UploadRequestOptions) => {
        uploadingImages.value = true
        try {
            const res = await Api.apiSysImgUpload<{ data?: string[] } | string[]>({ file: options.file })
            const uploadedUrls = Array.isArray(res.data) ? res.data : (res.data?.data || [])
            if (res.code == 2000 && Array.isArray(uploadedUrls) && uploadedUrls.length > 0) {
                const current = [...(formData.value.goods_images || [])]
                for (const url of uploadedUrls) {
                    if (url && !current.includes(url)) {
                        current.push(url)
                    }
                }
                formData.value.goods_images = current
                if (!formData.value.goods_image && current.length > 0) {
                    formData.value.goods_image = current[0]
                }
            } else {
                ElMessage.error(res.msg || '图片上传失败')
            }
        } catch {
            ElMessage.error('图片上传失败')
        } finally {
            uploadingImages.value = false
        }
    }

    const calcUnitVolume = computed(() => {
        const w = Number(formData.value.goods_w || 0)
        const d = Number(formData.value.goods_d || 0)
        const h = Number(formData.value.goods_h || 0)
        return Number(((w * d * h) / 1000000000).toFixed(8))
    })

    const positiveNumberValidator = (label: string): FormItemRule['validator'] => {
        return (_rule, value, callback) => {
            if (value === null || value === undefined || value === '' || Number(value) <= 0) {
                callback(new Error(`${label}必须大于0`))
            } else {
                callback()
            }
        }
    }

    const rules: FormRules = {
        goods_code: [
            { required: true, message: '请输入商品编码', trigger: 'blur' }
        ],
        goods_suppliers: [
            { type: 'array', required: true, message: '请选择供应商', trigger: 'change' }
        ],
        goods_unit: [
            { required: true, message: '请选择商品单位', trigger: 'change' }
        ],
        goods_class: [
            { required: true, message: '请选择商品类别', trigger: 'change' }
        ],
        goods_brand: [
            { required: true, message: '请选择商品品牌', trigger: 'change' }
        ],
        goods_specs: [
            { required: true, message: '请选择商品规格', trigger: 'change' }
        ],
        goods_origin: [
            { required: true, message: '请选择商品产地', trigger: 'change' }
        ],
        goods_weight: [
            { required: true, validator: positiveNumberValidator('商品重量'), trigger: ['blur', 'change'] }
        ],
        goods_w: [
            { required: true, validator: positiveNumberValidator('商品长度'), trigger: ['blur', 'change'] }
        ],
        goods_d: [
            { required: true, validator: positiveNumberValidator('商品宽度'), trigger: ['blur', 'change'] }
        ],
        goods_h: [
            { required: true, validator: positiveNumberValidator('商品高度'), trigger: ['blur', 'change'] }
        ],
        goods_cost: [
            { required: true, validator: positiveNumberValidator('商品成本'), trigger: ['blur', 'change'] }
        ],
        goods_price: [
            { required: true, validator: positiveNumberValidator('商品价格'), trigger: ['blur', 'change'] }
        ]
    }

    const loadOptions = async () => {
        const res = await crudOptions.value.request.options()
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

    const handleOpen = async (item: Goods | null = null, modeType: DialogMode = 'add') => {
        mode.value = modeType
        visible.value = true
        if (item) {
            const cloned = deepClone(item)
            const images = Array.isArray(cloned.goods_images)
                ? cloned.goods_images.filter((url): url is string => Boolean(url))
                : (cloned.goods_image ? [cloned.goods_image] : [])
            const mainImg = cloned.goods_image && images.includes(cloned.goods_image)
                ? cloned.goods_image
                : (images[0] || '')
            cloned.goods_images = mainImg
                ? [mainImg, ...images.filter(url => url !== mainImg)]
                : images
            cloned.goods_image = mainImg
            cloned.goods_suppliers = Array.isArray(cloned.goods_suppliers) && cloned.goods_suppliers.length
                ? cloned.goods_suppliers
                : (cloned.goods_supplier
                    ? String(cloned.goods_supplier).replace(/，/g, ',').split(',').map(s => s.trim()).filter(Boolean)
                    : [])
            formData.value = cloned
        } else {
            formData.value = {
                goods_code: '',
                spu: '',
                goods_desc: '',
                goods_supplier: '',
                goods_suppliers: [],
                goods_weight: 0,
                goods_w: 0,
                goods_d: 0,
                goods_h: 0,
                goods_unit: '',
                goods_class: '',
                goods_brand: '',
                goods_color: '',
                goods_shape: '',
                goods_specs: '',
                goods_origin: '',
                safety_stock: 0,
                goods_cost: 0,
                goods_price: 0,
                goods_barcode: '',
                goods_image: '',
                goods_images: []
            }
        }
        await loadOptions()
    }

    const submit = () => {
        dialogForm.value?.validate(async (valid: boolean) => {
            if (valid) {
                isSaving.value = true
                const payload = {
                    ...formData.value,
                    goods_supplier: (formData.value.goods_suppliers || []).join(', ')
                }
                const apiObj = mode.value === 'edit' ? crudOptions.value.request.edit : crudOptions.value.request.add
                const res = await apiObj(payload)
                isSaving.value = false
                if (res.code == 2000) {
                    emits('refreshData')
                    visible.value = false
                    ElMessage.success('操作成功')
                } else {
                    ElMessageBox.alert(res.msg, '提示', { type: 'error' })
                }
            }
        })
    }

    defineExpose({
        handleOpen
    })
</script>

<style scoped lang="scss">
    .goods-image-manager {
        width: 100%;
    }
    .goods-image-list {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        align-items: flex-start;
    }
    .goods-image-card {
        position: relative;
        width: 108px;
        border: 1px solid var(--el-border-color);
        border-radius: 6px;
        overflow: hidden;
        background: var(--el-fill-color-blank);
        transition: border-color 0.2s;

        &.is-main {
            border-color: var(--el-color-primary);
            box-shadow: 0 0 0 1px var(--el-color-primary-light-5);
        }
    }
    .goods-image-thumb {
        width: 108px;
        height: 108px;
        display: block;
    }
    .goods-main-badge {
        position: absolute;
        top: 4px;
        left: 4px;
        padding: 1px 6px;
        font-size: 11px;
        line-height: 16px;
        color: #fff;
        background: var(--el-color-primary);
        border-radius: 4px;
        pointer-events: none;
    }
    .goods-image-actions {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 4px 6px;
        border-top: 1px solid var(--el-border-color-lighter);
        background: var(--el-fill-color-light);
    }
    .goods-main-label {
        font-size: 12px;
        color: var(--el-color-primary);
    }
    .goods-upload-trigger {
        width: 108px;
        height: 108px;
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
        transition: border-color 0.2s, color 0.2s;

        &:hover {
            border-color: var(--el-color-primary);
            color: var(--el-color-primary);
        }
    }
    .goods-image-tip {
        margin-top: 6px;
        font-size: 12px;
        line-height: 1.4;
        color: var(--el-text-color-secondary);
    }
</style>
