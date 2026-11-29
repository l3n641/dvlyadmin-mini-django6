<template>
    <LyDialog
        v-model="visible"
        :title="dialogTitle"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        :bodyPadding="24"
        width="680px"
        :showFullScreen="false"
        @closed="handleDialogClosed"
        @onChangeFullScreen="handleChangeFullScreen"
    >
        <!-- 阶段 2：Mercado Libre OAuth 等待回调面板 -->
        <div v-if="oauthSession" class="oauth-waiting-panel">
            <div class="waiting-hero">
                <el-icon class="waiting-spinner" :size="36"><Loading /></el-icon>
                <div class="waiting-title">请在弹出的 Mercado Libre 页面完成登录与授权</div>
                <div class="waiting-subtitle">
                    店铺「<strong>{{ oauthSession.shop.shop_name }}</strong>」· 站点
                    <strong>{{ getShopSiteLabel(1, oauthSession.site) }}</strong>
                </div>
            </div>

            <div class="waiting-actions">
                <el-button type="primary" class="btn-authorize" @click="openAuthorizePopup">
                    重新打开授权页
                </el-button>
                <el-button :icon="CopyDocument" @click="copyAuthorizeUrl">
                    复制授权链接（防关联浏览器使用）
                </el-button>
            </div>

            <div class="waiting-tips">
                <el-icon class="tip-icon"><InfoFilled /></el-icon>
                <span>
                    防关联建议：请在该店铺常用的浏览器或设备中打开上方链接登录主账号并同意授权；完成授权后本页面会自动更新为「已授权」。
                </span>
            </div>

            <!-- 回调 URL / 授权码手动完成入口（适配防关联浏览器或本地调试） -->
            <div class="manual-exchange-box">
                <button
                    type="button"
                    class="advanced-toggle-btn"
                    @click="showManualExchange = !showManualExchange"
                >
                    <span>在独立浏览器中授权或无法自动回调？手动粘贴回调链接 / 授权码</span>
                    <el-icon>
                        <ArrowUp v-if="showManualExchange" />
                        <ArrowDown v-else />
                    </el-icon>
                </button>
                <div v-show="showManualExchange" class="manual-exchange-form">
                    <el-input
                        v-model.trim="manualCallbackInput"
                        placeholder="粘贴回调完整 URL（含 code=...&state=...）或直接粘贴授权码 TG-..."
                        clearable
                    />
                    <el-button
                        type="primary"
                        plain
                        :loading="exchanging"
                        @click="handleManualExchange"
                    >
                        完成授权
                    </el-button>
                </div>
            </div>
        </div>

        <!-- 阶段 1：UpSeller 风格授权表单 -->
        <div v-else class="upseller-auth-dialog">
            <!-- 顶部蓝色提示条（复刻 UpSeller 样式） -->
            <div class="auth-notice-banner">
                <el-icon class="notice-icon" :size="18"><InfoFilled /></el-icon>
                <div class="notice-text">
                    <span>{{ currentTypeOption.notice }}</span>
                    <el-popover placement="bottom-start" :width="360" trigger="click">
                        <template #reference>
                            <a class="notice-link" href="javascript:void(0)">查看帮助</a>
                        </template>
                        <div class="help-popover-content">
                            <div class="help-popover-title">如何确认 {{ currentTypeOption.label }} 主账号？</div>
                            <p>{{ currentTypeOption.helpContent }}</p>
                        </div>
                    </el-popover>
                </div>
            </div>

            <!-- 美客多 OAuth 未配置提醒 -->
            <div v-if="meliConfigMissing && formData.shop_type === 1" class="meli-unconfigured-alert">
                <el-icon class="warn-icon" :size="18"><Warning /></el-icon>
                <div class="alert-body">
                    <span>尚未配置 Mercado Libre OAuth 应用（App ID / Client Secret），请先完成配置再发起一键跳转授权。</span>
                    <el-button
                        type="primary"
                        link
                        size="small"
                        @click="handleRequestMeliConfig"
                    >
                        立即配置美客多应用
                    </el-button>
                </div>
            </div>

            <!-- 表单主体 -->
            <el-form
                ref="dialogFormRef"
                :model="formData"
                :rules="currentRules"
                label-width="148px"
                label-position="left"
                hide-required-asterisk
                class="upseller-auth-form"
            >
                <!-- 店铺类型 1-mercado 2-shopee 3-amazon -->
                <el-form-item prop="shop_type">
                    <template #label>
                        <span class="upseller-label">
                            店铺类型<span class="req-star">*</span>
                        </span>
                    </template>
                    <div class="shop-type-grid">
                        <button
                            v-for="opt in SHOP_TYPE_OPTIONS"
                            :key="opt.value"
                            type="button"
                            class="shop-type-card"
                            :class="{
                                'is-active': formData.shop_type === opt.value,
                                'is-disabled': mode === 'edit',
                            }"
                            :disabled="mode === 'edit'"
                            @click="handleShopTypeSelect(opt.value)"
                        >
                            <span
                                class="type-badge"
                                :style="{ backgroundColor: opt.accentBg, color: opt.accentText }"
                            >
                                {{ opt.badgeText }}
                            </span>
                            <span class="type-info">
                                <span class="type-name">{{ opt.label }}</span>
                                <span class="type-code">类型 {{ opt.value }}</span>
                            </span>
                            <el-icon v-if="formData.shop_type === opt.value" class="type-check">
                                <CircleCheck />
                            </el-icon>
                        </button>
                    </div>
                </el-form-item>

                <!-- 站点 -->
                <el-form-item prop="site">
                    <template #label>
                        <span class="upseller-label">
                            站点<span class="req-star">*</span>
                        </span>
                    </template>
                    <el-select
                        v-model="formData.site"
                        placeholder="请选择站点"
                        filterable
                        size="large"
                        class="full-width-control"
                    >
                        <el-option
                            v-for="siteOpt in availableSites"
                            :key="siteOpt.code"
                            :label="`${siteOpt.name} (${siteOpt.code})`"
                            :value="siteOpt.code"
                        >
                            <div class="site-option-row">
                                <span>{{ siteOpt.name }}</span>
                                <span class="site-code-muted">{{ siteOpt.code }}</span>
                            </div>
                        </el-option>
                    </el-select>
                </el-form-item>

                <!-- 店铺名称 -->
                <el-form-item prop="shop_name">
                    <template #label>
                        <span class="upseller-label">
                            店铺名称<span class="req-star">*</span>
                        </span>
                    </template>
                    <el-input
                        v-model.trim="formData.shop_name"
                        placeholder="请输入自定义店铺名称，例如 test"
                        maxlength="100"
                        size="large"
                        clearable
                    />
                </el-form-item>

                <!-- 平台仓订单同步 -->
                <el-form-item prop="sync_platform_warehouse_order">
                    <template #label>
                        <span class="upseller-label">平台仓订单同步</span>
                    </template>
                    <div class="sync-switch-row">
                        <el-switch
                            v-model="formData.sync_platform_warehouse_order"
                            style="--el-switch-on-color: #22c55e; --el-switch-off-color: #d9d9d9"
                        />
                        <span class="sync-tip">
                            {{ formData.sync_platform_warehouse_order ? '已开启（同步平台官方仓订单）' : '已关闭' }}
                        </span>
                    </div>
                </el-form-item>

                <!-- 折叠的高级配置（店铺唯一标识 / 手动 OAuth 凭证 / 状态） -->
                <div class="advanced-section">
                    <button
                        type="button"
                        class="advanced-toggle-btn"
                        @click="showAdvanced = !showAdvanced"
                    >
                        <span>高级配置（店铺标识 / 手动填写 OAuth 凭证 / 启用状态）</span>
                        <el-icon>
                            <ArrowUp v-if="showAdvanced" />
                            <ArrowDown v-else />
                        </el-icon>
                    </button>

                    <div v-show="showAdvanced" class="advanced-fields">
                        <el-form-item label="店铺唯一标识" prop="shop_id">
                            <el-input
                                v-model.trim="formData.shop_id"
                                placeholder="留空则按站点自动生成（OAuth 成功后将自动同步美客多卖家 ID）"
                                clearable
                            />
                        </el-form-item>
                        <el-form-item v-if="mode === 'edit'" label="授权状态" prop="auth_status">
                            <el-radio-group v-model="formData.auth_status">
                                <el-radio
                                    v-for="st in SHOP_AUTH_STATUS_OPTIONS"
                                    :key="st.value"
                                    :value="st.value"
                                >
                                    {{ st.label }}
                                </el-radio>
                            </el-radio-group>
                        </el-form-item>
                        <el-form-item label="启用状态" prop="is_active">
                            <el-switch v-model="formData.is_active" />
                        </el-form-item>
                        <el-form-item label="OAuth 凭证">
                            <el-input
                                v-model="credentialsText"
                                type="textarea"
                                :rows="3"
                                placeholder='留空将通过平台 OAuth 跳转自动获取；也可手动填入 {"access_token": "...", "refresh_token": "..."}'
                            />
                        </el-form-item>
                    </div>
                </div>
            </el-form>

            <!-- 底部黄色提示与授权教程（复刻 UpSeller 样式） -->
            <div class="auth-bottom-hint">
                <el-icon class="hint-icon" :size="17"><Warning /></el-icon>
                <span class="hint-text">{{ currentTypeOption.authHint }}</span>
                <el-popover placement="top-start" :width="400" trigger="click">
                    <template #reference>
                        <a class="hint-link" href="javascript:void(0)">授权教程</a>
                    </template>
                    <div class="tutorial-popover">
                        <div class="tutorial-title">{{ currentTypeOption.label }} 店铺授权步骤</div>
                        <div
                            v-for="(step, idx) in currentTypeOption.tutorialSteps"
                            :key="idx"
                            class="tutorial-step"
                        >
                            {{ step }}
                        </div>
                    </div>
                </el-popover>
            </div>
        </div>

        <template #footer>
            <div class="upseller-dialog-footer">
                <template v-if="oauthSession">
                    <el-button class="btn-cancel" @click="handleCloseWaiting">稍后完成</el-button>
                    <el-button type="primary" class="btn-authorize" @click="handleCheckAuthDone">
                        我已完成授权，刷新列表
                    </el-button>
                </template>
                <template v-else>
                    <el-button class="btn-cancel" @click="handleCancel" :disabled="loading">取消</el-button>
                    <el-button
                        type="primary"
                        class="btn-authorize"
                        :loading="loading"
                        @click="handleSave"
                    >
                        {{ mode === 'add' ? '授权' : '保存' }}
                    </el-button>
                </template>
            </div>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref } from 'vue'
import type { FormInstance, FormRules } from 'element-plus'
import { ElMessage } from 'element-plus'
import {
    ArrowDown,
    ArrowUp,
    CircleCheck,
    CopyDocument,
    InfoFilled,
    Loading,
    Warning,
} from '@element-plus/icons-vue'
import LyDialog from '@/components/dialog/dialog.vue'
import { useSiteThemeStore } from '@/store/siteTheme'
import pimApi, {
    SHOP_AUTH_STATUS_OPTIONS,
    SHOP_SITES_MAP,
    SHOP_TYPE_OPTIONS,
    getShopSiteLabel,
    getShopTypeOption,
    type ChannelShopConfig,
    type MeliAuthorizeUrlResponse,
    type ShopAuthStatus,
    type ShopType,
} from '../api'

const emit = defineEmits<{
    (e: 'refresh'): void
    (e: 'closed'): void
    (e: 'open-meli-config'): void
}>()

const siteThemeStore = useSiteThemeStore()
const ismobile = computed(() => siteThemeStore.ismobile)

const visible = ref(false)
const loading = ref(false)
const exchanging = ref(false)
const isFullScreen = ref(false)
const mode = ref<'add' | 'edit'>('add')
const editingId = ref('')
const showAdvanced = ref(false)
const showManualExchange = ref(false)
const meliConfigMissing = ref(false)
const manualCallbackInput = ref('')
const dialogFormRef = ref<FormInstance | null>(null)
const credentialsText = ref('{}')
const oauthSession = ref<MeliAuthorizeUrlResponse | null>(null)
let oauthPopup: Window | null = null

interface ShopFormState {
    shop_type: ShopType
    site: string
    shop_name: string
    shop_id: string
    sync_platform_warehouse_order: boolean
    auth_status: ShopAuthStatus
    is_active: boolean
}

const createDefaultForm = (defaultType: ShopType = 1): ShopFormState => {
    const sites = SHOP_SITES_MAP[defaultType] || []
    return {
        shop_type: defaultType,
        site: sites[0]?.code || '',
        shop_name: '',
        shop_id: '',
        sync_platform_warehouse_order: true,
        auth_status: 'AUTHORIZED',
        is_active: true,
    }
}

const formData = ref<ShopFormState>(createDefaultForm(1))

const currentTypeOption = computed(() => getShopTypeOption(formData.value.shop_type))

const availableSites = computed(() => SHOP_SITES_MAP[formData.value.shop_type] || [])

const dialogTitle = computed(() => {
    if (oauthSession.value) {
        return `授权店铺 [Mercado Libre]`
    }
    const actionText = mode.value === 'add' ? '授权店铺' : '编辑店铺'
    return `${actionText} [${currentTypeOption.value.label}]`
})

const currentRules = computed<FormRules>(() => ({
    shop_type: [{ required: true, message: '请选择店铺类型', trigger: 'change' }],
    site: [{ required: true, message: '请选择站点', trigger: 'change' }],
    shop_name: [
        { required: true, message: '请输入店铺名称', trigger: 'blur' },
        { min: 1, max: 100, message: '店铺名称长度不能超过 100 个字符', trigger: 'blur' },
    ],
}))

const handleOAuthMessage = (event: MessageEvent) => {
    const data = event.data
    if (!data || typeof data !== 'object' || data.type !== 'PIM_MELI_OAUTH_RESULT') {
        return
    }
    if (data.success) {
        const nickText = data.nickname ? `（卖家：${data.nickname}）` : ''
        ElMessage.success(`Mercado Libre 店铺「${data.shop_name || ''}」授权成功${nickText}`)
        oauthSession.value = null
        visible.value = false
        emit('refresh')
    } else {
        ElMessage.error(data.message || 'Mercado Libre 授权未完成，请重试')
    }
}

const attachMessageListener = () => {
    window.removeEventListener('message', handleOAuthMessage)
    window.addEventListener('message', handleOAuthMessage)
}

const detachMessageListener = () => {
    window.removeEventListener('message', handleOAuthMessage)
}

const openAuthorizePopup = () => {
    const url = oauthSession.value?.authorize_url
    if (!url) return
    const width = 960
    const height = 740
    const left = Math.max(0, Math.round((window.screen.width - width) / 2))
    const top = Math.max(0, Math.round((window.screen.height - height) / 2))
    oauthPopup = window.open(
        url,
        'pim_meli_oauth_popup',
        `width=${width},height=${height},left=${left},top=${top},resizable=yes,scrollbars=yes`
    )
    if (!oauthPopup) {
        ElMessage.warning('浏览器拦截了授权弹窗，请点击「复制授权链接」或允许弹窗后重试')
    }
}

const copyAuthorizeUrl = async () => {
    const url = oauthSession.value?.authorize_url
    if (!url) return
    try {
        await navigator.clipboard.writeText(url)
        ElMessage.success('已复制 Mercado Libre 授权链接，可粘贴到店铺常用浏览器中完成授权')
    } catch {
        ElMessage.info('复制失败，请点击「重新打开授权页」')
    }
}

const handleManualExchange = async () => {
    const raw = manualCallbackInput.value.trim()
    if (!raw) {
        ElMessage.warning('请粘贴回调完整 URL 或授权码 (code)')
        return
    }
    exchanging.value = true
    try {
        const res = await pimApi.exchangeMeliOAuthCode({
            code: raw,
            state: oauthSession.value?.state || '',
        })
        if (res.code === 2000) {
            const nick = res.data?.nickname ? `（卖家：${res.data.nickname}）` : ''
            ElMessage.success(`Mercado Libre 店铺授权成功${nick}`)
            oauthSession.value = null
            visible.value = false
            emit('refresh')
        } else {
            ElMessage.error(res.msg || '授权码换取令牌失败')
        }
    } finally {
        exchanging.value = false
    }
}

const checkMeliOAuthConfigured = async () => {
    try {
        const cfgRes = await pimApi.getMeliOAuthConfig()
        if (cfgRes.code === 2000 && cfgRes.data) {
            meliConfigMissing.value = !cfgRes.data.is_configured
        }
    } catch {
        // 忽略预检异常
    }
}

const handleShopTypeSelect = (shopType: ShopType) => {
    if (mode.value === 'edit') return
    formData.value.shop_type = shopType
    meliConfigMissing.value = false
    const sites = SHOP_SITES_MAP[shopType] || []
    if (!sites.some((s) => s.code === formData.value.site)) {
        formData.value.site = sites[0]?.code || ''
    }
    if (shopType === 1) {
        checkMeliOAuthConfigured()
    }
}

const handleChangeFullScreen = (fullscreen: boolean) => {
    isFullScreen.value = fullscreen
}

const handleRequestMeliConfig = () => {
    visible.value = false
    emit('open-meli-config')
}

const open = async (
    item: ChannelShopConfig | null = null,
    modeType: 'add' | 'edit' = 'add',
    defaultShopType: ShopType = 1
) => {
    mode.value = modeType
    showAdvanced.value = false
    showManualExchange.value = false
    meliConfigMissing.value = false
    manualCallbackInput.value = ''
    oauthSession.value = null

    if (item && modeType === 'edit') {
        editingId.value = String(item.id)
        const resolvedType = (Number(item.shop_type) || 1) as ShopType
        formData.value = {
            shop_type: resolvedType,
            site: item.site || SHOP_SITES_MAP[resolvedType]?.[0]?.code || '',
            shop_name: item.shop_name || '',
            shop_id: item.shop_id || '',
            sync_platform_warehouse_order:
                item.sync_platform_warehouse_order !== undefined
                    ? Boolean(item.sync_platform_warehouse_order)
                    : true,
            auth_status: item.auth_status || 'AUTHORIZED',
            is_active: item.is_active !== undefined ? Boolean(item.is_active) : true,
        }
        credentialsText.value = JSON.stringify(item.credentials || {}, null, 2)
    } else {
        editingId.value = ''
        formData.value = createDefaultForm(defaultShopType)
        credentialsText.value = '{}'
    }

    attachMessageListener()
    visible.value = true
    await nextTick()
    dialogFormRef.value?.clearValidate()

    if (modeType === 'add' && formData.value.shop_type === 1) {
        await checkMeliOAuthConfigured()
    }
}

/**
 * 针对已存在的 Mercado Libre 店铺直接发起官方 OAuth 重新授权
 */
const openForMeliReauth = async (shop: ChannelShopConfig) => {
    mode.value = 'add'
    editingId.value = String(shop.id)
    showManualExchange.value = false
    manualCallbackInput.value = ''
    meliConfigMissing.value = false
    oauthSession.value = null
    formData.value = {
        shop_type: 1,
        site: shop.site || 'MLB',
        shop_name: shop.shop_name || '',
        shop_id: shop.shop_id || '',
        sync_platform_warehouse_order: Boolean(shop.sync_platform_warehouse_order),
        auth_status: shop.auth_status || 'PENDING',
        is_active: Boolean(shop.is_active),
    }

    attachMessageListener()
    visible.value = true
    loading.value = true
    try {
        const res = await pimApi.createMeliAuthorizeUrl({
            shop_pk: shop.id,
            frontend_origin: window.location.origin,
        })
        if (res.code === 2000 && res.data) {
            oauthSession.value = res.data
            openAuthorizePopup()
        } else {
            const errData = (res as { data?: { error_code?: string } }).data
            if (errData?.error_code === 'oauth_not_configured') {
                meliConfigMissing.value = true
            }
            ElMessage.error(res.msg || '生成 Mercado Libre 授权链接失败')
        }
    } finally {
        loading.value = false
    }
}

const handleDialogClosed = () => {
    detachMessageListener()
    oauthSession.value = null
    emit('closed')
}

const handleCancel = () => {
    visible.value = false
}

const handleCloseWaiting = () => {
    visible.value = false
    emit('refresh')
}

const handleCheckAuthDone = () => {
    visible.value = false
    emit('refresh')
}

const handleSave = async () => {
    if (!dialogFormRef.value) return
    try {
        await dialogFormRef.value.validate()
    } catch {
        ElMessage.warning('请检查必填项是否填写完整')
        return
    }

    let credentials: Record<string, unknown> = {}
    if (credentialsText.value.trim()) {
        try {
            const parsed = JSON.parse(credentialsText.value)
            if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
                credentials = parsed
            } else {
                ElMessage.error('OAuth 凭证必须为合法 JSON 对象')
                return
            }
        } catch {
            ElMessage.error('OAuth 凭证 JSON 格式不正确')
            return
        }
    }

    const hasManualToken = Boolean(
        typeof credentials.access_token === 'string' && credentials.access_token.trim()
    )

    // 新增 Mercado Libre 店铺且未手动填写 access_token 时，走官方 OAuth 2.0 跳转授权流程
    if (mode.value === 'add' && formData.value.shop_type === 1 && !hasManualToken) {
        loading.value = true
        meliConfigMissing.value = false
        try {
            const res = await pimApi.createMeliAuthorizeUrl({
                site: formData.value.site,
                shop_name: formData.value.shop_name.trim(),
                shop_id: formData.value.shop_id.trim() || undefined,
                sync_platform_warehouse_order: formData.value.sync_platform_warehouse_order,
                frontend_origin: window.location.origin,
            })
            if (res.code === 2000 && res.data) {
                oauthSession.value = res.data
                emit('refresh')
                openAuthorizePopup()
            } else {
                const errData = (res as { data?: { error_code?: string } }).data
                if (errData?.error_code === 'oauth_not_configured') {
                    meliConfigMissing.value = true
                }
                ElMessage.error(res.msg || '发起 Mercado Libre 授权失败')
            }
        } finally {
            loading.value = false
        }
        return
    }

    loading.value = true
    try {
        const typeOpt = getShopTypeOption(formData.value.shop_type)
        const payload: Partial<ChannelShopConfig> = {
            shop_type: formData.value.shop_type,
            platform: typeOpt.platform,
            site: formData.value.site,
            shop_name: formData.value.shop_name.trim(),
            sync_platform_warehouse_order: formData.value.sync_platform_warehouse_order,
            auth_status: formData.value.auth_status,
            is_active: formData.value.is_active,
            credentials,
        }
        if (formData.value.shop_id.trim()) {
            payload.shop_id = formData.value.shop_id.trim()
        }

        const res =
            mode.value === 'edit' && editingId.value
                ? await pimApi.updateShop({ ...payload, id: editingId.value })
                : await pimApi.createShop(payload)

        if (res.code === 2000) {
            ElMessage.success(mode.value === 'add' ? '店铺授权添加成功' : '店铺信息已更新')
            visible.value = false
            emit('refresh')
        } else {
            ElMessage.error(res.msg || '操作失败')
        }
    } finally {
        loading.value = false
    }
}

onBeforeUnmount(() => {
    detachMessageListener()
})

defineExpose({
    open,
    openForMeliReauth,
})
</script>

<style lang="scss" scoped>
.upseller-auth-dialog {
    padding: 4px 6px 2px;
}

.auth-notice-banner {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 12px 16px;
    margin-bottom: 20px;
    background-color: #eef6ff;
    border: 1px solid #91caff;
    border-radius: 6px;
    color: #1f2937;
    font-size: 13.5px;
    line-height: 1.55;

    .notice-icon {
        color: #1677ff;
        flex-shrink: 0;
        margin-top: 2px;
    }

    .notice-text {
        flex: 1;
    }

    .notice-link {
        color: #1677ff;
        margin-left: 8px;
        font-weight: 500;
        text-decoration: none;

        &:hover {
            text-decoration: underline;
        }
    }
}

.meli-unconfigured-alert {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 11px 14px;
    margin-bottom: 18px;
    background: #fffbeb;
    border: 1px solid #fcd34d;
    border-radius: 6px;
    font-size: 13px;
    color: #92400e;
    line-height: 1.5;

    .warn-icon {
        color: #f59e0b;
        flex-shrink: 0;
        margin-top: 1px;
    }

    .alert-body {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 6px;
    }
}

.oauth-waiting-panel {
    padding: 10px 6px 4px;

    .waiting-hero {
        text-align: center;
        padding: 12px 0 18px;
    }

    .waiting-spinner {
        color: #1677ff;
        animation: spin 1.4s linear infinite;
        margin-bottom: 12px;
    }

    .waiting-title {
        font-size: 16px;
        font-weight: 600;
        color: #111827;
        margin-bottom: 6px;
    }

    .waiting-subtitle {
        font-size: 13.5px;
        color: #6b7280;
    }

    .waiting-actions {
        display: flex;
        justify-content: center;
        flex-wrap: wrap;
        gap: 10px;
        margin-bottom: 18px;
    }

    .waiting-tips {
        display: flex;
        align-items: flex-start;
        gap: 8px;
        padding: 11px 14px;
        border-radius: 6px;
        background: #f0f7ff;
        border: 1px solid #bfdbfe;
        font-size: 12.5px;
        color: #374151;
        line-height: 1.6;
        margin-bottom: 14px;

        .tip-icon {
            color: #1677ff;
            flex-shrink: 0;
            margin-top: 2px;
        }
    }

    .manual-exchange-box {
        padding-top: 10px;
        border-top: 1px dashed #e5e7eb;
    }

    .manual-exchange-form {
        display: flex;
        gap: 8px;
        margin-top: 10px;
    }
}

@keyframes spin {
    from {
        transform: rotate(0deg);
    }
    to {
        transform: rotate(360deg);
    }
}

.upseller-auth-form {
    :deep(.el-form-item) {
        margin-bottom: 22px;
        align-items: center;
    }

    :deep(.el-form-item__label) {
        font-size: 14px;
        color: #4b5563;
        font-weight: 400;
    }
}

.upseller-label {
    display: inline-flex;
    align-items: center;
    gap: 2px;

    .req-star {
        color: #f56c6c;
        font-weight: 600;
    }
}

.shop-type-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
    width: 100%;
}

.shop-type-card {
    position: relative;
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 12px;
    background: #ffffff;
    border: 1.5px solid #e5e7eb;
    border-radius: 8px;
    cursor: pointer;
    text-align: left;
    transition: all 0.18s ease;

    &:hover:not(.is-disabled) {
        border-color: #60a5fa;
        background: #f8fbff;
    }

    &.is-active {
        border-color: #1677ff;
        background: #f0f7ff;
        box-shadow: 0 0 0 2px rgba(22, 119, 255, 0.1);
    }

    &.is-disabled {
        opacity: 0.72;
        cursor: not-allowed;
    }

    .type-badge {
        width: 30px;
        height: 30px;
        border-radius: 6px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-weight: 700;
        font-size: 12px;
        flex-shrink: 0;
        letter-spacing: 0.3px;
    }

    .type-info {
        display: flex;
        flex-direction: column;
        min-width: 0;
        line-height: 1.25;
    }

    .type-name {
        font-size: 13px;
        font-weight: 600;
        color: #1f2937;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }

    .type-code {
        font-size: 11px;
        color: #6b7280;
        margin-top: 2px;
    }

    .type-check {
        position: absolute;
        top: 6px;
        right: 6px;
        color: #1677ff;
        font-size: 14px;
    }
}

.full-width-control {
    width: 100%;
}

.site-option-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    width: 100%;

    .site-code-muted {
        font-size: 12px;
        color: #9ca3af;
    }
}

.sync-switch-row {
    display: flex;
    align-items: center;
    gap: 12px;

    .sync-tip {
        font-size: 12.5px;
        color: #6b7280;
    }
}

.advanced-section {
    margin: 6px 0 18px;
    padding-top: 8px;
    border-top: 1px dashed #e5e7eb;
}

.advanced-toggle-btn {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: transparent;
    border: none;
    padding: 4px 0;
    font-size: 13px;
    color: #6b7280;
    cursor: pointer;

    &:hover {
        color: #1677ff;
    }
}

.advanced-fields {
    margin-top: 14px;
    padding: 14px 16px 2px;
    background: #f9fafb;
    border-radius: 6px;
    border: 1px solid #eef0f3;
}

.auth-bottom-hint {
    display: flex;
    align-items: center;
    gap: 8px;
    padding-top: 4px;
    font-size: 13.5px;
    color: #9ca3af;

    .hint-icon {
        color: #faad14;
        flex-shrink: 0;
    }

    .hint-link {
        color: #1677ff;
        text-decoration: none;
        font-weight: 500;
        white-space: nowrap;

        &:hover {
            text-decoration: underline;
        }
    }
}

.help-popover-content {
    font-size: 13px;
    line-height: 1.6;
    color: #4b5563;

    .help-popover-title {
        font-weight: 600;
        color: #111827;
        margin-bottom: 6px;
    }

    p {
        margin: 0;
    }
}

.tutorial-popover {
    font-size: 13px;
    line-height: 1.65;
    color: #4b5563;

    .tutorial-title {
        font-weight: 600;
        color: #111827;
        margin-bottom: 8px;
    }

    .tutorial-step {
        margin-bottom: 4px;
    }
}

.upseller-dialog-footer {
    display: flex;
    justify-content: flex-end;
    gap: 10px;
    padding-top: 4px;

    .btn-cancel {
        min-width: 78px;
        height: 36px;
        border-radius: 6px;
    }

    .btn-authorize {
        min-width: 82px;
        height: 36px;
        border-radius: 6px;
        background-color: #0052d9;
        border-color: #0052d9;

        &:hover,
        &:focus {
            background-color: #1677ff;
            border-color: #1677ff;
        }
    }
}

@media (max-width: 640px) {
    .shop-type-grid {
        grid-template-columns: 1fr;
    }
}
</style>
