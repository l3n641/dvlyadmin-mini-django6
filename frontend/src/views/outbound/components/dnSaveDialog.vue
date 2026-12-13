<template>
    <LyDialog
        v-model="visible"
        :title="titleMap[mode]"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        :bodyPadding="10"
        width="1100px"
        @closed="handleDialogClosed"
        @onChangeFullScreen="handleChangeFullScreen"
    >
        <div class="dialog-content">
            <el-form
                ref="dialogFormRef"
                :model="formData"
                :rules="currentRules"
                label-width="110px"
                class="dn-form"
            >
                <el-row :gutter="16">
                    <el-col :xs="24" :sm="12">
                        <el-form-item label="发货单号" prop="dn_code">
                            <el-input
                                v-model.trim="formData.dn_code"
                                :disabled="mode === 'edit'"
                                placeholder="留空自动生成 (DN+日期+流水)"
                                clearable
                            />
                        </el-form-item>
                    </el-col>
                    <el-col :xs="24" :sm="12">
                        <el-form-item label="客户" prop="customer">
                            <el-select
                                v-model="formData.customer"
                                filterable
                                allow-create
                                default-first-option
                                clearable
                                placeholder="请选择或输入客户名称"
                                style="width: 100%"
                            >
                                <el-option
                                    v-for="item in customerList"
                                    :key="item.id"
                                    :label="item.customer_city ? `${item.customer_name} (${item.customer_city})` : item.customer_name"
                                    :value="item.customer_name"
                                />
                            </el-select>
                        </el-form-item>
                    </el-col>
                </el-row>

                <div class="items-header">
                    <span class="items-title">产品明细（支持添加多个产品）</span>
                    <el-button type="primary" plain size="small" icon="Plus" @click="addProductRow">
                        添加更多产品
                    </el-button>
                </div>

                <el-table :data="formData.items" border size="small" style="width: 100%" max-height="340">
                    <el-table-column type="index" label="#" width="44" align="center" />
                    <el-table-column label="商品编码" min-width="210">
                        <template #default="{ row }">
                            <el-select
                                v-model="row.goods_code"
                                filterable
                                remote
                                remote-show-suffix
                                clearable
                                :remote-method="handleGoodsRemoteSearch"
                                :loading="goodsSearchLoading"
                                placeholder="输入商品编码或描述搜索"
                                style="width: 100%"
                                @visible-change="onDropdownVisibleChange"
                                @change="onGoodsChange(row)"
                            >
                                <el-option
                                    v-for="g in getRowSelectOptions(row)"
                                    :key="g.goods_code"
                                    :label="`${g.goods_code}${g.goods_desc ? ' - ' + g.goods_desc : ''}`"
                                    :value="g.goods_code"
                                />
                            </el-select>
                        </template>
                    </el-table-column>
                    <el-table-column label="商品主图" width="80" align="center">
                        <template #default="{ row }">
                            <ly-image
                                v-if="getRowImage(row)"
                                :src="getRowImage(row)"
                                :preview-src-list="[getRowImage(row)]"
                                fit="cover"
                                preview-teleported
                                hide-on-click-modal
                                style="width: 42px; height: 42px; border-radius: 4px; display: inline-block;"
                            />
                            <span v-else style="color: #909399; font-size: 12px;">暂无</span>
                        </template>
                    </el-table-column>
                    <el-table-column label="商品描述" min-width="130" show-overflow-tooltip>
                        <template #default="{ row }">
                            <span>{{ getGoodsInfo(row.goods_code)?.goods_desc || '-' }}</span>
                        </template>
                    </el-table-column>
                    <el-table-column label="可下单/现有" width="105" align="center">
                        <template #default="{ row }">
                            <span v-if="row.goods_code">
                                <el-tag
                                    :type="(getGoodsInfo(row.goods_code)?.can_order_stock || 0) >= row.goods_qty ? 'success' : 'warning'"
                                    size="small"
                                >
                                    {{ getGoodsInfo(row.goods_code)?.can_order_stock ?? 0 }} / {{ getGoodsInfo(row.goods_code)?.on_hand_stock ?? 0 }}
                                </el-tag>
                            </span>
                            <span v-else>-</span>
                        </template>
                    </el-table-column>
                    <el-table-column label="销售单价" width="140" align="center">
                        <template #default="{ row }">
                            <el-input-number
                                v-model="row.sale_price"
                                :min="0"
                                :max="99999999"
                                :precision="2"
                                :step="1"
                                controls-position="right"
                                size="small"
                                style="width: 118px"
                            />
                        </template>
                    </el-table-column>
                    <el-table-column label="订单数量" width="135" align="center">
                        <template #default="{ row }">
                            <el-input-number
                                v-model="row.goods_qty"
                                :min="1"
                                :max="9999999"
                                :precision="0"
                                controls-position="right"
                                size="small"
                                style="width: 112px"
                            />
                        </template>
                    </el-table-column>
                    <el-table-column label="小计金额" width="95" align="right">
                        <template #default="{ row }">
                            {{ calcRowCost(row).toFixed(2) }}
                        </template>
                    </el-table-column>
                    <el-table-column label="小计重量(kg)" width="100" align="right">
                        <template #default="{ row }">
                            {{ calcRowWeight(row).toFixed(4) }}
                        </template>
                    </el-table-column>
                    <el-table-column label="小计体积(m³)" width="100" align="right">
                        <template #default="{ row }">
                            {{ calcRowVolume(row).toFixed(4) }}
                        </template>
                    </el-table-column>
                    <el-table-column label="操作" width="66" align="center" fixed="right">
                        <template #default="{ $index }">
                            <el-button
                                type="danger"
                                link
                                size="small"
                                icon="Delete"
                                :disabled="formData.items.length <= 1"
                                @click="removeProductRow($index)"
                            />
                        </template>
                    </el-table-column>
                </el-table>

                <div class="items-summary">
                    <span>共 <b>{{ validItemCount }}</b> 项产品</span>
                    <span>合计数量：<b>{{ totalQty }}</b></span>
                    <span>总重量：<b>{{ totalWeight.toFixed(4) }}</b> kg</span>
                    <span>总体积：<b>{{ totalVolume.toFixed(4) }}</b> m³</span>
                    <span>预估总金额：<b>{{ totalCost.toFixed(2) }}</b></span>
                </div>
            </el-form>
        </div>

        <template #footer>
            <el-button @click="handleCancel" :disabled="loading">取消</el-button>
            <el-button type="primary" @click="handleSave" :loading="loading">保存</el-button>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { ref, computed, nextTick, onBeforeUnmount } from 'vue'
import type { FormInstance, FormRules } from 'element-plus'
import { ElMessage } from 'element-plus'
import LyDialog from '@/components/dialog/dialog.vue'
import { useSiteThemeStore } from '@/store/siteTheme'
import api, {
    type DnListItem,
    type DnProductFormItem,
    type OutboundCustomerOption,
    type OutboundGoodsOption,
} from '../api'

const siteThemeStore = useSiteThemeStore()
const emit = defineEmits(['refresh', 'closed'])

const visible = ref(false)
const loading = ref(false)
const mode = ref<'add' | 'edit'>('add')
const isFullScreen = ref(false)
const dialogFormRef = ref<FormInstance | null>(null)

const ismobile = computed(() => siteThemeStore.ismobile)

const titleMap = {
    add: '新增发货单',
    edit: '编辑发货单',
}

const customerList = ref<OutboundCustomerOption[]>([])
const defaultGoodsOptions = ref<OutboundGoodsOption[]>([])
const searchResultOptions = ref<OutboundGoodsOption[]>([])
const goodsCacheMap = ref<Record<string, OutboundGoodsOption>>({})
const goodsSearchLoading = ref(false)
let searchTimer: ReturnType<typeof setTimeout> | null = null
let searchSeq = 0

const formData = ref<{
    id?: string | number
    dn_code: string
    customer: string
    items: DnProductFormItem[]
}>({
    dn_code: '',
    customer: '',
    items: [{ goods_code: '', goods_qty: 1, sale_price: 0, goods_image: '' }],
})

const currentRules = computed<FormRules>(() => ({
    customer: [{ required: true, message: '请选择或输入客户名称', trigger: 'change' }],
}))

const cacheGoodsOptions = (items: OutboundGoodsOption[]) => {
    if (!items.length) return
    const nextMap = { ...goodsCacheMap.value }
    for (const item of items) {
        if (item.goods_code) {
            nextMap[item.goods_code] = item
        }
    }
    goodsCacheMap.value = nextMap
}

const getGoodsInfo = (code: string) => goodsCacheMap.value[code]

const getRowSelectOptions = (row: DnProductFormItem): OutboundGoodsOption[] => {
    const base = searchResultOptions.value
    if (!row.goods_code || base.some((item) => item.goods_code === row.goods_code)) {
        return base
    }
    const cached = getGoodsInfo(row.goods_code)
    if (cached) {
        return [cached, ...base]
    }
    return [
        {
            id: row.goods_code,
            goods_code: row.goods_code,
            goods_desc: '',
            goods_weight: 0,
            unit_volume: 0,
            goods_cost: 0,
            goods_price: 0,
            goods_unit: '',
            goods_supplier: '',
            goods_image: row.goods_image || '',
        },
        ...base,
    ]
}

const getRowImage = (row: DnProductFormItem) => {
    return row.goods_image || getGoodsInfo(row.goods_code)?.goods_image || ''
}

const calcRowWeight = (row: DnProductFormItem) => {
    const g = getGoodsInfo(row.goods_code)
    if (!g) return 0
    return ((g.goods_weight || 0) * (row.goods_qty || 0)) / 1000
}

const calcRowVolume = (row: DnProductFormItem) => {
    const g = getGoodsInfo(row.goods_code)
    if (!g) return 0
    return (g.unit_volume || 0) * (row.goods_qty || 0)
}

const calcRowCost = (row: DnProductFormItem) => {
    if (!row.goods_code) return 0
    return (Number(row.sale_price) || 0) * (Number(row.goods_qty) || 0)
}

const validItemCount = computed(() => formData.value.items.filter((i) => i.goods_code).length)
const totalQty = computed(() => formData.value.items.reduce((sum, i) => sum + (Number(i.goods_qty) || 0), 0))
const totalWeight = computed(() => formData.value.items.reduce((sum, i) => sum + calcRowWeight(i), 0))
const totalVolume = computed(() => formData.value.items.reduce((sum, i) => sum + calcRowVolume(i), 0))
const totalCost = computed(() => formData.value.items.reduce((sum, i) => sum + calcRowCost(i), 0))

function handleChangeFullScreen(fullscreen: boolean) {
    isFullScreen.value = fullscreen
}

const addProductRow = () => {
    formData.value.items.push({ goods_code: '', goods_qty: 1, sale_price: 0, goods_image: '' })
}

const removeProductRow = (index: number) => {
    if (formData.value.items.length <= 1) return
    formData.value.items.splice(index, 1)
}

const clearSearchTimer = () => {
    if (searchTimer) {
        clearTimeout(searchTimer)
        searchTimer = null
    }
}

const handleGoodsRemoteSearch = (query: string) => {
    clearSearchTimer()
    const keyword = query.trim()
    if (!keyword) {
        searchSeq += 1
        goodsSearchLoading.value = false
        searchResultOptions.value = defaultGoodsOptions.value
        return
    }
    searchTimer = setTimeout(async () => {
        const currentSeq = ++searchSeq
        goodsSearchLoading.value = true
        try {
            const res = await api.goodsSearch({ keyword, limit: 30 })
            if (currentSeq !== searchSeq) return
            if (res.code === 2000 && Array.isArray(res.data)) {
                cacheGoodsOptions(res.data)
                searchResultOptions.value = res.data
            }
        } finally {
            if (currentSeq === searchSeq) {
                goodsSearchLoading.value = false
            }
        }
    }, 250)
}

const onDropdownVisibleChange = (dropdownVisible: boolean) => {
    if (dropdownVisible) {
        clearSearchTimer()
        searchSeq += 1
        goodsSearchLoading.value = false
        searchResultOptions.value = defaultGoodsOptions.value
    }
}

const getDefaultSalePrice = (code: string) => {
    const g = getGoodsInfo(code)
    if (!g) return 0
    return (g.goods_price || 0) > 0 ? Number(g.goods_price) : Number(g.goods_cost || 0)
}

const onGoodsChange = (row: DnProductFormItem) => {
    const g = getGoodsInfo(row.goods_code)
    row.goods_image = g?.goods_image || ''
    row.sale_price = row.goods_code ? getDefaultSalePrice(row.goods_code) : 0
    if (!row.goods_qty || row.goods_qty < 1) {
        row.goods_qty = 1
    }
}

const loadOptions = async (preloadCodes: string[] = []) => {
    const tasks: Promise<unknown>[] = [
        api.outboundOptions({ include_drivers: 0, include_goods: 0 }).then((res) => {
            if (res.code === 2000 && res.data) {
                customerList.value = res.data.customer_list || []
            }
        }),
        api.goodsSearch({ limit: 20 }).then((res) => {
            if (res.code === 2000 && Array.isArray(res.data)) {
                cacheGoodsOptions(res.data)
                defaultGoodsOptions.value = res.data
                searchResultOptions.value = res.data
            }
        }),
    ]
    const uniqueCodes = Array.from(new Set(preloadCodes.filter(Boolean)))
    if (uniqueCodes.length > 0) {
        tasks.push(
            api.goodsSearch({ goods_codes: uniqueCodes.join(','), limit: Math.min(uniqueCodes.length, 100) }).then((res) => {
                if (res.code === 2000 && Array.isArray(res.data)) {
                    cacheGoodsOptions(res.data)
                }
            })
        )
    }
    await Promise.all(tasks)
}

const open = async (item: DnListItem | null = null, modeType: 'add' | 'edit' = 'add') => {
    mode.value = modeType
    visible.value = true
    await nextTick()

    const preloadCodes =
        item && modeType === 'edit' && Array.isArray(item.details)
            ? item.details.map((d) => d.goods_code)
            : []
    await loadOptions(preloadCodes)

    if (item && modeType === 'edit') {
        const items: DnProductFormItem[] =
            Array.isArray(item.details) && item.details.length > 0
                ? item.details.map((d) => ({
                      goods_code: d.goods_code,
                      goods_qty: d.goods_qty,
                      sale_price: Number(d.sale_price ?? getDefaultSalePrice(d.goods_code)),
                      goods_image: d.goods_image || getGoodsInfo(d.goods_code)?.goods_image || '',
                  }))
                : [{ goods_code: '', goods_qty: 1, sale_price: 0, goods_image: '' }]
        formData.value = {
            id: item.id,
            dn_code: item.dn_code,
            customer: item.customer,
            items,
        }
    } else {
        formData.value = {
            dn_code: '',
            customer: '',
            items: [{ goods_code: '', goods_qty: 1, sale_price: 0, goods_image: '' }],
        }
    }
}

onBeforeUnmount(() => {
    clearSearchTimer()
})

const handleDialogClosed = () => {
    clearSearchTimer()
    emit('closed')
}

const handleCancel = () => {
    visible.value = false
}

const handleSave = async () => {
    if (!dialogFormRef.value) return
    try {
        await dialogFormRef.value.validate()
    } catch {
        ElMessage.warning('请检查表单必填项')
        return
    }

    const validItems = formData.value.items.filter((i) => i.goods_code && i.goods_qty > 0)
    if (validItems.length === 0) {
        ElMessage.warning('请至少添加一条有效的产品明细')
        return
    }
    const hasIncompleteRow = formData.value.items.some((i) => !i.goods_code || !i.goods_qty || i.goods_qty <= 0)
    if (hasIncompleteRow) {
        ElMessage.warning('请完善所有产品明细行的商品编码和数量，或删除多余空行')
        return
    }
    const hasInvalidPrice = formData.value.items.some(
        (i) => i.sale_price === undefined || i.sale_price === null || Number.isNaN(Number(i.sale_price)) || Number(i.sale_price) < 0
    )
    if (hasInvalidPrice) {
        ElMessage.warning('请输入有效的销售单价（不能小于 0）')
        return
    }

    try {
        loading.value = true
        const payload = {
            ...(mode.value === 'edit' ? { id: formData.value.id } : {}),
            dn_code: formData.value.dn_code,
            customer: formData.value.customer,
            items: validItems.map((i) => ({
                goods_code: i.goods_code,
                goods_qty: i.goods_qty,
                sale_price: Number(i.sale_price ?? 0),
                goods_image: getRowImage(i),
            })),
        }
        const res = mode.value === 'add' ? await api.dnAdd(payload) : await api.dnEdit(payload)
        if (res.code === 2000) {
            ElMessage.success(res.msg || '保存成功')
            visible.value = false
            emit('refresh')
        } else {
            ElMessage.error(res.msg || '保存失败')
        }
    } finally {
        loading.value = false
    }
}

defineExpose({
    open,
})
</script>

<style lang="scss" scoped>
.items-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin: 8px 0 10px;
}

.items-title {
    font-size: 14px;
    font-weight: 600;
    color: var(--el-text-color-primary);
}

.items-summary {
    display: flex;
    flex-wrap: wrap;
    gap: 20px;
    margin-top: 12px;
    padding: 10px 14px;
    background: var(--el-fill-color-light);
    border-radius: 4px;
    font-size: 13px;
    color: var(--el-text-color-regular);

    b {
        color: var(--el-color-primary);
    }
}
</style>
