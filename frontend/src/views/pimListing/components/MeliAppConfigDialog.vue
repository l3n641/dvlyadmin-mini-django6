<template>
    <LyDialog
        v-model="visible"
        title="Mercado Libre OAuth 应用配置"
        :fullscreen="ismobile ? true : isFullScreen"
        :append-to-body="true"
        :bodyPadding="24"
        width="640px"
        :showFullScreen="false"
        @closed="handleClosed"
        @onChangeFullScreen="(val) => (isFullScreen = val)"
    >
        <div class="meli-config-body" v-loading="loadingConfig">
            <div class="config-guide-box">
                <el-icon class="guide-icon" :size="18"><InfoFilled /></el-icon>
                <div class="guide-text">
                    请先在
                    <a
                        href="https://developers.mercadolivre.com.br/devcenter"
                        target="_blank"
                        rel="noopener noreferrer"
                    >
                        Mercado Libre DevCenter
                    </a>
                    创建应用，获取 <strong>App ID</strong> 与 <strong>Client Secret</strong>，并将下方回调地址（Redirect URI）填入应用后台的
                    <strong>Redirect URI</strong> 配置中。
                </div>
            </div>

            <el-form
                ref="formRef"
                :model="formData"
                :rules="rules"
                label-width="145px"
                label-position="left"
            >
                <el-form-item label="App ID (client_id)" prop="app_id">
                    <el-input
                        v-model.trim="formData.app_id"
                        placeholder="请输入 Mercado Libre 应用 App ID"
                        clearable
                    />
                </el-form-item>

                <el-form-item label="Client Secret" prop="client_secret">
                    <el-input
                        v-model.trim="formData.client_secret"
                        type="password"
                        show-password
                        :placeholder="
                            existingConfig?.has_client_secret
                                ? `已配置（${existingConfig.client_secret_masked}），留空则保持原密钥不变`
                                : '请输入应用 Client Secret'
                        "
                        clearable
                    />
                </el-form-item>

                <el-form-item label="回调地址 (Redirect URI)" prop="redirect_uri">
                    <div class="redirect-input-row">
                        <el-input
                            v-model.trim="formData.redirect_uri"
                            :placeholder="existingConfig?.default_redirect_uri || 'https://你的域名/api/pim/oauth/mercado/callback/'"
                            clearable
                        />
                        <el-button :icon="CopyDocument" @click="copyEffectiveRedirectUri">
                            复制
                        </el-button>
                    </div>
                    <div class="field-hint">
                        留空时默认使用：<code>{{ existingConfig?.default_redirect_uri || '-' }}</code>（生产环境请确保使用 HTTPS 域名并已在 DevCenter 注册）。
                    </div>
                </el-form-item>

                <el-form-item label="启用 PKCE (S256)" prop="use_pkce">
                    <div class="pkce-row">
                        <el-switch
                            v-model="formData.use_pkce"
                            style="--el-switch-on-color: #22c55e"
                        />
                        <span class="pkce-tip">
                            推荐开启；需与 Mercado Libre DevCenter 应用中的 PKCE 开关保持一致
                        </span>
                    </div>
                </el-form-item>
            </el-form>
        </div>

        <template #footer>
            <div class="config-footer">
                <el-button @click="visible = false" :disabled="saving">取消</el-button>
                <el-button type="primary" :loading="saving" @click="handleSave">保存配置</el-button>
            </div>
        </template>
    </LyDialog>
</template>

<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import type { FormInstance, FormRules } from 'element-plus'
import { ElMessage } from 'element-plus'
import { CopyDocument, InfoFilled } from '@element-plus/icons-vue'
import LyDialog from '@/components/dialog/dialog.vue'
import { useSiteThemeStore } from '@/store/siteTheme'
import pimApi, { type MeliOAuthConfig } from '../api'

const emit = defineEmits<{
    (e: 'saved', cfg: MeliOAuthConfig): void
    (e: 'closed'): void
}>()

const siteThemeStore = useSiteThemeStore()
const ismobile = computed(() => siteThemeStore.ismobile)

const visible = ref(false)
const isFullScreen = ref(false)
const loadingConfig = ref(false)
const saving = ref(false)
const formRef = ref<FormInstance | null>(null)
const existingConfig = ref<MeliOAuthConfig | null>(null)

const formData = ref({
    app_id: '',
    client_secret: '',
    redirect_uri: '',
    use_pkce: true,
})

const rules = computed<FormRules>(() => ({
    app_id: [{ required: true, message: '请填写 Mercado Libre App ID', trigger: 'blur' }],
    client_secret: [
        {
            validator: (_rule, value, callback) => {
                if (!value?.trim() && !existingConfig.value?.has_client_secret) {
                    callback(new Error('首次配置请填写 Client Secret'))
                } else {
                    callback()
                }
            },
            trigger: 'blur',
        },
    ],
}))

const open = async () => {
    visible.value = true
    loadingConfig.value = true
    try {
        const res = await pimApi.getMeliOAuthConfig()
        if (res.code === 2000 && res.data) {
            existingConfig.value = res.data
            formData.value = {
                app_id: res.data.app_id || '',
                client_secret: '',
                redirect_uri: res.data.custom_redirect_uri || '',
                use_pkce: res.data.use_pkce !== undefined ? Boolean(res.data.use_pkce) : true,
            }
        }
    } finally {
        loadingConfig.value = false
    }
    await nextTick()
    formRef.value?.clearValidate()
}

const copyEffectiveRedirectUri = async () => {
    const uri = formData.value.redirect_uri.trim() || existingConfig.value?.default_redirect_uri || ''
    if (!uri) return
    try {
        await navigator.clipboard.writeText(uri)
        ElMessage.success('已复制回调地址，请粘贴到 Mercado Libre DevCenter')
    } catch {
        ElMessage.info(`请手动复制：${uri}`)
    }
}

const handleSave = async () => {
    if (!formRef.value) return
    try {
        await formRef.value.validate()
    } catch {
        return
    }
    saving.value = true
    try {
        const res = await pimApi.saveMeliOAuthConfig({
            app_id: formData.value.app_id.trim(),
            client_secret: formData.value.client_secret.trim() || undefined,
            redirect_uri: formData.value.redirect_uri.trim(),
            use_pkce: formData.value.use_pkce,
        })
        if (res.code === 2000 && res.data) {
            ElMessage.success(res.msg || '保存成功')
            visible.value = false
            emit('saved', res.data)
        } else {
            ElMessage.error(res.msg || '保存失败')
        }
    } finally {
        saving.value = false
    }
}

const handleClosed = () => {
    emit('closed')
}

defineExpose({ open })
</script>

<style lang="scss" scoped>
.meli-config-body {
    padding: 4px 4px 0;
}

.config-guide-box {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 12px 14px;
    margin-bottom: 20px;
    background: #eef6ff;
    border: 1px solid #91caff;
    border-radius: 6px;
    font-size: 13px;
    line-height: 1.6;
    color: #1f2937;

    .guide-icon {
        color: #1677ff;
        flex-shrink: 0;
        margin-top: 2px;
    }

    a {
        color: #1677ff;
        font-weight: 500;
        text-decoration: none;

        &:hover {
            text-decoration: underline;
        }
    }
}

.redirect-input-row {
    display: flex;
    gap: 8px;
    width: 100%;
}

.field-hint {
    margin-top: 6px;
    font-size: 12px;
    color: #6b7280;
    line-height: 1.5;

    code {
        background: #f3f4f6;
        padding: 1px 5px;
        border-radius: 4px;
        color: #374151;
    }
}

.pkce-row {
    display: flex;
    align-items: center;
    gap: 10px;

    .pkce-tip {
        font-size: 12.5px;
        color: #6b7280;
    }
}

.config-footer {
    display: flex;
    justify-content: flex-end;
    gap: 10px;
}
</style>
