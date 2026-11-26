import type { CategoryNode, ProductPayload } from './types'

export class HttpError extends Error {
  readonly status: number
  readonly body: unknown

  constructor(status: number, body: unknown) {
    super(`HTTP ${status}`)
    this.status = status
    this.body = body
  }
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init)
  const text = await res.text()
  let body: unknown = text
  try {
    body = text ? JSON.parse(text) : null
  } catch {
    // 非 JSON 响应，保留原始文本
  }
  if (!res.ok) throw new HttpError(res.status, body)
  return body as T
}

function getJson<T>(url: string): Promise<T> {
  return request<T>(url, { method: 'GET', headers: { Accept: 'application/json' } })
}

function postJson<T>(url: string, data: unknown): Promise<T> {
  return request<T>(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json;charset=UTF-8', Accept: 'application/json' },
    body: JSON.stringify(data),
  })
}

/** 登录，返回用户 ID */
export function login(domain: string, name: string, password: string) {
  return postJson<{ user_id: number | string; name?: string }>(
    `${domain}api/product_crawl/extension/session/`,
    { name, password },
  )
}

export function fetchCategories(domain: string) {
  return getJson<CategoryNode[]>(`${domain}api/product_crawl/extension/categories/`)
}

export interface CheckExistsResponse {
  code?: string
  exists: boolean
  message?: string
}

/** 采集前查询指定链接是否已在后端存在记录 */
export function checkUrlExists(domain: string, spiderUrl: string) {
  return getJson<CheckExistsResponse>(
    `${domain}api/product_crawl/extension/check_exists/?spider_url=${encodeURIComponent(spiderUrl)}`,
  )
}

export interface SubmitResponse {
  code?: string
  message?: unknown
}

export interface UploadImageResponse {
  code?: string
  url?: string
  message?: unknown
}

const MIME_EXT_MAP: Record<string, string> = {
  'image/jpeg': '.jpg',
  'image/jpg': '.jpg',
  'image/png': '.png',
  'image/gif': '.gif',
  'image/bmp': '.bmp',
  'image/webp': '.webp',
  'image/avif': '.avif',
}

function inferImageFilename(imageUrl: string, mimeType: string): string {
  const cleanMime = (mimeType || '').toLowerCase().split(';')[0].trim()
  try {
    const pathname = new URL(imageUrl).pathname
    const base = pathname.split('/').pop() || ''
    if (/\.(jpe?g|png|gif|bmp|webp|avif)$/i.test(base)) {
      return base
    }
  } catch {
    // ignore invalid url
  }
  const ext = MIME_EXT_MAP[cleanMime] || '.jpg'
  return `crawl_${Date.now()}${ext}`
}

/** 通过浏览器下载远程图片并上传至后端服务器，返回服务器图片链接 */
export async function downloadAndUploadImage(
  domain: string,
  imageUrl: string,
  credentials?: { user: string; password: string },
): Promise<string> {
  const imgRes = await fetch(imageUrl)
  if (!imgRes.ok) {
    throw new Error(`下载图片失败 (HTTP ${imgRes.status})`)
  }
  const blob = await imgRes.blob()
  const filename = inferImageFilename(imageUrl, blob.type || imgRes.headers.get('content-type') || '')

  const formData = new FormData()
  formData.append('file', blob, filename)
  if (credentials?.user) formData.append('user', credentials.user)
  if (credentials?.password) formData.append('password', credentials.password)

  const res = await request<UploadImageResponse>(
    `${domain}api/product_crawl/extension/upload_image/`,
    {
      method: 'POST',
      headers: { Accept: 'application/json' },
      body: formData,
    },
  )
  if (res?.code !== 'SUCCESS' || !res.url) {
    throw new Error(formatErrorMessage(res?.message) || '服务器未返回图片链接')
  }
  return res.url
}

/** 提交采集数据，url 为完整的采集接口地址 */
export function submitProduct(url: string, payload: ProductPayload) {
  return postJson<SubmitResponse>(url, payload)
}

/** 把后端返回的错误信息（字符串或字段错误对象）转换成可读文本 */
export function formatErrorMessage(message: unknown): string {
  if (message == null) return ''
  if (typeof message === 'string') return message
  if (typeof message === 'object') {
    return Object.entries(message as Record<string, unknown>)
      .map(([key, value]) => `${key} : ${Array.isArray(value) ? value.join(', ') : String(value)}`)
      .join('\n')
  }
  return String(message)
}
