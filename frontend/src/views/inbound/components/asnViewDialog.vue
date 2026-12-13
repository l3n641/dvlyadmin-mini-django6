<template>
    <LyDialog
        v-model="visible"
        title="查看到货通知书"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        bodyPadding="16px"
        width="980px"
        @closed="handleDialogClosed"
        @onChangeFullScreen="handleChangeFullScreen"
    >
        <div v-loading="loading" class="print-area">
            <div v-if="viewData" class="asn-print-sheet">
                <div class="sheet-header">
                    <div>
                        <div class="sheet-title">到货通知书 (ASN)</div>
                        <div class="sheet-code">单号：{{ viewData.asn.asn_code }}</div>
                    </div>
                    <el-tag :type="statusTag.type" size="large">{{ statusTag.label }}</el-tag>
                </div>

                <el-descriptions :column="2" border size="small" class="info-desc">
                    <el-descriptions-item label="供应商">{{ viewData.supplier_detail.supplier_name || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="收货仓库">{{ viewData.warehouse_detail.warehouse_name || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="供应商地址">
                        {{ [viewData.supplier_detail.supplier_city, viewData.supplier_detail.supplier_address].filter(Boolean).join(' ') || '-' }}
                    </el-descriptions-item>
                    <el-descriptions-item label="仓库地址">
                        {{ [viewData.warehouse_detail.warehouse_city, viewData.warehouse_detail.warehouse_address].filter(Boolean).join(' ') || '-' }}
                    </el-descriptions-item>
                    <el-descriptions-item label="供应商联系方式">{{ viewData.supplier_detail.supplier_contact || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="仓库联系方式">{{ viewData.warehouse_detail.warehouse_contact || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="总重量(kg)">{{ Number(viewData.asn.total_weight || 0).toFixed(4) }}</el-descriptions-item>
                    <el-descriptions-item label="总体积(m³)">{{ Number(viewData.asn.total_volume || 0).toFixed(4) }}</el-descriptions-item>
                    <el-descriptions-item label="总成本">{{ Number(viewData.asn.total_cost || 0).toFixed(2) }}</el-descriptions-item>
                    <el-descriptions-item label="创建人">{{ viewData.asn.creater || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="创建时间" :span="2">{{ viewData.asn.create_datetime || '-' }}</el-descriptions-item>
                </el-descriptions>

                <el-table :data="viewData.asn_detail" border size="small" style="width: 100%; margin-top: 14px">
                    <el-table-column type="index" label="#" width="46" align="center" />
                    <el-table-column prop="goods_code" label="商品编码" min-width="140" />
                    <el-table-column label="商品主图" width="84" align="center">
                        <template #default="{ row }">
                            <ly-image
                                v-if="row.goods_image"
                                :src="row.goods_image"
                                :preview-src-list="[row.goods_image]"
                                fit="cover"
                                preview-teleported
                                hide-on-click-modal
                                style="width: 40px; height: 40px; border-radius: 4px; display: inline-block;"
                            />
                            <span v-else style="color: #909399; font-size: 12px;">暂无</span>
                        </template>
                    </el-table-column>
                    <el-table-column prop="goods_desc" label="商品描述" min-width="150" show-overflow-tooltip />
                    <el-table-column label="进货价格" width="95" align="right">
                        <template #default="{ row }">
                            {{ Number(row.purchase_price || 0).toFixed(2) }}
                        </template>
                    </el-table-column>
                    <el-table-column prop="goods_qty" label="通知数量" width="90" align="right" />
                    <el-table-column prop="goods_actual_qty" label="实到数量" width="90" align="right" />
                    <el-table-column label="成本小计" width="95" align="right">
                        <template #default="{ row }">
                            {{ Number(row.goods_cost || 0).toFixed(2) }}
                        </template>
                    </el-table-column>
                    <el-table-column prop="sorted_qty" label="已入库" width="80" align="right" />
                    <el-table-column prop="goods_shortage_qty" label="短少" width="75" align="right" />
                    <el-table-column prop="goods_more_qty" label="多到" width="75" align="right" />
                    <el-table-column prop="goods_damage_qty" label="破损" width="75" align="right" />
                    <el-table-column prop="goods_weight" label="重量(kg)" width="95" align="right" />
                    <el-table-column prop="goods_volume" label="体积(m³)" width="95" align="right" />
                </el-table>
            </div>
        </div>

        <template #footer>
            <el-button @click="visible = false">关闭</el-button>
            <el-button type="primary" icon="Printer" @click="handlePrint">打印</el-button>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import LyDialog from '@/components/dialog/dialog.vue'
import { useSiteThemeStore } from '@/store/siteTheme'
import type { Id } from '@/types/api'
import api, { ASN_STATUS_MAP, type AsnViewPrintData } from '../api'

const siteThemeStore = useSiteThemeStore()
const emit = defineEmits(['closed'])

const visible = ref(false)
const loading = ref(false)
const isFullScreen = ref(false)
const viewData = ref<AsnViewPrintData | null>(null)

const ismobile = computed(() => siteThemeStore.ismobile)

const statusTag = computed(() => {
    const status = viewData.value?.asn?.asn_status || 1
    return ASN_STATUS_MAP[status] || { label: '未知', type: 'info' as const }
})

function handleChangeFullScreen(fullscreen: boolean) {
    isFullScreen.value = fullscreen
}

const open = async (id: Id) => {
    visible.value = true
    loading.value = true
    viewData.value = null
    try {
        const res = await api.asnViewPrint(id)
        if (res.code === 2000) {
            viewData.value = res.data
        } else {
            ElMessage.error(res.msg || '获取详情失败')
        }
    } finally {
        loading.value = false
    }
}

const handlePrint = () => {
    window.print()
}

const handleDialogClosed = () => {
    emit('closed')
}

defineExpose({
    open,
})
</script>

<style lang="scss" scoped>
.sheet-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
}

.sheet-title {
    font-size: 18px;
    font-weight: 700;
}

.sheet-code {
    font-size: 13px;
    color: var(--el-text-color-secondary);
    margin-top: 2px;
}
</style>
