<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { formatErrorMessage, HttpError, login } from '@/shared/api'
import { clearLocal, DEFAULT_DOMAIN, getLocal, normalizeDomain, setLocal } from '@/shared/storage'

const form = reactive({
  domain: DEFAULT_DOMAIN,
  name: '',
  password: '',
})

const loading = ref(false)
const message = ref('')
const messageType = ref<'success' | 'error' | ''>('')
const loggedInUser = ref<{ name: string; userId: number | string; domain: string } | null>(null)

async function loadSettings() {
  const data = await getLocal(['domain', 'name', 'password', 'user_id'])
  if (data.domain) form.domain = data.domain
  if (data.name) form.name = data.name
  if (data.password) form.password = data.password

  if (data.name && data.user_id) {
    loggedInUser.value = {
      name: data.name,
      userId: data.user_id,
      domain: data.domain || DEFAULT_DOMAIN,
    }
  }
}

async function handleSave() {
  message.value = ''
  messageType.value = ''

  const domain = normalizeDomain(form.domain || DEFAULT_DOMAIN)
  form.domain = domain

  if (!form.name.trim()) {
    messageType.value = 'error'
    message.value = '请输入用户名'
    return
  }
  if (!form.password) {
    messageType.value = 'error'
    message.value = '请输入密码'
    return
  }

  loading.value = true
  try {
    const res = await login(domain, form.name.trim(), form.password)
    if (!res || !res.user_id) {
      throw new Error('登录响应缺少 user_id')
    }

    // 清空原有配置，写入新配置
    await clearLocal()
    await setLocal({
      domain,
      name: form.name.trim(),
      password: form.password,
      user_id: res.user_id,
    })

    loggedInUser.value = {
      name: form.name.trim(),
      userId: res.user_id,
      domain,
    }

    messageType.value = 'success'
    message.value = '配置保存成功，登录已验证！'
  } catch (err) {
    messageType.value = 'error'
    if (err instanceof HttpError) {
      const errDetail = formatErrorMessage((err.body as { message?: unknown } | null)?.message)
      message.value = `登录失败 (HTTP ${err.status}): ${errDetail || '服务器无响应或接口异常'}`
    } else {
      const msg = err instanceof Error ? err.message : String(err)
      message.value = `设置失败: ${msg}`
    }
  } finally {
    loading.value = false
  }
}

async function handleClear() {
  if (!confirm('确定要清除已保存的登录凭据吗？')) return
  await clearLocal()
  form.name = ''
  form.password = ''
  loggedInUser.value = null
  messageType.value = 'success'
  message.value = '已清除本地配置与凭据'
}

onMounted(() => {
  loadSettings()
})
</script>

<template>
  <div class="options-container">
    <div class="card">
      <header class="card-header">
        <h1>系统配置</h1>
        <p class="subtitle">刊登与采集系统服务端连接与身份认证</p>
      </header>

      <div v-if="loggedInUser" class="status-box logged-in">
        <div class="status-indicator"></div>
        <div class="status-content">
          <strong>当前已登录:</strong>
          <span>{{ loggedInUser.name }} (ID: {{ loggedInUser.userId }})</span>
          <div class="status-domain">服务器: {{ loggedInUser.domain }}</div>
        </div>
        <button class="btn btn-secondary btn-sm" @click="handleClear">退出登录</button>
      </div>

      <form class="config-form" @submit.prevent="handleSave">
        <div class="form-item">
          <label for="domain">服务器地址</label>
          <input
            id="domain"
            v-model="form.domain"
            type="text"
            placeholder="http://127.0.0.1:8000/"
            :disabled="loading"
          />
          <span class="hint">请确保以 / 结尾，例如 http://127.0.0.1:8000/</span>
        </div>

        <div class="form-item">
          <label for="username">用户名</label>
          <input
            id="username"
            v-model="form.name"
            type="text"
            autocomplete="username"
            placeholder="请输入系统账号"
            :disabled="loading"
          />
        </div>

        <div class="form-item">
          <label for="password">密码</label>
          <input
            id="password"
            v-model="form.password"
            type="password"
            autocomplete="current-password"
            placeholder="请输入密码"
            :disabled="loading"
          />
        </div>

        <div v-if="message" :class="['alert', messageType]">
          {{ message }}
        </div>

        <div class="actions">
          <button type="submit" class="btn btn-primary" :disabled="loading">
            <span v-if="loading">验证中...</span>
            <span v-else>保存并验证登录</span>
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<style scoped>
.options-container {
  min-height: 100vh;
  display: flex;
  justify-content: center;
  align-items: flex-start;
  padding: 40px 20px;
  background-color: #f3f4f6;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
  color: #1f2937;
  box-sizing: border-box;
}

.card {
  width: 100%;
  max-width: 600px;
  background: #ffffff;
  border-radius: 12px;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
  padding: 32px;
  box-sizing: border-box;
}

.card-header h1 {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
  color: #111827;
}

.card-header .subtitle {
  margin: 6px 0 20px 0;
  font-size: 13px;
  color: #6b7280;
}

.status-box {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  border-radius: 8px;
  margin-bottom: 24px;
}

.status-box.logged-in {
  background-color: #ecfdf5;
  border: 1px solid #a7f3d0;
}

.status-indicator {
  width: 10px;
  height: 10px;
  background-color: #10b981;
  border-radius: 50%;
  margin-right: 12px;
  flex-shrink: 0;
}

.status-content {
  flex: 1;
  font-size: 13px;
  color: #065f46;
}

.status-domain {
  font-size: 12px;
  color: #047857;
  margin-top: 2px;
}

.config-form {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.form-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.form-item label {
  font-size: 14px;
  font-weight: 500;
  color: #374151;
}

.form-item input {
  padding: 10px 12px;
  font-size: 14px;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  transition: border-color 0.15s, box-shadow 0.15s;
  outline: none;
}

.form-item input:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.15);
}

.form-item .hint {
  font-size: 12px;
  color: #9ca3af;
}

.alert {
  padding: 10px 14px;
  border-radius: 6px;
  font-size: 13px;
  line-height: 1.4;
  white-space: pre-wrap;
}

.alert.success {
  background-color: #f0fdf4;
  color: #15803d;
  border: 1px solid #bbf7d0;
}

.alert.error {
  background-color: #fef2f2;
  color: #b91c1c;
  border: 1px solid #fecaca;
}

.actions {
  margin-top: 10px;
  display: flex;
  justify-content: flex-end;
}

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 500;
  padding: 9px 18px;
  border-radius: 6px;
  cursor: pointer;
  border: none;
  transition: background-color 0.15s, opacity 0.15s;
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-primary {
  background-color: #2563eb;
  color: #ffffff;
}

.btn-primary:hover:not(:disabled) {
  background-color: #1d4ed8;
}

.btn-secondary {
  background-color: #ffffff;
  color: #4b5563;
  border: 1px solid #d1d5db;
}

.btn-secondary:hover:not(:disabled) {
  background-color: #f9fafb;
}

.btn-sm {
  padding: 5px 10px;
  font-size: 12px;
}
</style>
