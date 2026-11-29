<template>
    <div class="pim-shop-page">
        <!-- 平台渠道切换条 -->
        <div class="channel-bar">
            <button
                type="button"
                class="channel-pill"
                :class="{ 'is-active': activeShopType === 0 }"
                @click="handleSelectChannel(0)"
            >
                <span class="pill-badge all-badge">ALL</span>
                <span class="pill-label">全部平台</span>
                <span class="pill-count">{{ totalShopCount }}</span>
            </button>

            <button
                v-for="opt in SHOP_TYPE_OPTIONS"
                :key="opt.value"
                type="button"
                class="channel-pill"
                :class="{ 'is-active': activeShopType === opt.value }"
                @click="handleSelectChannel(opt.value)"
            >
                <span
                    class="pill-badge"
                    :style="{ backgroundColor: opt.accentBg, color: opt.accentText }"
                >
                    {{ opt.badgeText }}
                </span>
                <span class="pill-label">{{ opt.label }}</span>
                <span class="pill-type-tag">{{ opt.value }}</span>
                <span class="pill-count">{{ shopCountsByType[opt.value] || 0 }}</span>
            </button>
        </div>

        <!-- 主内容卡片 -->
        <div class="shop-main-card">
            <!-- 顶部平台标题与操作按钮（呼应 UpSeller 顶部栏） -->
            <div class="platform-header">
                <div class="platform-brand">
                    <template v-if="activeTypeOption">
                        <span
                            class="brand-logo"
                            :style="{
                                backgroundColor: activeTypeOption.accentBg,
                                color: activeTypeOption.accentText,
                            }"
                        >
                            {{ activeTypeOption.badgeText }}
                        </span>
                        <div class="brand-meta">
                            <div class="brand-title">{{ activeTypeOption.label }}</div>
                            <div class="brand-subtitle">
                                店铺类型 {{ activeTypeOption.value }} · 支持多站点授权与平台仓订单同步
                            </div>
                        </div>
                    </template>
                    <template v-else>
                        <span class="brand-logo all-logo">PIM</span>
                        <div class="brand-meta">
                            <div class="brand-title">多平台店铺管理</div>
                            <div class="brand-subtitle">
                                统一管理 1-Mercado Libre / 2-Shopee / 3-Amazon 授权店铺
                            </div>
                        </div>
                    </template>
                </div>

                <div class="header-actions">
                    <el-button
                        v-if="activeShopType === 0 || activeShopType === 1"
                        :icon="Setting"
                        @click="openMeliConfigDialog"
                    >
                        <span class="config-btn-inner">
                            <span
                                class="status-dot"
                                :class="meliOAuthConfigured ? 'is-ready' : 'is-pending'"
                            />
                            美客多 OAuth 配置
                        </span>
                    </el-button>
                    <el-button :icon="Refresh" @click="loadData">刷新</el-button>
                    <el-button
                        type="primary"
                        class="btn-primary-auth"
                        :icon="Plus"
                        @click="openAddDialog"
                    >
                        授权店铺
                    </el-button>
                </div>
            </div>

            <!-- 筛选工具条（全部状态 / 站点 / 搜索） -->
            <div class="filter-bar">
                <el-select
                    v-model="formInline.auth_status"
                    placeholder="全部状态"
                    clearable
                    style="width: 150px"
                    @change="handleSearch"
                >
                    <el-option
                        v-for="st in SHOP_AUTH_STATUS_OPTIONS"
                        :key="st.value"
                        :label="st.label"
                        :value="st.value"
                    />
                </el-select>

                <el-select
                    v-model="formInline.site"
                    placeholder="全部站点"
                    clearable
                    filterable
                    style="width: 170px"
                    @change="handleSearch"
                >
                    <el-option
                        v-for="site in filterSiteOptions"
                        :key="site.code"
                        :label="`${site.name} (${site.code})`"
                        :value="site.code"
                    />
                </el-select>

                <el-input
                    v-model.trim="formInline.search"
                    placeholder="搜索店铺名称 / 店铺唯一标识"
                    clearable
                    style="width: 260px"
                    @keyup.enter="handleSearch"
                    @clear="handleSearch"
                >
                    <template #prefix>
                        <el-icon><Search /></el-icon>
                    </template>
                </el-input>

                <el-button type="primary" plain :icon="Search" @click="handleSearch">查询</el-button>
                <el-button @click="handleReset">重置</el-button>
            </div>

            <!-- 店铺列表表格 -->
            <div v-if="tableData.length > 0 || loading" class="table-section">
                <el-table :data="tableData" v-loading="loading" border stripe>
                    <el-table-column type="index" label="序号" width="60" align="center">
                        <template #default="{ $index }">
                            {{ getIndex($index) }}
                        </template>
                    </el-table-column>

                    <el-table-column label="店铺名称" min-width="230">
                        <template #default="{ row }">
                            <div class="shop-name-cell">
                                <div class="shop-name-line">
                                    <span class="shop-name-text">{{ row.shop_name }}</span>
                                    <el-tag
                                        v-if="row.meli_nickname"
                                        size="small"
                                        effect="plain"
                                        type="warning"
                                    >
                                        {{ row.meli_nickname }}
                                    </el-tag>
                                </div>
                                <span class="shop-id-sub">
                                    ID: {{ row.shop_id }}
                                    <template v-if="row.meli_user_id && row.meli_user_id !== row.shop_id">
                                        · 卖家ID: {{ row.meli_user_id }}
                                    </template>
                                </span>
                            </div>
                        </template>
                    </el-table-column>

                    <el-table-column label="店铺类型" width="165">
                        <template #default="{ row }">
                            <div class="type-tag-cell">
                                <span
                                    class="mini-badge"
                                    :style="{
                                        backgroundColor: getShopTypeOption(row.shop_type).accentBg,
                                        color: getShopTypeOption(row.shop_type).accentText,
                                    }"
                                >
                                    {{ getShopTypeOption(row.shop_type).badgeText }}
                                </span>
                                <span>{{ row.shop_type }}-{{ getShopTypeOption(row.shop_type).shortLabel }}</span>
                            </div>
                        </template>
                    </el-table-column>

                    <el-table-column label="站点" width="125">
                        <template #default="{ row }">
                            <el-tag size="small" effect="plain" type="info">
                                {{ row.site_name ? `${row.site_name} (${row.site})` : getShopSiteLabel(row.shop_type, row.site) }}
                            </el-tag>
                        </template>
                    </el-table-column>

                    <el-table-column label="授权状态" width="165" align="center">
                        <template #default="{ row }">
                            <div class="auth-status-cell">
                                <el-tag :type="getAuthTagType(row.auth_status)" size="small" effect="light">
                                    {{ getAuthStatusLabel(row.auth_status) }}
                                </el-tag>
                                <span v-if="row.auth_expires_at" class="auth-expire-sub">
                                    至 {{ formatDateTime(row.auth_expires_at) }}
                                </span>
                            </div>
                        </template>
                    </el-table-column>

                    <el-table-column label="平台仓订单同步" width="135" align="center">
                        <template #default="{ row }">
                            <el-switch
                                :model-value="Boolean(row.sync_platform_warehouse_order)"
                                :loading="syncLoadingId === String(row.id)"
                                style="--el-switch-on-color: #22c55e; --el-switch-off-color: #d9d9d9"
                                @change="(val) => handleToggleSync(row, Boolean(val))"
                            />
                        </template>
                    </el-table-column>

                    <el-table-column label="启用状态" width="90" align="center">
                        <template #default="{ row }">
                            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
                                {{ row.is_active ? '启用' : '停用' }}
                            </el-tag>
                        </template>
                    </el-table-column>

                    <el-table-column prop="update_datetime" label="更新时间" width="165" />

                    <el-table-column label="操作" width="265" align="center" fixed="right">
                        <template #default="{ row }">
                            <el-button
                                type="success"
                                link
                                size="small"
                                :icon="Connection"
                                :loading="reauthLoadingId === String(row.id)"
                                @click="handleReauthorize(row)"
                            >
                                {{ row.shop_type === 1 && row.auth_status !== 'AUTHORIZED' ? '去授权' : '重新授权' }}
                            </el-button>
                            <el-button
                                v-if="row.shop_type === 1 && row.has_refresh_token"
                                type="warning"
                                link
                                size="small"
                                :icon="Refresh"
                                :loading="refreshTokenLoadingId === String(row.id)"
                                @click="handleRefreshToken(row)"
                            >
                                刷新令牌
                            </el-button>
                            <el-button
                                type="primary"
                                link
                                size="small"
                                :icon="Edit"
                                @click="openEditDialog(row)"
                            >
                                编辑
                            </el-button>
                            <el-button
                                type="danger"
                                link
                                size="small"
                                :icon="Delete"
                                @click="handleDelete(row)"
                            >
                                删除
                            </el-button>
                        </template>
                    </el-table-column>
                </el-table>

                <Pagination v-bind:child-msg="pageparm" @callFather="callFather" />
            </div>

            <!-- 空状态 & UpSeller 三步授权引导（呼应截图底部三步骤） -->
            <div v-else class="empty-guide-wrapper">
                <div class="empty-hero">
                    <div class="empty-title">
                        暂无{{ activeTypeOption ? ` ${activeTypeOption.label} ` : '' }}已授权店铺
                    </div>
                    <div class="empty-desc">
                        按照以下三步快速完成店铺授权，开启多平台商品刊登与平台仓订单同步
                    </div>
                    <div class="empty-hero-btns">
                        <el-button
                            v-if="(activeShopType === 0 || activeShopType === 1) && !meliOAuthConfigured"
                            :icon="Setting"
                            size="large"
                            @click="openMeliConfigDialog"
                        >
                            先配置美客多 OAuth 应用
                        </el-button>
                        <el-button
                            type="primary"
                            class="btn-primary-auth"
                            size="large"
                            :icon="Plus"
                            @click="openAddDialog"
                        >
                            立即授权店铺
                        </el-button>
                    </div>
                </div>

                <div class="guide-steps">
                    <div class="guide-step-card">
                        <div class="step-num">01</div>
                        <div class="step-title">第一步：点击“授权店铺”</div>
                        <div class="step-desc">
                            点击页面右上角或上方按钮，打开平台店铺授权窗口（美客多请先配置 DevCenter App ID 与 Secret）。
                        </div>
                    </div>
                    <div class="guide-step-card">
                        <div class="step-num">02</div>
                        <div class="step-title">第二步：选择店铺类型与站点，填写店铺名</div>
                        <div class="step-desc">
                            支持选择 1-Mercado Libre、2-Shopee、3-Amazon，选择对应站点并配置平台仓订单同步。
                        </div>
                    </div>
                    <div class="guide-step-card">
                        <div class="step-num">03</div>
                        <div class="step-title">第三步：完成平台授权操作</div>
                        <div class="step-desc">
                            在 Mercado Libre 官方页面登录主账号并同意授权，回调成功后显示“已授权”并自动保存令牌。
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <!-- UpSeller 风格授权店铺弹窗 -->
        <ShopAuthDialog
            v-if="dialogVisible"
            ref="shopDialogRef"
            @closed="dialogVisible = false"
            @refresh="handleDialogRefresh"
            @open-meli-config="openMeliConfigDialog"
        />

        <!-- Mercado Libre OAuth 应用配置弹窗 -->
        <MeliAppConfigDialog
            v-if="meliConfigDialogVisible"
            ref="meliConfigDialogRef"
            @closed="meliConfigDialogVisible = false"
            @saved="handleMeliConfigSaved"
        />
    </div>
</template>

<script setup lang="ts" name="shopManagement">
import { computed, nextTick, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Connection, Delete, Edit, Plus, Refresh, Search, Setting } from '@element-plus/icons-vue'
import Pagination from '@/components/Pagination.vue'
import MeliAppConfigDialog from './components/MeliAppConfigDialog.vue'
import ShopAuthDialog from './components/ShopAuthDialog.vue'
import pimApi, {
    SHOP_AUTH_STATUS_OPTIONS,
    SHOP_SITES_MAP,
    SHOP_TYPE_OPTIONS,
    getShopSiteLabel,
    getShopTypeOption,
    type ChannelShopConfig,
    type MeliOAuthConfig,
    type ShopAuthStatus,
    type ShopSiteOption,
    type ShopType,
} from './api'

const loading = ref(false)
const syncLoadingId = ref('')
const reauthLoadingId = ref('')
const refreshTokenLoadingId = ref('')
const tableData = ref<ChannelShopConfig[]>([])
const activeShopType = ref<0 | ShopType>(0)
const totalShopCount = ref(0)
const shopCountsByType = ref<Record<number, number>>({ 1: 0, 2: 0, 3: 0 })
const meliOAuthConfigured = ref(false)

const dialogVisible = ref(false)
const shopDialogRef = ref<InstanceType<typeof ShopAuthDialog> | null>(null)
const meliConfigDialogVisible = ref(false)
const meliConfigDialogRef = ref<InstanceType<typeof MeliAppConfigDialog> | null>(null)

const pageparm = ref({
    page: 1,
    limit: 20,
    total: 0,
})

const formInline = ref<{
    page: number
    limit: number
    auth_status: '' | ShopAuthStatus
    site: string
    search: string
}>({
    page: 1,
    limit: 20,
    auth_status: '',
    site: '',
    search: '',
})

const activeTypeOption = computed(() =>
    activeShopType.value === 0 ? null : getShopTypeOption(activeShopType.value)
)

const filterSiteOptions = computed<ShopSiteOption[]>(() => {
    if (activeShopType.value !== 0) {
        return SHOP_SITES_MAP[activeShopType.value] || []
    }
    const seen = new Set<string>()
    const merged: ShopSiteOption[] = []
    for (const typeKey of [1, 2, 3] as ShopType[]) {
        for (const s of SHOP_SITES_MAP[typeKey] || []) {
            if (!seen.has(s.code)) {
                seen.add(s.code)
                merged.push(s)
            }
        }
    }
    return merged
})

const getIndex = (index: number) => {
    return (pageparm.value.page - 1) * pageparm.value.limit + index + 1
}

const getAuthTagType = (status?: ShopAuthStatus) => {
    const matched = SHOP_AUTH_STATUS_OPTIONS.find((s) => s.value === status)
    return matched ? matched.tagType : 'info'
}

const getAuthStatusLabel = (status?: ShopAuthStatus) => {
    const matched = SHOP_AUTH_STATUS_OPTIONS.find((s) => s.value === status)
    return matched ? matched.label : status || '-'
}

const formatDateTime = (raw?: string | null) => {
    if (!raw) return ''
    return String(raw).replace('T', ' ').slice(0, 16)
}

const loadMeliOAuthStatus = async () => {
    try {
        const res = await pimApi.getMeliOAuthConfig()
        if (res.code === 2000 && res.data) {
            meliOAuthConfigured.value = Boolean(res.data.is_configured)
        }
    } catch {
        // 忽略权限或网络异常
    }
}

const loadMeta = async () => {
    try {
        const res = await pimApi.getShopMeta()
        if (res.code === 2000 && res.data) {
            totalShopCount.value = res.data.total || 0
            const counts: Record<number, number> = { 1: 0, 2: 0, 3: 0 }
            for (const item of res.data.shop_types || []) {
                counts[item.value] = item.count || 0
            }
            shopCountsByType.value = counts
        }
    } catch {
        // 统计接口异常不影响主列表
    }
}

const loadData = async () => {
    loading.value = true
    try {
        const params: Record<string, unknown> = {
            page: formInline.value.page,
            limit: formInline.value.limit,
        }
        if (activeShopType.value !== 0) {
            params.shop_type = activeShopType.value
        }
        if (formInline.value.auth_status) {
            params.auth_status = formInline.value.auth_status
        }
        if (formInline.value.site) {
            params.site = formInline.value.site
        }
        if (formInline.value.search) {
            params.search = formInline.value.search
        }

        const res = await pimApi.listShops(params)
        if (res.code === 2000 && res.data) {
            tableData.value = res.data.data || []
            pageparm.value.page = res.data.page
            pageparm.value.limit = res.data.limit
            pageparm.value.total = res.data.total
        }
    } finally {
        loading.value = false
    }
}

const handleSelectChannel = (typeVal: 0 | ShopType) => {
    activeShopType.value = typeVal
    formInline.value.site = ''
    formInline.value.page = 1
    loadData()
}

const handleSearch = () => {
    formInline.value.page = 1
    loadData()
}

const handleReset = () => {
    formInline.value.auth_status = ''
    formInline.value.site = ''
    formInline.value.search = ''
    formInline.value.page = 1
    formInline.value.limit = 20
    loadData()
}

const callFather = (parm: { page: number; limit: number }) => {
    formInline.value.page = parm.page
    formInline.value.limit = parm.limit
    loadData()
}

const openAddDialog = () => {
    const defaultType: ShopType = activeShopType.value === 0 ? 1 : activeShopType.value
    dialogVisible.value = true
    nextTick(() => {
        shopDialogRef.value?.open(null, 'add', defaultType)
    })
}

const openEditDialog = (row: ChannelShopConfig) => {
    dialogVisible.value = true
    nextTick(() => {
        shopDialogRef.value?.open(row, 'edit', row.shop_type || 1)
    })
}

const openMeliConfigDialog = () => {
    meliConfigDialogVisible.value = true
    nextTick(() => {
        meliConfigDialogRef.value?.open()
    })
}

const handleMeliConfigSaved = (cfg: MeliOAuthConfig) => {
    meliOAuthConfigured.value = Boolean(cfg.is_configured)
}

const handleDialogRefresh = () => {
    loadMeta()
    loadData()
}

const handleToggleSync = async (row: ChannelShopConfig, nextVal: boolean) => {
    syncLoadingId.value = String(row.id)
    try {
        const res = await pimApi.toggleShopSync(row.id, nextVal)
        if (res.code === 2000) {
            row.sync_platform_warehouse_order = nextVal
            ElMessage.success(res.msg || '更新成功')
        } else {
            ElMessage.error(res.msg || '更新失败')
        }
    } finally {
        syncLoadingId.value = ''
    }
}

const handleReauthorize = async (row: ChannelShopConfig) => {
    // Mercado Libre 店铺走真实官方 OAuth 跳转流程
    if (Number(row.shop_type) === 1 || row.platform === 'MERCADO') {
        dialogVisible.value = true
        nextTick(() => {
            shopDialogRef.value?.openForMeliReauth(row)
        })
        return
    }

    reauthLoadingId.value = String(row.id)
    try {
        const res = await pimApi.reauthorizeShop(row.id)
        if (res.code === 2000) {
            ElMessage.success(res.msg || '重新授权成功')
            loadMeta()
            loadData()
        } else {
            ElMessage.error(res.msg || '重新授权失败')
        }
    } finally {
        reauthLoadingId.value = ''
    }
}

const handleRefreshToken = async (row: ChannelShopConfig) => {
    refreshTokenLoadingId.value = String(row.id)
    try {
        const res = await pimApi.refreshShopToken(row.id)
        if (res.code === 2000) {
            ElMessage.success(res.msg || '令牌刷新成功')
            loadData()
        } else {
            ElMessage.error(res.msg || '令牌刷新失败')
        }
    } finally {
        refreshTokenLoadingId.value = ''
    }
}

const handleDelete = async (row: ChannelShopConfig) => {
    try {
        await ElMessageBox.confirm(
            `确认删除店铺「${row.shop_name}」（${row.shop_id}）？删除后已关联该店铺的刊登记录将无法使用该授权。`,
            '删除确认',
            { type: 'warning' }
        )
        const res = await pimApi.deleteShop(row.id)
        if (res.code === 2000) {
            ElMessage.success('删除成功')
            loadMeta()
            loadData()
        } else {
            ElMessage.error(res.msg || '删除失败')
        }
    } catch {
        // 取消
    }
}

onMounted(() => {
    loadMeliOAuthStatus()
    loadMeta()
    loadData()
})
</script>

<style lang="scss" scoped>
.pim-shop-page {
    padding: 14px 16px;
    display: flex;
    flex-direction: column;
    gap: 14px;
}

.channel-bar {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
}

.channel-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 8px 14px;
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    cursor: pointer;
    transition: all 0.18s ease;
    color: #374151;
    font-size: 13.5px;

    &:hover {
        border-color: #93c5fd;
        color: #1677ff;
    }

    &.is-active {
        border-color: #1677ff;
        background: #f0f7ff;
        color: #0052d9;
        font-weight: 600;
        box-shadow: 0 1px 4px rgba(22, 119, 255, 0.12);
    }

    .pill-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        min-width: 24px;
        height: 22px;
        padding: 0 6px;
        border-radius: 5px;
        font-size: 11px;
        font-weight: 700;
    }

    .all-badge {
        background: #e0ecff;
        color: #1677ff;
    }

    .pill-type-tag {
        font-size: 11px;
        color: #9ca3af;
        background: #f3f4f6;
        border-radius: 4px;
        padding: 1px 5px;
    }

    .pill-count {
        font-size: 12px;
        padding: 1px 7px;
        border-radius: 999px;
        background: #f3f4f6;
        color: #4b5563;
        font-weight: 600;
    }

    &.is-active .pill-count {
        background: #1677ff;
        color: #ffffff;
    }
}

.shop-main-card {
    background: #ffffff;
    border-radius: 10px;
    border: 1px solid #ebeef5;
    padding: 18px 20px;
}

.platform-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 12px;
    padding-bottom: 16px;
    margin-bottom: 16px;
    border-bottom: 1px solid #f0f2f5;
}

.platform-brand {
    display: flex;
    align-items: center;
    gap: 12px;

    .brand-logo {
        width: 42px;
        height: 42px;
        border-radius: 10px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-weight: 800;
        font-size: 15px;
        letter-spacing: 0.4px;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.08);
    }

    .all-logo {
        background: linear-gradient(135deg, #0052d9, #1677ff);
        color: #ffffff;
    }

    .brand-title {
        font-size: 17px;
        font-weight: 600;
        color: #111827;
        line-height: 1.3;
    }

    .brand-subtitle {
        font-size: 12.5px;
        color: #6b7280;
        margin-top: 2px;
    }
}

.header-actions {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}

.config-btn-inner {
    display: inline-flex;
    align-items: center;
    gap: 6px;
}

.status-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    display: inline-block;

    &.is-ready {
        background-color: #22c55e;
    }

    &.is-pending {
        background-color: #f59e0b;
    }
}

.btn-primary-auth {
    background-color: #0052d9;
    border-color: #0052d9;

    &:hover,
    &:focus {
        background-color: #1677ff;
        border-color: #1677ff;
    }
}

.filter-bar {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 16px;
}

.shop-name-cell {
    display: flex;
    flex-direction: column;
    gap: 3px;

    .shop-name-line {
        display: flex;
        align-items: center;
        gap: 6px;
        flex-wrap: wrap;
    }

    .shop-name-text {
        font-weight: 600;
        color: #1f2937;
    }

    .shop-id-sub {
        font-size: 12px;
        color: #9ca3af;
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }
}

.auth-status-cell {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 3px;

    .auth-expire-sub {
        font-size: 11px;
        color: #9ca3af;
    }
}

.type-tag-cell {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    color: #374151;

    .mini-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 20px;
        border-radius: 4px;
        font-size: 11px;
        font-weight: 700;
    }
}

.empty-guide-wrapper {
    padding: 28px 12px 16px;
}

.empty-hero {
    text-align: center;
    margin-bottom: 28px;

    .empty-title {
        font-size: 17px;
        font-weight: 600;
        color: #1f2937;
        margin-bottom: 8px;
    }

    .empty-desc {
        font-size: 13.5px;
        color: #6b7280;
        margin-bottom: 18px;
    }

    .empty-hero-btns {
        display: inline-flex;
        gap: 10px;
        flex-wrap: wrap;
        justify-content: center;
    }
}

.guide-steps {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
}

.guide-step-card {
    background: #f8fafc;
    border: 1px solid #e5e7eb;
    border-radius: 10px;
    padding: 18px 20px;

    .step-num {
        font-size: 22px;
        font-weight: 700;
        color: #1677ff;
        line-height: 1;
        margin-bottom: 10px;
        opacity: 0.85;
    }

    .step-title {
        font-size: 14.5px;
        font-weight: 600;
        color: #111827;
        margin-bottom: 6px;
    }

    .step-desc {
        font-size: 13px;
        color: #6b7280;
        line-height: 1.6;
    }
}

@media (max-width: 900px) {
    .guide-steps {
        grid-template-columns: 1fr;
    }
}
</style>
