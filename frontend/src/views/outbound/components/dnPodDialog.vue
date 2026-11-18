<template>
    <LyDialog
        v-model="visible"
        title="签收回单 (POD)"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        :bodyPadding="10"
        width="820px"
        @closed="handleDialogClosed"
        @onChangeFullScreen="handleChangeFullScreen"
    >
        <div class="pod-header">
            <span>发货单号：<b>{{ dnInfo?.dn_code }}</b></span>
            <span>客户：<b>{{ dnInfo?.customer }}</b></span>
            <el-button type="primary" link size="small" @click="fillExpectedQty">全部按已发数量完好签收</el-button>
        </div>

        <el-table :data="podRows" border size="small" style="width: 100%" max-height="360">
            <el-table-column type="index" label="#" width="44" align="center" />
            <el-table-column prop="goods_code" label="商品编码" min-width="140" />
            <el-table-column label="商品主图" width="76" align="center">
                <template #default="{ row }">
                    <ly-image
                        v-if="row.goods_image"
                        :src="row.goods_image"
                        :preview-src-list="[row.goods_image]"
                        fit="cover"
                        preview-teleported
                        hide-on-click-modal
                        style="width: 38px; height: 38px; border-radius: 4px; display: inline-block;"
                    />
                    <span v-else style="color: #909399; font-size: 12px;">暂无</span>
                </template>
            </el-table-column>
            <el-table-column prop="goods_desc" label="商品描述" min-width="140" show-overflow-tooltip />
            <el-table-column prop="shipped_qty" label="已发货数量" width="100" align="right" />
            <el-table-column label="实际到货数量" width="150" align="center">
                <template #default="{ row }">
                    <el-input-number
                        v-model="row.delivery_actual_qty"
                        :min="0"
                        :max="9999999"
                        :precision="0"
                        controls-position="right"
                        size="small"
                        style="width: 122px"
                    />
                </template>
            </el-table-column>
            <el-table-column label="到货破损数量" width="150" align="center">
                <template #default="{ row }">
                    <el-input-number
                        v-model="row.delivery_damage_qty"
                        :min="0"
                        :max="row.delivery_actual_qty"
                        :precision="0"
                        controls-position="right"
                        size="small"
                        style="width: 122px"
                    />
                </template>
            </el-table-column>
            <el-table-column label="签收状态" width="130" align="center">
                <template #default="{ row }">
                    <el-tag
                        v-if="row.delivery_actual_qty === row.shipped_qty && row.delivery_damage_qty === 0"
                        type="success"
                        size="small"
                    >
                        完好签收
                    </el-tag>
                    <el-tag v-else-if="row.delivery_actual_qty < row.shipped_qty" type="danger" size="small">
                        短少 {{ row.shipped_qty - row.delivery_actual_qty }}
                    </el-tag>
                    <el-tag v-else-if="row.delivery_actual_qty > row.shipped_qty" type="warning" size="small">
                        多到 {{ row.delivery_actual_qty - row.shipped_qty }}
                    </el-tag>
                    <el-tag v-else type="danger" size="small">
                        破损 {{ row.delivery_damage_qty }}
                    </el-tag>
                </template>
            </el-table-column>
        </el-table>

        <template #footer>
            <el-button @click="visible = false" :disabled="loading">取消</el-button>
            <el-button type="primary" @click="handleSubmit" :loading="loading">确认签收回单</el-button>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import LyDialog from '@/components/dialog/dialog.vue'
import { useSiteThemeStore } from '@/store/siteTheme'
import api, { type DnListItem } from '../api'

interface PodRow {
    goods_code: string
    goods_desc: string
    goods_image?: string
    shipped_qty: number
    delivery_actual_qty: number
    delivery_damage_qty: number
}

const siteThemeStore = useSiteThemeStore()
const emit = defineEmits(['refresh', 'closed'])

const visible = ref(false)
const loading = ref(false)
const isFullScreen = ref(false)
const dnInfo = ref<DnListItem | null>(null)
const podRows = ref<PodRow[]>([])

const ismobile = computed(() => siteThemeStore.ismobile)

function handleChangeFullScreen(fullscreen: boolean) {
    isFullScreen.value = fullscreen
}

const open = (row: DnListItem) => {
    dnInfo.value = row
    podRows.value = (row.details || []).map((d) => {
        const shipped = d.intransit_qty > 0 ? d.intransit_qty : d.picked_qty || d.goods_qty
        return {
            goods_code: d.goods_code,
            goods_desc: d.goods_desc || '',
            goods_image: d.goods_image || '',
            shipped_qty: shipped,
            delivery_actual_qty: shipped,
            delivery_damage_qty: 0,
        }
    })
    visible.value = true
}

const fillExpectedQty = () => {
    podRows.value.forEach((r) => {
        r.delivery_actual_qty = r.shipped_qty
        r.delivery_damage_qty = 0
    })
}

const handleSubmit = async () => {
    if (!dnInfo.value) return
    for (const r of podRows.value) {
        if (r.delivery_actual_qty < 0) {
            ElMessage.warning(`商品 ${r.goods_code} 的实际到货数量不能小于 0`)
            return
        }
        if (r.delivery_damage_qty < 0 || r.delivery_damage_qty > r.delivery_actual_qty) {
            ElMessage.warning(`商品 ${r.goods_code} 的破损数量不能超过实际到货数量`)
            return
        }
    }

    try {
        loading.value = true
        const payload = podRows.value.map((r) => ({
            goods_code: r.goods_code,
            delivery_actual_qty: Number(r.delivery_actual_qty ?? 0),
            delivery_damage_qty: Number(r.delivery_damage_qty ?? 0),
        }))
        const res = await api.dnPod(dnInfo.value.id, payload)
        if (res.code === 2000) {
            ElMessage.success(res.msg || '签收回单成功')
            visible.value = false
            emit('refresh')
        } else {
            ElMessage.error(res.msg || '签收回单失败')
        }
    } finally {
        loading.value = false
    }
}

const handleDialogClosed = () => {
    emit('closed')
}

defineExpose({
    open,
})
</script>

<style lang="scss" scoped>
.pod-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
    font-size: 13px;
}
</style>
