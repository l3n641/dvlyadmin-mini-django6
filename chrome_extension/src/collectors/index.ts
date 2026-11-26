import { findPlatformByHost } from '@/shared/platforms'
import type { CollectResult, PlatformKey, ProductData } from '@/shared/types'
import { collectAlibaba } from './alibaba'
import { collectYiwugoCn } from './yiwugo-cn'

export { collectAlibaba, collectYiwugoCn }

const COLLECTORS: Record<PlatformKey, () => ProductData> = {
  '1688': collectAlibaba,
  yiwugo_cn: collectYiwugoCn,
}

/**
 * 根据平台类型采集数据
 */
export function collectForPlatform(platform: PlatformKey): ProductData {
  const collector = COLLECTORS[platform]
  if (!collector) {
    throw new Error(`暂不支持该平台采集: ${platform}`)
  }
  return collector()
}

/**
 * 自动识别当前页面的 host 并执行采集，返回统一结构
 */
export function collectCurrentPage(): CollectResult {
  const host = location.host
  const platform = findPlatformByHost(host)

  if (!platform) {
    return {
      ok: false,
      error: `当前站点 (${host}) 不在支持的采集列表中`,
    }
  }

  try {
    const data = collectForPlatform(platform)
    return {
      ok: true,
      cmd: platform,
      data,
    }
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err)
    return {
      ok: false,
      error: `采集出错: ${message}`,
    }
  }
}
