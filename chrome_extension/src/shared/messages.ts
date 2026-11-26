import mainWorldScript from '@/content/main.ts?script&iife'
import type { CollectResult, ProductPayload } from './types'

/** 扩展页面（popup）发送给 background 的消息 */
export type RuntimeMessage = { type: 'SUBMIT_PRODUCT'; url: string; payload: ProductPayload }

/** popup 发送给 content script 的消息 */
export type ContentMessage = { type: 'COLLECT_PAGE' }

export interface SubmitResult {
  ok: boolean
  message: string
}

export function submitViaBackground(url: string, payload: ProductPayload): Promise<SubmitResult> {
  const message: RuntimeMessage = { type: 'SUBMIT_PRODUCT', url, payload }
  return chrome.runtime.sendMessage<RuntimeMessage, SubmitResult>(message)
}

async function runMainWorldCollect(tabId: number): Promise<CollectResult | null> {
  const results = await chrome.scripting.executeScript({
    target: { tabId },
    world: 'MAIN',
    func: () => {
      const fn = (window as unknown as { __VOVA_COLLECT__?: () => CollectResult }).__VOVA_COLLECT__
      return typeof fn === 'function' ? fn() : null
    },
  })
  return (results[0]?.result as CollectResult | null) ?? null
}

/**
 * 向指定 tab 执行采集：
 * 1. 优先直接调用页面 MAIN world 中已挂载的 __VOVA_COLLECT__
 * 2. 若未挂载，则通过 chrome.scripting.executeScript 动态注入自包含 IIFE 脚本后再采集
 *    （绕过目标站点 CSP 限制与 CRXJS dev loader 路径问题，且无需刷新已打开页面）
 */
export async function requestPageCollect(tabId: number): Promise<CollectResult> {
  try {
    const existing = await runMainWorldCollect(tabId)
    if (existing && typeof existing.ok === 'boolean') {
      return existing
    }

    await chrome.scripting.executeScript({
      target: { tabId },
      world: 'MAIN',
      files: [mainWorldScript],
    })

    const injectedRes = await runMainWorldCollect(tabId)
    if (injectedRes && typeof injectedRes.ok === 'boolean') {
      return injectedRes
    }
    return { ok: false, error: '未能从页面获取采集结果' }
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err)
    return { ok: false, error: `采集脚本执行失败: ${msg}` }
  }
}
