/** chrome.storage.local 中保存的数据 */
export interface LocalStore {
  /** 后端服务器地址，以 / 结尾 */
  domain: string
  user_id: number | string
  name: string
  password: string
  category_id: number | string
  /** 是否去掉当前 URL 参数 */
  strip_url_params: boolean
  /** 是否将图片下载后上传至服务器 */
  upload_images: boolean
}

export const DEFAULT_DOMAIN = 'http://127.0.0.1:8000/'

export function getLocal<K extends keyof LocalStore>(keys: K[]): Promise<Partial<Pick<LocalStore, K>>> {
  return chrome.storage.local.get(keys) as Promise<Partial<Pick<LocalStore, K>>>
}

export function setLocal(items: Partial<LocalStore>): Promise<void> {
  return chrome.storage.local.set(items)
}

export function clearLocal(): Promise<void> {
  return chrome.storage.local.clear()
}

/** 统一服务器地址格式：去掉首尾空格并保证以 / 结尾 */
export function normalizeDomain(domain: string): string {
  const trimmed = domain.trim()
  return trimmed.endsWith('/') ? trimmed : `${trimmed}/`
}
