<template>
    <LyDialog
        v-model="visible"
        title="装车发货"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        :bodyPadding="10"
        width="520px"
        @closed="handleDialogClosed"
        @onChangeFullScreen="handleChangeFullScreen"
    >
        <el-form
            ref="formRef"
            :model="formData"
            :rules="rules"
            label-width="95px"
        >
            <el-form-item label="发货单号">
                <el-input :model-value="dnInfo?.dn_code" disabled />
            </el-form-item>
            <el-form-item label="收货客户">
                <el-input :model-value="dnInfo?.customer" disabled />
            </el-form-item>
            <el-form-item label="派送司机" prop="driver">
                <el-select
                    v-model="formData.driver"
                    filterable
                    allow-create
                    default-first-option
                    clearable
                    placeholder="请选择或输入司机姓名"
                    style="width: 100%"
                >
                    <el-option
                        v-for="item in driverList"
                        :key="item.id"
                        :label="formatDriverLabel(item)"
                        :value="item.driver_name"
                    />
                </el-select>
            </el-form-item>
            <el-form-item v-if="selectedDriverInfo" label="司机信息">
                <div class="driver-meta">
                    <span>车牌号：<b>{{ selectedDriverInfo.license_plate || '-' }}</b></span>
                    <span>联系电话：<b>{{ selectedDriverInfo.contact || '-' }}</b></span>
                </div>
            </el-form-item>
        </el-form>

        <template #footer>
            <el-button @click="visible = false" :disabled="loading">取消</el-button>
            <el-button type="primary" @click="handleSubmit" :loading="loading">确认装车发货</el-button>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import type { FormInstance, FormRules } from 'element-plus'
import { ElMessage } from 'element-plus'
import LyDialog from '@/components/dialog/dialog.vue'
import { useSiteThemeStore } from '@/store/siteTheme'
import api, { type DnListItem, type OutboundDriverOption } from '../api'

const siteThemeStore = useSiteThemeStore()
const emit = defineEmits(['refresh', 'closed'])

const visible = ref(false)
const loading = ref(false)
const isFullScreen = ref(false)
const formRef = ref<FormInstance | null>(null)
const dnInfo = ref<DnListItem | null>(null)
const driverList = ref<OutboundDriverOption[]>([])

const formData = ref({
    driver: '',
})

const rules: FormRules = {
    driver: [{ required: true, message: '请选择或输入派送司机', trigger: 'change' }],
}

const ismobile = computed(() => siteThemeStore.ismobile)

const selectedDriverInfo = computed(() =>
    driverList.value.find((d) => d.driver_name === formData.value.driver)
)

const formatDriverLabel = (item: OutboundDriverOption) => {
    const parts = [item.driver_name]
    if (item.license_plate) parts.push(item.license_plate)
    if (item.contact) parts.push(item.contact)
    return parts.join(' - ')
}

function handleChangeFullScreen(fullscreen: boolean) {
    isFullScreen.value = fullscreen
}

const open = async (row: DnListItem) => {
    dnInfo.value = row
    formData.value.driver = ''
    visible.value = true
    const res = await api.outboundOptions({ include_customers: 0, include_goods: 0 })
    if (res.code === 2000 && res.data) {
        driverList.value = res.data.driver_list || []
        if (driverList.value.length > 0 && !formData.value.driver) {
            formData.value.driver = driverList.value[0].driver_name
        }
    }
}

const handleSubmit = async () => {
    if (!formRef.value || !dnInfo.value) return
    try {
        await formRef.value.validate()
    } catch {
        return
    }
    try {
        loading.value = true
        const res = await api.dnDispatch(dnInfo.value.id, formData.value.driver.trim())
        if (res.code === 2000) {
            ElMessage.success(res.msg || '装车发货成功')
            visible.value = false
            emit('refresh')
        } else {
            ElMessage.error(res.msg || '装车发货失败')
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
.driver-meta {
    display: flex;
    gap: 20px;
    font-size: 13px;
    color: var(--el-text-color-regular);
}
</style>
