import type { CollectedSkuItem, ProductData } from '@/shared/types'
import { ensureHttp } from './dom'

interface AttributeWithPic {
  key: string
  value: string
  picture: string
}

interface PackInfoItem {
  skuId?: number | string
  weight?: number
  length?: number
  width?: number
  height?: number
}

function toPositiveValue(val: number | string | null | undefined): number | string {
  if (val == null || val === '') return ''
  const num = Number(val)
  return !Number.isNaN(num) && num > 0 ? num : ''
}

function getSkuList(
  skuModel: Alibaba.DataJson['skuModel'] | undefined,
  fallbackPrice: number,
  fallbackPicture: string,
  packInfoFields?: {
    unitWeight?: number
    pieceWeightScale?: {
      pieceWeightScaleInfo?: PackInfoItem[]
    }
  },
): CollectedSkuItem[] {
  const skuProps = skuModel?.skuProps ?? []
  const skuInfoMap = skuModel?.skuInfoMap ?? {}
  const packList = packInfoFields?.pieceWeightScale?.pieceWeightScaleInfo ?? []
  const packBySkuId = new Map<string, PackInfoItem>()
  for (const item of packList) {
    if (item.skuId != null) {
      packBySkuId.set(String(item.skuId), item)
    }
  }
  const defaultPack = packList.length === 1 ? packList[0] : undefined
  const unitWeight = toPositiveValue(packInfoFields?.unitWeight)

  if (!Array.isArray(skuProps) || skuProps.length === 0) {
    return [
      {
        attributes: [],
        picture: fallbackPicture,
        price: toPositiveValue(fallbackPrice),
        goods_w: toPositiveValue(defaultPack?.length),
        goods_d: toPositiveValue(defaultPack?.width),
        goods_h: toPositiveValue(defaultPack?.height),
        goods_weight: toPositiveValue(defaultPack?.weight) || unitWeight,
      },
    ]
  }

  // 构建属性维度列表并做笛卡尔积
  const props = skuProps.map((propItem) => ({
    key: propItem.prop,
    values: (propItem.value || []).map((v) => ({
      value: v.name,
      picture: v.imageUrl ? ensureHttp(v.imageUrl) : '',
    })),
  }))

  function cartesian(arr: typeof props): AttributeWithPic[][] {
    return arr.reduce<AttributeWithPic[][]>(
      (acc, curr) => {
        const res: AttributeWithPic[][] = []
        acc.forEach((a) => {
          curr.values.forEach((v) => {
            res.push([...a, { key: curr.key, value: v.value, picture: v.picture }])
          })
        })
        return res
      },
      [[]],
    )
  }

  const combinations = cartesian(props)

  return combinations.map((attrs) => {
    // 1688 skuInfoMap 的 key 通常由各维度的 value 用 "&gt;" 或 ">" 拼接
    const keyGt = attrs.map((a) => a.value).join('&gt;')
    const keyRaw = attrs.map((a) => a.value).join('>')
    const matchedInfo = skuInfoMap[keyGt] || skuInfoMap[keyRaw]

    const rawPrice = matchedInfo?.discountPrice ?? matchedInfo?.price
    const parsedPrice = rawPrice != null ? parseFloat(String(rawPrice)) : fallbackPrice
    const finalPrice =
      !Number.isNaN(parsedPrice) && parsedPrice > 0 ? parsedPrice : toPositiveValue(fallbackPrice)
    const attrPic = attrs.find((a) => a.picture)?.picture || fallbackPicture

    const packInfo =
      matchedInfo?.skuId != null ? packBySkuId.get(String(matchedInfo.skuId)) : defaultPack

    return {
      attributes: attrs.map(({ key, value }) => ({ key, value })),
      picture: attrPic,
      price: finalPrice,
      goods_w: toPositiveValue(packInfo?.length),
      goods_d: toPositiveValue(packInfo?.width),
      goods_h: toPositiveValue(packInfo?.height),
      goods_weight: toPositiveValue(packInfo?.weight) || unitWeight,
    }
  })
}

export function collectAlibaba(): ProductData {
  const origin_data =
    window.context?.result?.data?.Root?.fields?.dataJson ||
    window.__INIT_DATA?.data?.Root?.fields?.dataJson ||
    window.__INIT_DATA?.globalData

  if (!origin_data) {
    throw new Error('未找到 1688 页面商品数据 (window.context)')
  }

  const tempModel = origin_data.tempModel ?? {}
  const title = tempModel.offerTitle ?? ''
  const skuModel = origin_data.skuModel ?? origin_data.globalData?.skuModel
  const priceScale = skuModel?.skuPriceScale

  let price = 0
  if (priceScale) {
    if (priceScale.indexOf('-') !== -1) {
      price = parseFloat(priceScale.split('-')[1]) || 0
    } else {
      price = parseFloat(priceScale) || 0
    }
  }

  const spuGallery: string[] = []
  for (const img of origin_data.images ?? []) {
    if (img.fullPathImageURI) {
      spuGallery.push(ensureHttp(img.fullPathImageURI))
    }
  }

  const description =
    window.context?.result?.data?.description?.fields?.detailUrl ??
    window.__INIT_DATA?.data?.description?.fields?.detailUrl ??
    ''

  const packInfoFields =
    window.context?.result?.data?.productPackInfo?.fields ??
    window.__INIT_DATA?.data?.productPackInfo?.fields

  const mainPicture = spuGallery[0] ?? ''

  const data: ProductData = {
    url: window.location.href,
    supplier: {
      name: tempModel.companyName,
      site: tempModel.winportUrl,
    },
    product: {
      title,
      description,
      picture: mainPicture,
      spuGallery,
      price,
      spuId: tempModel.offerId,
      skuList: getSkuList(skuModel, price, mainPicture, packInfoFields),
    },
  }

  return data
}
