import sysConfig from '@/config'
import type { CrawlProductSku } from '../api'

export interface VariantAttrItem {
    id: number
    name: string
    prevName: string
    values: string[]
}

export interface EditableSkuRow extends CrawlProductSku {
    _uid: number
}

export interface SkuAttrSegment {
    attrName: string
    attrVal: string
}

const COLOR_KEYWORDS = ['颜色', '色', 'color', 'colour']
const SPECS_KEYWORDS = ['规格', '尺码', '尺寸', '型号', '容量', 'size', 'spec']

export const COMMON_COLOR_SUGGESTIONS = [
    '黑色', '白色', '红色', '蓝色', '绿色', '灰色', '粉色', '黄色', '紫色', '银色', '金色', '咖色',
]

export const COMMON_SPEC_SUGGESTIONS = [
    '标准装', '均码', 'S', 'M', 'L', 'XL', 'XXL', '350ml', '500ml', '750ml', '整箱装',
]

const COLOR_SWATCH_MAP: Record<string, string> = {
    黑色: '#1f2937',
    白色: '#f9fafb',
    珍珠白: '#f8fafc',
    樱花粉: '#f472b6',
    粉色: '#ec4899',
    星空蓝: '#3b82f6',
    天空蓝: '#38bdf8',
    蓝色: '#2563eb',
    摩卡咖: '#78350f',
    咖色: '#92400e',
    红色: '#ef4444',
    灰色: '#9ca3af',
    绿色: '#10b981',
    翡翠绿: '#059669',
    宝石蓝: '#1d4ed8',
    黄色: '#f59e0b',
    紫色: '#8b5cf6',
    银色: '#cbd5e1',
    金色: '#eab308',
}

export function isColorAttrName(name?: string): boolean {
    const n = (name || '').trim().toLowerCase()
    if (!n) return false
    return COLOR_KEYWORDS.some(kw => n.includes(kw))
}

export function isSpecsAttrName(name?: string): boolean {
    const n = (name || '').trim().toLowerCase()
    if (!n) return false
    return SPECS_KEYWORDS.some(kw => n.includes(kw))
}

export function getColorSwatch(name?: string): string | null {
    if (!name) return null
    return COLOR_SWATCH_MAP[name.trim()] || null
}

export function getSkuAttrSegments(row: CrawlProductSku, orderedAttrNames: string[]): SkuAttrSegment[] {
    const attrs = row.spec_attrs || {}
    const segments: SkuAttrSegment[] = []
    const seen = new Set<string>()
    for (const attrName of orderedAttrNames) {
        const val = (attrs[attrName] || '').trim()
        if (val) {
            segments.push({ attrName, attrVal: val })
            seen.add(attrName)
        }
    }
    for (const [k, rawV] of Object.entries(attrs)) {
        const attrName = k.trim()
        const attrVal = String(rawV || '').trim()
        if (attrName && attrVal && !seen.has(attrName)) {
            segments.push({ attrName, attrVal })
            seen.add(attrName)
        }
    }
    return segments
}

export function resolveMediaUrl(src?: string): string {
    if (!src) return ''
    if (import.meta.env.PROD && src.includes('127.0.0.1:8000')) {
        return src.replace('http://127.0.0.1:8000', sysConfig.API_URL)
    }
    return src
}
