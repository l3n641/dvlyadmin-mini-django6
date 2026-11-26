import { formatErrorMessage, HttpError, submitProduct } from '@/shared/api'
import type { RuntimeMessage, SubmitResult } from '@/shared/messages'

// 点击工具栏扩展图标时直接打开侧边栏
chrome.sidePanel?.setPanelBehavior({ openPanelOnActionClick: true }).catch(console.error)

function notify(title: string, message: string) {
  chrome.notifications.create('', {
    type: 'basic',
    iconUrl: chrome.runtime.getURL('img/icon.png'),
    title,
    message: message || ' ',
  })
}

/** 把产品信息发送到后端，并以系统通知的形式反馈结果 */
async function handleSubmit(url: string, payload: Extract<RuntimeMessage, { type: 'SUBMIT_PRODUCT' }>['payload']) {
  const title = String(payload.product?.title ?? payload.title ?? '')
  try {
    const res = await submitProduct(url, payload)
    if (res?.code === 'SUCCESS') {
      notify('采集成功:', title)
      return { ok: true, message: '采集成功' } satisfies SubmitResult
    }
    const reason = formatErrorMessage(res?.message)
    notify(`采集失败:${reason}`, title)
    return { ok: false, message: `采集失败: ${reason}` } satisfies SubmitResult
  } catch (err) {
    const detail =
      err instanceof HttpError
        ? formatErrorMessage((err.body as { message?: unknown } | null)?.message) || err.message
        : err instanceof Error
          ? err.message
          : String(err)
    notify(`服务器出错: ${title}`, detail)
    return { ok: false, message: `服务器出错: ${detail}` } satisfies SubmitResult
  }
}

chrome.runtime.onMessage.addListener((message: RuntimeMessage, _sender, sendResponse) => {
  if (message?.type === 'SUBMIT_PRODUCT') {
    handleSubmit(message.url, message.payload).then(sendResponse)
    return true // 异步响应
  }
  return false
})
