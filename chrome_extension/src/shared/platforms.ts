import type { PlatformKey } from './types'

export interface PlatformConfig {
  /** 页面所在域名 */
  hosts: string[]
  /** 后端采集接口（相对于服务器地址） */
  apiUrl: string
  /** 后端的供应商平台编号 */
  supplierPlatform: number
}

export const PLATFORMS: Record<PlatformKey, PlatformConfig> = {
  '1688': {
    hosts: ['detail.1688.com'],
    apiUrl: 'api/product_crawl/extension/collect/',
    supplierPlatform: 1,
  },
  yiwugo_cn: {
    hosts: ['www.yiwugo.com', 'detail.yiwugo.com','yiwugo.com'],
    apiUrl: 'api/product_crawl/extension/collect/',
    supplierPlatform: 8,
  },
}

export function findPlatformByHost(host: string): PlatformKey | undefined {
  return (Object.keys(PLATFORMS) as PlatformKey[]).find((key) => PLATFORMS[key].hosts.includes(host))
}

/** 页面注入脚本挂载在 window 上的采集函数名 */
export const COLLECT_FN_NAME = '__VOVA_COLLECT__'
