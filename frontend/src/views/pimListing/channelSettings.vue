<template>
    <div class="pim-settings-page">
        <el-tabs v-model="activeTab" type="border-card">
            <!-- Tab 1: 多平台店铺授权 -->
            <el-tab-pane label="多平台店铺授权" name="shops">
                <div class="tab-toolbar">
                    <div class="toolbar-left">
                        <el-select
                            v-model="shopQuery.platform"
                            placeholder="筛选平台"
                            clearable
                            style="width: 180px"
                            @change="loadShops"
                        >
                            <el-option
                                v-for="opt in PLATFORM_OPTIONS"
                                :key="opt.value"
                                :label="opt.label"
                                :value="opt.value"
                            />
                        </el-select>
                        <el-button :icon="Refresh" @click="loadShops">刷新</el-button>
                    </div>
                    <div class="toolbar-right">
                        <el-button :icon="Setting" @click="openMeliConfigDialog">
                            美客多 OAuth 配置
                        </el-button>
                        <el-button type="primary" :icon="Plus" @click="openShopDialog()">
                            新增店铺授权
                        </el-button>
                    </div>
                </div>

                <el-table :data="shopList" v-loading="loadingShops" border stripe>
                    <el-table-column label="店铺类型" width="160">
                        <template #default="{ row }">
                            <span>{{ row.shop_type }}-{{ getShopTypeOption(row.shop_type).shortLabel }}</span>
                        </template>
                    </el-table-column>
                    <el-table-column label="站点" width="120">
                        <template #default="{ row }">
                            {{ row.site_name ? `${row.site_name} (${row.site})` : getShopSiteLabel(row.shop_type, row.site) }}
                        </template>
                    </el-table-column>
                    <el-table-column prop="shop_id" label="店铺唯一标识 (shop_id)" min-width="160" />
                    <el-table-column prop="shop_name" label="店铺名称" min-width="180" />
                    <el-table-column label="平台仓订单同步" width="130" align="center">
                        <template #default="{ row }">
                            <el-tag :type="row.sync_platform_warehouse_order ? 'success' : 'info'" size="small">
                                {{ row.sync_platform_warehouse_order ? '已开启' : '未开启' }}
                            </el-tag>
                        </template>
                    </el-table-column>
                    <el-table-column label="状态" width="95" align="center">
                        <template #default="{ row }">
                            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
                                {{ row.is_active ? '启用' : '停用' }}
                            </el-tag>
                        </template>
                    </el-table-column>
                    <el-table-column prop="update_datetime" label="更新时间" width="165" />
                    <el-table-column label="操作" width="150" align="center">
                        <template #default="{ row }">
                            <el-button type="primary" link size="small" :icon="Edit" @click="openShopDialog(row)">
                                编辑
                            </el-button>
                            <el-button type="danger" link size="small" :icon="Delete" @click="handleDeleteShop(row)">
                                删除
                            </el-button>
                        </template>
                    </el-table-column>
                </el-table>
            </el-tab-pane>

            <!-- Tab 2: 标准属性 -> 平台属性映射 -->
            <el-tab-pane label="平台属性映射规则" name="mappings">
                <div class="tab-toolbar">
                    <div class="toolbar-left">
                        <el-select
                            v-model="mappingQuery.platform"
                            placeholder="筛选平台"
                            clearable
                            style="width: 180px"
                            @change="loadMappings"
                        >
                            <el-option
                                v-for="opt in PLATFORM_OPTIONS"
                                :key="opt.value"
                                :label="opt.label"
                                :value="opt.value"
                            />
                        </el-select>
                        <el-input
                            v-model.trim="mappingQuery.category_id"
                            placeholder="按类目 ID 筛选，如 MLB1055"
                            clearable
                            style="width: 220px"
                            @keyup.enter="loadMappings"
                            @clear="loadMappings"
                        />
                        <el-button type="primary" :icon="Search" @click="loadMappings">查询</el-button>
                    </div>
                    <el-button type="primary" :icon="Plus" @click="openMappingDialog()">
                        新增属性映射
                    </el-button>
                </div>

                <el-table :data="mappingList" v-loading="loadingMappings" border stripe>
                    <el-table-column prop="platform" label="平台" width="110" />
                    <el-table-column prop="category_id" label="类目 ID" width="130" />
                    <el-table-column prop="local_field_key" label="母档案字段路径" min-width="180" show-overflow-tooltip>
                        <template #default="{ row }">
                            {{ row.local_field_key || '（仅类目默认值）' }}
                        </template>
                    </el-table-column>
                    <el-table-column prop="platform_attr_id" label="平台属性 ID" width="150" />
                    <el-table-column label="枚举值映射" min-width="180" show-overflow-tooltip>
                        <template #default="{ row }">
                            {{ JSON.stringify(row.value_mapping || {}) }}
                        </template>
                    </el-table-column>
                    <el-table-column label="类目默认值" min-width="140" show-overflow-tooltip>
                        <template #default="{ row }">
                            {{ row.default_value ?? '-' }}
                        </template>
                    </el-table-column>
                    <el-table-column label="操作" width="150" align="center">
                        <template #default="{ row }">
                            <el-button type="primary" link size="small" :icon="Edit" @click="openMappingDialog(row)">
                                编辑
                            </el-button>
                            <el-button type="danger" link size="small" :icon="Delete" @click="handleDeleteMapping(row)">
                                删除
                            </el-button>
                        </template>
                    </el-table-column>
                </el-table>
            </el-tab-pane>
        </el-tabs>

        <!-- UpSeller 风格店铺授权弹窗 -->
        <ShopAuthDialog
            v-if="shopDialogVisible"
            ref="shopDialogRef"
            @closed="shopDialogVisible = false"
            @refresh="loadShops"
            @open-meli-config="openMeliConfigDialog"
        />

        <MeliAppConfigDialog
            v-if="meliConfigDialogVisible"
            ref="meliConfigDialogRef"
            @closed="meliConfigDialogVisible = false"
        />

        <!-- 属性映射弹窗 -->
        <el-dialog
            v-model="mappingDialogVisible"
            :title="editingMappingId ? '编辑属性映射' : '新增属性映射'"
            width="600px"
            destroy-on-close
        >
            <el-form label-width="130px" :model="mappingForm">
                <el-form-item label="所属平台" required>
                    <el-select v-model="mappingForm.platform" style="width: 100%">
                        <el-option
                            v-for="opt in PLATFORM_OPTIONS"
                            :key="opt.value"
                            :label="opt.label"
                            :value="opt.value"
                        />
                    </el-select>
                </el-form-item>
                <el-form-item label="平台类目 ID" required>
                    <el-input v-model.trim="mappingForm.category_id" placeholder="如 MLB1055 / 100630" />
                </el-form-item>
                <el-form-item label="母档案字段路径">
                    <el-input
                        v-model.trim="mappingForm.local_field_key"
                        placeholder='如 brand_name 或 common_attributes.voltage（仅配默认值留空）'
                    />
                </el-form-item>
                <el-form-item label="平台属性 ID" required>
                    <el-input v-model.trim="mappingForm.platform_attr_id" placeholder='如 VOLTAGE / 100234' />
                </el-form-item>
                <el-form-item label="枚举值映射 JSON">
                    <el-input
                        v-model="valueMappingText"
                        type="textarea"
                        :rows="3"
                        placeholder='如 {"Preto": "52049"}'
                    />
                </el-form-item>
                <el-form-item label="类目默认值 JSON">
                    <el-input
                        v-model="defaultValueText"
                        placeholder='可填字符串或 JSON，如 "110V" 或 17055160（留空则无默认值）'
                    />
                </el-form-item>
            </el-form>
            <template #footer>
                <el-button @click="mappingDialogVisible = false">取消</el-button>
                <el-button type="primary" :loading="savingMapping" @click="handleSaveMapping">保存</el-button>
            </template>
        </el-dialog>
    </div>
</template>

<script setup lang="ts" name="channelSettings">
import { nextTick, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Delete, Edit, Plus, Refresh, Search, Setting } from '@element-plus/icons-vue'
import MeliAppConfigDialog from './components/MeliAppConfigDialog.vue'
import ShopAuthDialog from './components/ShopAuthDialog.vue'
import pimApi, {
    PLATFORM_OPTIONS,
    getShopSiteLabel,
    getShopTypeOption,
    type ChannelAttributeMapping,
    type ChannelShopConfig,
    type PlatformType,
} from './api'

const activeTab = ref('shops')

// 店铺授权状态
const loadingShops = ref(false)
const shopList = ref<ChannelShopConfig[]>([])
const shopQuery = reactive({ platform: '' })
const shopDialogVisible = ref(false)
const shopDialogRef = ref<InstanceType<typeof ShopAuthDialog> | null>(null)
const meliConfigDialogVisible = ref(false)
const meliConfigDialogRef = ref<InstanceType<typeof MeliAppConfigDialog> | null>(null)

const openMeliConfigDialog = () => {
    meliConfigDialogVisible.value = true
    nextTick(() => {
        meliConfigDialogRef.value?.open()
    })
}

// 属性映射状态
const loadingMappings = ref(false)
const savingMapping = ref(false)
const mappingList = ref<ChannelAttributeMapping[]>([])
const mappingQuery = reactive({ platform: '', category_id: '' })
const mappingDialogVisible = ref(false)
const editingMappingId = ref('')
const valueMappingText = ref('{}')
const defaultValueText = ref('')
const mappingForm = reactive<{
    platform: PlatformType
    category_id: string
    local_field_key: string
    platform_attr_id: string
}>({
    platform: 'MERCADO',
    category_id: '',
    local_field_key: '',
    platform_attr_id: '',
})

const loadShops = async () => {
    loadingShops.value = true
    try {
        const res = await pimApi.listShops({
            page: 1,
            limit: 200,
            ...(shopQuery.platform ? { platform: shopQuery.platform } : {}),
        })
        if (res.code === 2000 && res.data) {
            shopList.value = res.data.data || []
        }
    } finally {
        loadingShops.value = false
    }
}

const openShopDialog = (row?: ChannelShopConfig) => {
    shopDialogVisible.value = true
    nextTick(() => {
        if (row) {
            shopDialogRef.value?.open(row, 'edit', row.shop_type || 1)
        } else {
            shopDialogRef.value?.open(null, 'add', 1)
        }
    })
}

const handleDeleteShop = async (row: ChannelShopConfig) => {
    try {
        await ElMessageBox.confirm(`确认删除店铺授权「${row.shop_name}」？`, '删除确认', {
            type: 'warning',
        })
        const res = await pimApi.deleteShop(row.id)
        if (res.code === 2000) {
            ElMessage.success('删除成功')
            loadShops()
        } else {
            ElMessage.error(res.msg || '删除失败')
        }
    } catch {
        // 取消
    }
}

const loadMappings = async () => {
    loadingMappings.value = true
    try {
        const res = await pimApi.listAttributeMappings({
            page: 1,
            limit: 200,
            ...(mappingQuery.platform ? { platform: mappingQuery.platform } : {}),
            ...(mappingQuery.category_id ? { category_id: mappingQuery.category_id } : {}),
        })
        if (res.code === 2000 && res.data) {
            mappingList.value = res.data.data || []
        }
    } finally {
        loadingMappings.value = false
    }
}

const openMappingDialog = (row?: ChannelAttributeMapping) => {
    if (row) {
        editingMappingId.value = String(row.id)
        mappingForm.platform = row.platform
        mappingForm.category_id = row.category_id
        mappingForm.local_field_key = row.local_field_key || ''
        mappingForm.platform_attr_id = row.platform_attr_id
        valueMappingText.value = JSON.stringify(row.value_mapping || {}, null, 2)
        defaultValueText.value =
            row.default_value === null || row.default_value === undefined
                ? ''
                : typeof row.default_value === 'string'
                  ? row.default_value
                  : JSON.stringify(row.default_value)
    } else {
        editingMappingId.value = ''
        mappingForm.platform = 'MERCADO'
        mappingForm.category_id = ''
        mappingForm.local_field_key = ''
        mappingForm.platform_attr_id = ''
        valueMappingText.value = '{}'
        defaultValueText.value = ''
    }
    mappingDialogVisible.value = true
}

const handleSaveMapping = async () => {
    if (!mappingForm.category_id.trim() || !mappingForm.platform_attr_id.trim()) {
        ElMessage.warning('请填写平台类目 ID 与平台属性 ID')
        return
    }
    let valueMapping: Record<string, unknown> = {}
    if (valueMappingText.value.trim()) {
        try {
            valueMapping = JSON.parse(valueMappingText.value)
        } catch {
            ElMessage.error('枚举值映射必须为合法 JSON 对象')
            return
        }
    }
    let defaultValue: unknown = null
    if (defaultValueText.value.trim()) {
        try {
            defaultValue = JSON.parse(defaultValueText.value)
        } catch {
            defaultValue = defaultValueText.value.trim()
        }
    }

    savingMapping.value = true
    try {
        const payload: Partial<ChannelAttributeMapping> = {
            platform: mappingForm.platform,
            category_id: mappingForm.category_id.trim(),
            local_field_key: mappingForm.local_field_key.trim(),
            platform_attr_id: mappingForm.platform_attr_id.trim(),
            value_mapping: valueMapping,
            default_value: defaultValue,
        }
        const res = editingMappingId.value
            ? await pimApi.updateAttributeMapping({ ...payload, id: editingMappingId.value })
            : await pimApi.createAttributeMapping(payload)
        if (res.code === 2000) {
            ElMessage.success(res.msg || '保存成功')
            mappingDialogVisible.value = false
            loadMappings()
        } else {
            ElMessage.error(res.msg || '保存失败')
        }
    } finally {
        savingMapping.value = false
    }
}

const handleDeleteMapping = async (row: ChannelAttributeMapping) => {
    try {
        await ElMessageBox.confirm(`确认删除属性映射「${row.platform_attr_id}」？`, '删除确认', {
            type: 'warning',
        })
        const res = await pimApi.deleteAttributeMapping(row.id)
        if (res.code === 2000) {
            ElMessage.success('删除成功')
            loadMappings()
        } else {
            ElMessage.error(res.msg || '删除失败')
        }
    } catch {
        // 取消
    }
}

onMounted(() => {
    loadShops()
    loadMappings()
})
</script>

<style lang="scss" scoped>
.pim-settings-page {
    padding: 12px 16px;
}

.tab-toolbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 12px;
}

.toolbar-left,
.toolbar-right {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}
</style>
