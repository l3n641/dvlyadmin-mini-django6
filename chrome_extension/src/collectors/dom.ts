import { normalizeImageUrl } from '@/shared/url'

/** 通过参数名获取 url 中的参数值 */
export function GetQueryValue(queryName: string): string | null {
  const query = decodeURI(window.location.search.substring(1))
  const vars = query.split('&')
  for (let i = 0; i < vars.length; i++) {
    const pair = vars[i].split('=')
    if (pair[0] === queryName) {
      return pair[1]
    }
  }
  return null
}

/** 确保 url 包含完整协议与域名（无域名的相对路径自动绑定当前页面域名） */
export function ensureHttp(url: string | null | undefined): string {
  return normalizeImageUrl(url, typeof window !== 'undefined' ? window.location.href : undefined)
}
