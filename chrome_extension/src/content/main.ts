import { collectCurrentPage } from '@/collectors'
import { COLLECT_FN_NAME } from '@/shared/platforms'
import type { CollectResult } from '@/shared/types'

// 将采集函数挂载到页面 window 上，供 MAIN world 直接调用
;(window as unknown as Record<string, unknown>)[COLLECT_FN_NAME] = collectCurrentPage

// 监听来自 bridge (ISOLATED world) 的 postMessage 采集请求
window.addEventListener('message', (event) => {
  if (event.source !== window || !event.data || event.data.type !== 'VOVA_COLLECT_REQUEST') {
    return
  }

  let result: CollectResult
  try {
    result = collectCurrentPage()
  } catch (err) {
    const error = err instanceof Error ? err.message : String(err)
    result = { ok: false, error: `采集执行失败: ${error}` }
  }

  window.postMessage(
    {
      type: 'VOVA_COLLECT_RESPONSE',
      requestId: event.data.requestId,
      result,
    },
    '*',
  )
})
