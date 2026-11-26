import type { ContentMessage } from '@/shared/messages'
import type { CollectResult } from '@/shared/types'

chrome.runtime.onMessage.addListener((message: ContentMessage, _sender, sendResponse) => {
  if (message?.type === 'COLLECT_PAGE') {
    const requestId = `collect_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`

    let resolved = false
    const cleanup = () => {
      window.removeEventListener('message', onMessage)
      clearTimeout(timer)
    }

    const onMessage = (event: MessageEvent) => {
      if (
        event.source === window &&
        event.data?.type === 'VOVA_COLLECT_RESPONSE' &&
        event.data?.requestId === requestId
      ) {
        resolved = true
        cleanup()
        sendResponse(event.data.result as CollectResult)
      }
    }

    const timer = setTimeout(() => {
      if (!resolved) {
        cleanup()
        sendResponse({
          ok: false,
          error: '采集脚本响应超时，请刷新页面后重试',
        } satisfies CollectResult)
      }
    }, 5000)

    window.addEventListener('message', onMessage)
    window.postMessage({ type: 'VOVA_COLLECT_REQUEST', requestId }, '*')

    return true // 保持异步消息通道开启
  }
  return false
})
