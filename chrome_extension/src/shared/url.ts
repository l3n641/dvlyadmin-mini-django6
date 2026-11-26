/**
 * 将图片 URL 规范化为带协议和域名的完整链接：
 * - 保留 data: / blob: 等非 http 协议资源
 * - 已带 http:// 或 https:// 且包含域名的链接直接返回
 * - 协议相对链接（//img.example.com/1.jpg）补全当前协议（默认 https:）
 * - 无域名的相对路径（如 /xxx/1.jpg、./xxx/1.jpg、xxx/1.jpg）绑定当前页面域名
 * - 兼容已被错误拼接为 https:///xxx/1.jpg 的三斜杠路径，重新绑定当前页面域名
 */
export function normalizeImageUrl(url: string | null | undefined, baseUrl?: string): string {
  if (!url) return ''
  const trimmed = url.trim()
  if (!trimmed) return ''

  if (/^(data|blob):/i.test(trimmed)) {
    return trimmed
  }

  let base: URL | null = null
  const effectiveBase =
    baseUrl ||
    (typeof window !== 'undefined' && /^https?:/i.test(window.location.href)
      ? window.location.href
      : '')
  if (effectiveBase) {
    try {
      base = new URL(effectiveBase)
    } catch {
      base = null
    }
  }

  // 修复可能存在的三斜杠异常路径（如 https:///xxx/1.jpg）
  const tripleSlashMatch = trimmed.match(/^https?:\/\/(\/.*)$/i)
  if (tripleSlashMatch) {
    return base ? `${base.origin}${tripleSlashMatch[1]}` : trimmed
  }

  if (/^https?:\/\//i.test(trimmed)) {
    return trimmed
  }

  // 协议相对链接: //cdn.example.com/xxx/1.jpg
  if (trimmed.startsWith('//')) {
    const protocol =
      base?.protocol === 'http:' || base?.protocol === 'https:' ? base.protocol : 'https:'
    return `${protocol}${trimmed}`
  }

  // 根相对路径: /xxx/1.jpg -> 绑定当前页面域名
  if (trimmed.startsWith('/')) {
    return base ? `${base.origin}${trimmed}` : trimmed
  }

  // 显式相对路径: ./xxx/1.jpg 或 ../xxx/1.jpg
  if (trimmed.startsWith('./') || trimmed.startsWith('../')) {
    if (base) {
      try {
        return new URL(trimmed, base.href).href
      } catch {
        return trimmed
      }
    }
    return trimmed
  }

  // 无协议但首段包含域名（如 img.alicdn.com/xxx/1.jpg）
  if (/^[a-z0-9-]+(\.[a-z0-9-]+)+(:\d+)?\//i.test(trimmed)) {
    return `https://${trimmed}`
  }

  // 其余不带域名的相对路径（如 xxx/1.jpg）-> 绑定当前页面域名
  if (base) {
    try {
      return new URL(trimmed, base.href).href
    } catch {
      return `${base.origin}/${trimmed}`
    }
  }

  return `https://${trimmed}`
}

/**
 * 规范化 HTML 详情片段中 <img> 标签的相对路径 src，绑定到当前页面域名
 */
export function normalizeHtmlImageUrls(html: string, baseUrl?: string): string {
  if (!html || !/<img\b/i.test(html)) return html
  return html.replace(
    /(<img\b[^>]*?\bsrc\s*=\s*)(["'])([^"']+)\2/gi,
    (_match, prefix: string, quote: string, src: string) =>
      `${prefix}${quote}${normalizeImageUrl(src, baseUrl)}${quote}`,
  )
}
