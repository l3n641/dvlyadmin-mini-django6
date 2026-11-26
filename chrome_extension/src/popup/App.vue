<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { checkUrlExists, downloadAndUploadImage, fetchCategories } from '@/shared/api'
import { requestPageCollect, submitViaBackground } from '@/shared/messages'
import { findPlatformByHost, PLATFORMS } from '@/shared/platforms'
import { getLocal, setLocal } from '@/shared/storage'
import { normalizeHtmlImageUrls, normalizeImageUrl } from '@/shared/url'
import type {
  CategoryNode,
  CollectedProduct,
  PlatformKey,
  ProductData,
  ProductPayload,
} from '@/shared/types'
import CategoryCascader from './components/CategoryCascader.vue'

// 账号与服务器配置状态
const isConfigured = ref(true)
const serverDomain = ref('')
const currentUser = ref({ name: '', password: '', userId: '' as number | string })

// 页面采集状态
const collecting = ref(false)
const collectStatus = ref<'idle' | 'success' | 'error'>('idle')
const collectMessage = ref('正在采集当前页面数据...')
const currentTabId = ref<number | null>(null)
const currentTabUrl = ref('')
const detectedPlatform = ref<PlatformKey | null>(null)
const collectedData = ref<ProductData | null>(null)

// 基础下拉选项数据
const categories = ref<CategoryNode[]>([])

// 表单数据
const form = reactive({
  category_id: '' as number | string,
  strip_url_params: false,
  upload_images: true,
})

// 根据 checkbox 状态计算最终上报的 URL
const effectiveUrl = computed(() => {
  const raw = currentTabUrl.value
  if (!raw) return ''
  if (!form.strip_url_params) return raw
  try {
    const u = new URL(raw)
    return `${u.origin}${u.pathname}`
  } catch {
    return raw.split('?')[0].split('#')[0]
  }
})

// 提交状态
const submitting = ref(false)
const submitProgress = ref('')
const submitResult = ref<{ ok: boolean; message: string } | null>(null)
// 已上传图片缓存（原始 URL -> 服务器 URL），重试时跳过已成功上传的图片
const uploadedImageCache = new Map<string, string>()

// 链接查重状态
const checkingExists = ref(false)
const alreadyExists = ref(false)
const existsMessage = ref('')
// 本次会话刚刚采集成功的状态（与采集前已存在区分，避免成功后弹出“记录已存在”警告）
const justCollected = ref(false)
let checkExistsSeq = 0

async function checkCurrentUrlExists() {
  const url = effectiveUrl.value
  const domain = serverDomain.value
  const seq = ++checkExistsSeq

  alreadyExists.value = false
  existsMessage.value = ''

  if (!url || !domain || !isConfigured.value) {
    checkingExists.value = false
    return
  }

  checkingExists.value = true
  try {
    const res = await checkUrlExists(domain, url)
    if (seq !== checkExistsSeq) return
    if (res?.exists) {
      alreadyExists.value = true
      existsMessage.value = res.message || '该链接记录已存在，无需重复采集'
    }
  } catch (err) {
    console.warn('查重接口调用失败', err)
  } finally {
    if (seq === checkExistsSeq) {
      checkingExists.value = false
    }
  }
}

watch(effectiveUrl, () => {
  justCollected.value = false
  submitResult.value = null
  checkCurrentUrlExists()
})

// 抓取到的商品预览摘要
const collectedPreview = computed(() => {
  const data = collectedData.value
  if (!data || !data.product) return null
  const product = data.product
  const supplier = data.supplier ?? {}
  const imgs = Array.isArray(product.spuGallery) ? product.spuGallery : []
  const skuCount = Array.isArray(product.skuList) && product.skuList.length > 0 ? product.skuList.length : 1
  return {
    title: String(product.title || '未命名商品'),
    supplierName: String(supplier.name || '未知档口'),
    thumb: product.picture || imgs[0] || '',
    imageCount: imgs.length,
    skuCount,
  }
})

// 打开选项页
function openOptions() {
  chrome.runtime.openOptionsPage()
}

// 加载基础配置与后端数据
async function init() {
  const store = await getLocal([
    'domain',
    'name',
    'password',
    'user_id',
    'category_id',
    'strip_url_params',
    'upload_images',
  ])

  if (!store.domain || !store.name || !store.password || !store.user_id) {
    isConfigured.value = false
    collectStatus.value = 'error'
    collectMessage.value = '请先前往系统配置页登录并绑定服务器'
    return
  }

  serverDomain.value = store.domain
  currentUser.value = {
    name: store.name,
    password: store.password,
    userId: store.user_id,
  }

  // 恢复保存的偏好设置
  if (store.category_id) form.category_id = store.category_id
  if (typeof store.strip_url_params === 'boolean') form.strip_url_params = store.strip_url_params
  if (typeof store.upload_images === 'boolean') form.upload_images = store.upload_images

  // 异步加载后台分类
  loadRemoteData()

  // 触发页面采集
  triggerPageCollect()
}

async function loadRemoteData() {
  const domain = serverDomain.value
  try {
    const cats = await fetchCategories(domain).catch((e) => {
      console.warn('获取分类失败', e)
      return []
    })
    categories.value = cats || []
  } catch (err) {
    console.error('加载远程配置失败', err)
  }
}

// 采集当前页面
async function triggerPageCollect() {
  collecting.value = true
  collectStatus.value = 'idle'
  collectMessage.value = '正在采集当前页面数据...'
  submitResult.value = null
  justCollected.value = false
  collectedData.value = null
  detectedPlatform.value = null

  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true })
    if (!tab?.id || !tab.url) {
      collectStatus.value = 'error'
      collectMessage.value = '未能获取当前标签页信息'
      return
    }

    currentTabId.value = tab.id
    currentTabUrl.value = tab.url

    const urlObj = new URL(tab.url)
    const platform = findPlatformByHost(urlObj.host)
    if (!platform) {
      collectStatus.value = 'error'
      collectMessage.value = `当前页面 (${urlObj.host}) 暂不支持采集（仅支持 1688 和义乌购）`
      return
    }

    detectedPlatform.value = platform

    // 向页面发送采集请求
    const res = await requestPageCollect(tab.id)
    if (res.ok) {
      collectedData.value = {
        ...res.data,
        product: normalizeProductImages(res.data.product, tab.url),
      }
      collectStatus.value = 'success'
      collectMessage.value = '收集产品数据成功'
      checkCurrentUrlExists()
    } else {
      collectStatus.value = 'error'
      collectMessage.value = res.error || '采集数据失败'
    }
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err)
    collectStatus.value = 'error'
    collectMessage.value = `采集异常: ${msg}`
  } finally {
    collecting.value = false
  }
}

/**
 * 规范化商品中所有图片链接，把不带域名的相对路径（如 /xxx/1.jpg）绑定到当前页面域名，
 * 并统一每条 SKU 的字段结构。
 */
function normalizeProductImages(product: CollectedProduct, baseUrl: string): CollectedProduct {
  return {
    ...product,
    description: product.description
      ? normalizeHtmlImageUrls(product.description, baseUrl)
      : product.description,
    picture: product.picture ? normalizeImageUrl(product.picture, baseUrl) : '',
    spuGallery: Array.isArray(product.spuGallery)
      ? product.spuGallery.map((u) => normalizeImageUrl(u, baseUrl)).filter(Boolean)
      : [],
    skuList: Array.isArray(product.skuList)
      ? product.skuList.map((sku) => {
          const rawAttrs = Array.isArray(sku.attributes) ? sku.attributes : []
          const legacyAttrPic = rawAttrs.find(
            (attr) => (attr as { picture?: string | null }).picture,
          ) as { picture?: string | null } | undefined
          const rawPic = sku.picture || legacyAttrPic?.picture || ''
          return {
            attributes: rawAttrs.map(({ key, value }) => ({ key, value })),
            picture: rawPic ? normalizeImageUrl(rawPic, baseUrl) : '',
            price: sku.price ?? '',
            goods_w: sku.goods_w ?? '',
            goods_d: sku.goods_d ?? '',
            goods_h: sku.goods_h ?? '',
            goods_weight: sku.goods_weight ?? '',
          }
        })
      : [],
  }
}

/**
 * 收集商品中的所有外链图片，通过浏览器下载并上传到服务器，替换为服务器链接。
 * - 已经上传成功的图片会缓存到 uploadedImageCache，重新点击采集时不再重复上传；
 * - 若有任意图片下载或上传失败，立即抛出错误中断流程，不提交商品数据。
 */
async function uploadProductImages(product: CollectedProduct): Promise<CollectedProduct> {
  const urlSet = new Set<string>()
  const addUrl = (u?: string | null) => {
    if (u && /^https?:\/\//i.test(u.trim())) {
      urlSet.add(u.trim())
    }
  }

  addUrl(product.picture)
  if (Array.isArray(product.spuGallery)) {
    product.spuGallery.forEach(addUrl)
  }
  if (Array.isArray(product.skuList)) {
    for (const sku of product.skuList) {
      addUrl(sku.picture)
    }
  }

  const urls = Array.from(urlSet)
  if (urls.length === 0) return product

  const domain = serverDomain.value
  const credentials = {
    user: currentUser.value.name,
    password: currentUser.value.password,
  }

  const pendingUrls = urls.filter((u) => !uploadedImageCache.has(u))
  const total = urls.length
  let completed = total - pendingUrls.length
  const failedList: Array<{ url: string; reason: string }> = []

  if (pendingUrls.length > 0) {
    submitProgress.value = `正在上传图片 (${completed}/${total})...`

    const concurrency = 4
    let cursor = 0
    async function worker() {
      while (cursor < pendingUrls.length) {
        const idx = cursor++
        const originalUrl = pendingUrls[idx]
        try {
          const uploadedUrl = await downloadAndUploadImage(domain, originalUrl, credentials)
          uploadedImageCache.set(originalUrl, uploadedUrl)
        } catch (err) {
          const reason = err instanceof Error ? err.message : String(err)
          console.warn(`图片上传失败: ${originalUrl}`, err)
          failedList.push({ url: originalUrl, reason })
        } finally {
          completed++
          submitProgress.value = `正在上传图片 (${completed}/${total})...`
        }
      }
    }

    await Promise.all(Array.from({ length: Math.min(concurrency, pendingUrls.length) }, () => worker()))
  }

  if (failedList.length > 0) {
    const succeededCount = urls.filter((u) => uploadedImageCache.has(u)).length
    const firstReason = failedList[0].reason
    throw new Error(
      `图片上传失败（${failedList.length}/${total} 张失败，已成功 ${succeededCount} 张，重新点击采集将跳过已上传图片）：${firstReason}`,
    )
  }

  const replaceUrl = (u?: string | null) => {
    if (!u) return u
    const key = u.trim()
    return uploadedImageCache.get(key) ?? u
  }

  return {
    ...product,
    picture: replaceUrl(product.picture) ?? '',
    spuGallery: Array.isArray(product.spuGallery)
      ? product.spuGallery.map((u) => replaceUrl(u) ?? u)
      : [],
    skuList: Array.isArray(product.skuList)
      ? product.skuList.map((sku) => ({
          ...sku,
          picture: replaceUrl(sku.picture) ?? '',
        }))
      : [],
  }
}

// 提交采集数据
async function handleSubmit() {
  if (!collectedData.value || !detectedPlatform.value) {
    alert('请先成功采集页面商品数据')
    return
  }
  if (alreadyExists.value || justCollected.value) {
    return
  }

  submitting.value = true
  submitProgress.value = ''
  submitResult.value = null

  try {
    // 采集前再次向后端确认记录是否存在
    const targetUrl = effectiveUrl.value
    try {
      const checkRes = await checkUrlExists(serverDomain.value, targetUrl)
      if (checkRes?.exists) {
        alreadyExists.value = true
        existsMessage.value = checkRes.message || '该链接记录已存在，无需重复采集'
        return
      }
    } catch (err) {
      console.warn('提交前查重失败，继续提交由后端校验', err)
    }

    // 保存用户的偏好设置
    await setLocal({
      category_id: form.category_id,
      strip_url_params: form.strip_url_params,
      upload_images: form.upload_images,
    })

    const platformConfig = PLATFORMS[detectedPlatform.value]
    const apiUrl = `${serverDomain.value}${platformConfig.apiUrl}`

    let finalProduct = normalizeProductImages(collectedData.value.product, currentTabUrl.value)
    if (form.upload_images && finalProduct) {
      finalProduct = await uploadProductImages(finalProduct)
    }

    submitProgress.value = '正在提交并上传...'

    const payload: ProductPayload = {
      ...collectedData.value,
      product: finalProduct,
      url: targetUrl,
      user: currentUser.value.name,
      password: currentUser.value.password,
      spider_url: targetUrl,
      spider_name: detectedPlatform.value,
      supplier_platform: platformConfig.supplierPlatform,
      category_id: form.category_id || undefined,
      save_image: form.upload_images ? 1 : 0,
    }

    const result = await submitViaBackground(apiUrl, payload)
    submitResult.value = result
    if (result.ok) {
      justCollected.value = true
      alreadyExists.value = false
      existsMessage.value = ''
    }
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err)
    submitResult.value = { ok: false, message: msg.startsWith('图片上传失败') ? msg : `提交失败: ${msg}` }
  } finally {
    submitting.value = false
    submitProgress.value = ''
  }
}

function handleTabActivated() {
  if (isConfigured.value) {
    triggerPageCollect()
  }
}

function handleTabUpdated(
  _tabId: number,
  changeInfo: { status?: string },
  tab: chrome.tabs.Tab,
) {
  if (isConfigured.value && tab.active && changeInfo.status === 'complete') {
    triggerPageCollect()
  }
}

onMounted(() => {
  init()
  chrome.tabs.onActivated.addListener(handleTabActivated)
  chrome.tabs.onUpdated.addListener(handleTabUpdated)
})

onUnmounted(() => {
  chrome.tabs.onActivated.removeListener(handleTabActivated)
  chrome.tabs.onUpdated.removeListener(handleTabUpdated)
})
</script>

<template>
  <div class="popup-wrapper">
    <header class="header">
      <h1 class="title">数据采集</h1>
      <button class="settings-btn" title="系统配置" @click="openOptions">⚙</button>
    </header>

    <!-- 未配置提示 -->
    <div v-if="!isConfigured" class="unconfigured-box">
      <p class="unconfigured-text">尚未配置服务器与账号凭证</p>
      <button class="btn btn-primary" @click="openOptions">前往系统配置</button>
    </div>

    <div v-else class="content">
      <!-- 采集状态横幅 -->
      <div
        class="status-banner"
        :class="{
          'status-success': collectStatus === 'success',
          'status-error': collectStatus === 'error',
          'status-loading': collecting,
        }"
      >
        <span class="status-text">{{ collectMessage }}</span>
        <button
          v-if="!collecting"
          class="btn-retry"
          title="重新抓取页面数据"
          @click="triggerPageCollect"
        >
          重新抓取
        </button>
      </div>

      <!-- 重复记录提示（仅采集前查重发现已存在时显示） -->
      <div v-if="alreadyExists && !justCollected" class="alert alert-warning">
        {{ existsMessage || '该链接记录已存在，无需重复采集' }}
      </div>

      <!-- 提交结果提示 -->
      <div
        v-if="submitResult"
        class="alert"
        :class="submitResult.ok ? 'alert-success' : 'alert-error'"
      >
        {{ submitResult.message }}
      </div>

      <!-- 抓取到的商品预览卡片 -->
      <div v-if="collectedPreview && collectStatus === 'success'" class="preview-card">
        <img v-if="collectedPreview.thumb" :src="collectedPreview.thumb" class="preview-thumb" />
        <div class="preview-info">
          <div class="preview-title" :title="collectedPreview.title">{{ collectedPreview.title }}</div>
          <div class="preview-meta">
            <span>档口: {{ collectedPreview.supplierName }}</span>
            <span>· {{ collectedPreview.skuCount }} 个SKU</span>
            <span>· {{ collectedPreview.imageCount }} 张主图</span>
          </div>
        </div>
      </div>

      <!-- 采集表单项 -->
      <form class="popup-form" @submit.prevent="handleSubmit">
        <!-- 商品分类 -->
        <div class="form-row">
          <label class="row-label">商品分类:</label>
          <div class="row-control">
            <CategoryCascader
              v-model="form.category_id"
              :categories="categories"
            />
          </div>
        </div>

        <!-- URL 参数处理 -->
        <div class="form-row">
          <label class="row-label">链接处理:</label>
          <div class="row-control">
            <label class="checkbox-label">
              <input v-model="form.strip_url_params" type="checkbox" />
              <span>去掉当前 URL 参数</span>
            </label>
            <div v-if="effectiveUrl" class="url-preview" :title="effectiveUrl">
              {{ effectiveUrl }}
            </div>
          </div>
        </div>

        <!-- 图片下载并上传 -->
        <div class="form-row">
          <label class="row-label">图片处理:</label>
          <div class="row-control">
            <label class="checkbox-label">
              <input v-model="form.upload_images" type="checkbox" />
              <span>下载图片并上传至服务器</span>
            </label>
          </div>
        </div>

        <!-- 采集提交按钮 -->
        <div class="submit-section">
          <button
            type="submit"
            class="btn btn-primary btn-block"
            :disabled="collectStatus !== 'success' || submitting || collecting || checkingExists || alreadyExists || justCollected"
          >
            <span v-if="submitting">{{ submitProgress || '正在提交并上传...' }}</span>
            <span v-else-if="checkingExists">正在检查采集记录...</span>
            <span v-else-if="justCollected">已采集</span>
            <span v-else-if="alreadyExists">记录已存在</span>
            <span v-else-if="collectStatus !== 'success'">等待页面数据采集</span>
            <span v-else>采集</span>
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<style scoped>
.popup-wrapper {
  width: 100%;
  min-height: 100vh;
  padding: 16px;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
  color: #1f2937;
  background-color: #ffffff;
  box-sizing: border-box;
}

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #f3f4f6;
  padding-bottom: 10px;
  margin-bottom: 12px;
}

.title {
  font-size: 16px;
  font-weight: 600;
  margin: 0;
  color: #111827;
}

.settings-btn {
  background: none;
  border: none;
  font-size: 16px;
  color: #6b7280;
  cursor: pointer;
  padding: 4px;
  border-radius: 4px;
}

.settings-btn:hover {
  background-color: #f3f4f6;
  color: #111827;
}

.unconfigured-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  text-align: center;
}

.unconfigured-text {
  font-size: 14px;
  color: #dc2626;
  margin-bottom: 16px;
}

.status-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  border-radius: 6px;
  font-size: 13px;
  margin-bottom: 14px;
  background-color: #f3f4f6;
  color: #4b5563;
}

.status-banner.status-success {
  background-color: #ecfdf5;
  color: #065f46;
  border: 1px solid #a7f3d0;
}

.status-banner.status-error {
  background-color: #fef2f2;
  color: #991b1b;
  border: 1px solid #fecaca;
}

.btn-retry {
  padding: 3px 8px;
  font-size: 11px;
  background-color: #ffffff;
  border: 1px solid #d1d5db;
  border-radius: 4px;
  cursor: pointer;
  color: #374151;
}

.btn-retry:hover {
  background-color: #f9fafb;
}

.alert {
  padding: 8px 12px;
  border-radius: 6px;
  font-size: 12px;
  margin-bottom: 12px;
}

.alert-success {
  background-color: #f0fdf4;
  color: #15803d;
  border: 1px solid #bbf7d0;
}

.alert-error {
  background-color: #fef2f2;
  color: #b91c1c;
  border: 1px solid #fecaca;
}

.alert-warning {
  background-color: #fffbeb;
  color: #b45309;
  border: 1px solid #fde68a;
}

.preview-card {
  display: flex;
  gap: 10px;
  align-items: center;
  padding: 8px 10px;
  margin-bottom: 12px;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  background-color: #f9fafb;
}

.preview-thumb {
  width: 46px;
  height: 46px;
  border-radius: 4px;
  object-fit: cover;
  flex-shrink: 0;
  border: 1px solid #d1d5db;
}

.preview-info {
  flex: 1;
  min-width: 0;
}

.preview-title {
  font-size: 12px;
  font-weight: 600;
  color: #111827;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.preview-meta {
  margin-top: 4px;
  font-size: 11px;
  color: #6b7280;
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.popup-form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.form-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.row-label {
  width: 70px;
  font-size: 13px;
  color: #374151;
  text-align: right;
  flex-shrink: 0;
}

.row-control {
  flex: 1;
  min-width: 0;
}

.checkbox-label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #374151;
  cursor: pointer;
  user-select: none;
}

.url-preview {
  margin-top: 4px;
  font-size: 11px;
  color: #6b7280;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.submit-section {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid #f3f4f6;
}

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 8px 16px;
  font-size: 13px;
  font-weight: 500;
  border-radius: 6px;
  cursor: pointer;
  border: none;
  transition: background-color 0.15s, opacity 0.15s;
}

.btn-primary {
  background-color: #2563eb;
  color: #ffffff;
}

.btn-primary:hover:not(:disabled) {
  background-color: #1d4ed8;
}

.btn-primary:disabled {
  background-color: #9ca3af;
  cursor: not-allowed;
  opacity: 0.7;
}

.btn-block {
  width: 100%;
}
</style>
