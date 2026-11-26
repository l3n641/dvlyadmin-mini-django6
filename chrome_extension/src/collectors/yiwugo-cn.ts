import type { CollectedSkuItem, ProductData } from '@/shared/types'
import { ensureHttp } from './dom'

interface AttributeWithPic {
  key: string
  value: string
  picture: string
}

function getSkuByproductPropertySkuBoList(
  productPropertySkuBoList: Yiwugo.ProductPropertySkuBo[],
  fallbackPrice: number | string,
  fallbackPicture: string,
): CollectedSkuItem[] {
  const skuList: CollectedSkuItem[] = []
  for (const item of productPropertySkuBoList) {
    skuList.push({
      attributes: [{ key: item.propertyNames, value: item.propertyValues }],
      picture: item.picture ? ensureHttp(item.picture) : fallbackPicture,
      price: item.price > 0 ? item.price / 100 : fallbackPrice,
      goods_w: '',
      goods_d: '',
      goods_h: '',
      goods_weight: '',
    })
  }
  return skuList
}

function getSkuByPropertyList(
  propertyList: Yiwugo.PropertyItem[],
  fallbackPrice: number | string,
  fallbackPicture: string,
): CollectedSkuItem[] {
  if (!Array.isArray(propertyList) || propertyList.length === 0) return []

  // 格式化每个属性项
  const props = propertyList.map((item) => ({
    key: item.pvalue,
    values: (item.cvalueList || []).map((v, i) => ({
      value: v,
      picture: item.cpictureList?.[i] ? ensureHttp(item.cpictureList[i]) : '',
    })),
  }))

  // 笛卡尔积组合函数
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

  return combinations.map((attrs) => ({
    attributes: attrs.map(({ key, value }) => ({ key, value })),
    picture: attrs.find((a) => a.picture)?.picture || fallbackPicture,
    price: fallbackPrice,
    goods_w: '',
    goods_d: '',
    goods_h: '',
    goods_weight: '',
  }))
}

function getSkuList(info: Yiwugo.InitialState): CollectedSkuItem[] {
  const product = info.c?.detail?.productDetailVO
  const rawPrice = product?.maxPrice ? product.maxPrice : (product?.sellPrice ?? 0)
  const fallbackPrice: number | string = rawPrice > 0 ? rawPrice / 100 : ''
  const fallbackPicture = ensureHttp(product?.picture)

  if (info.c?.propertyList && info.c.propertyList.length > 0) {
    return getSkuByPropertyList(info.c.propertyList, fallbackPrice, fallbackPicture)
  }

  if (
    info.c?.detail?.productPropertySkuBoList &&
    info.c.detail.productPropertySkuBoList.length > 0
  ) {
    return getSkuByproductPropertySkuBoList(
      info.c.detail.productPropertySkuBoList,
      fallbackPrice,
      fallbackPicture,
    )
  }

  return [
    {
      attributes: [],
      picture: fallbackPicture,
      price: fallbackPrice,
      goods_w: '',
      goods_d: '',
      goods_h: '',
      goods_weight: '',
    },
  ]
}

export function collectYiwugoCn(): ProductData {
  const state = window.__INITIAL_STATE__
  if (!state || !state.c) {
    throw new Error('未找到义乌购页面数据 (__INITIAL_STATE__)')
  }

  const shopInfo = state.c.shop ?? {}

  const shopTags: string[] = []
  if (state.c.sortuser) {
    for (const item of state.c.sortuser) {
      shopTags.push(item.typeName)
    }
  }

  const spuGallery: string[] = []
  if (state.c.detail?.sdiProductsPicList) {
    for (const item of state.c.detail.sdiProductsPicList) {
      spuGallery.push(ensureHttp(item.picture))
    }
  }

  const productDetail = state.c.detail?.productDetailVO ?? {}
  const data: ProductData = {
    url: window.location.href,
    supplier: {
      name: shopInfo.shopName,
      telephone: shopInfo.telephone,
      shopTags,
      mainProduct: shopInfo.mainProduct,
    },
    product: {
      title: productDetail.title ?? '',
      description: productDetail.detaill ?? '',
      picture: ensureHttp(productDetail.picture),
      spuGallery,
      skuList: getSkuList(state),
    },
  }
  return data
}
