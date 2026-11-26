/**
 * 各采集站点页面上的全局变量声明（由站点自身脚本定义，仅在 MAIN world 中可访问）
 */
export {}

declare module '*?script&module' {
  const src: string
  export default src
}

declare module '*?script&iife' {
  const src: string
  export default src
}

declare global {
  interface Window {
    /** 1688 详情页全局上下文 */
    context?: {
      result?: {
        data?: {
          Root?: {
            fields?: {
              dataJson?: Alibaba.DataJson
            }
          }
          description?: {
            fields?: {
              detailUrl?: string
            }
          }
          productPackInfo?: {
            fields?: {
              unitWeight?: number
              pieceWeightScale?: {
                pieceWeightScaleInfo?: Array<{
                  skuId?: number | string
                  weight?: number
                  length?: number
                  width?: number
                  height?: number
                }>
              }
            }
          }
        }
      }
    }
    /** 1688 新版详情页备用全局变量 */
    __INIT_DATA?: {
      globalData?: Alibaba.DataJson
      data?: {
        Root?: {
          fields?: {
            dataJson?: Alibaba.DataJson
          }
        }
        description?: {
          fields?: {
            detailUrl?: string
          }
        }
        productPackInfo?: {
          fields?: {
            unitWeight?: number
            pieceWeightScale?: {
              pieceWeightScaleInfo?: Array<{
                skuId?: number | string
                weight?: number
                length?: number
                width?: number
                height?: number
              }>
            }
          }
        }
      }
    }
    /** 义乌购详情页全局状态 */
    __INITIAL_STATE__?: Yiwugo.InitialState
  }

  namespace Alibaba {
    interface SkuPropValue {
      name: string
      imageUrl?: string
    }

    interface SkuProp {
      fid?: number
      prop: string
      value: SkuPropValue[]
    }

    interface SkuInfoItem {
      specId?: string
      specAttrs?: string
      price?: string | number
      discountPrice?: string | number
      saleCount?: number
      canBookCount?: number
      skuId?: number | string
      isPromotionSku?: boolean
    }

    interface DataJson {
      tempModel?: {
        offerId?: number | string
        offerTitle?: string
        companyName?: string
        winportUrl?: string
        offerUnit?: string
      }
      images?: Array<{
        fullPathImageURI?: string
      }>
      skuModel?: {
        skuPriceScale?: string
        skuProps?: SkuProp[]
        skuInfoMap?: Record<string, SkuInfoItem>
      }
      globalData?: {
        skuModel?: {
          skuPriceScale?: string
          skuProps?: SkuProp[]
          skuInfoMap?: Record<string, SkuInfoItem>
        }
      }
    }
  }

  namespace Yiwugo {
    interface PropertyItem {
      pvalue: string
      cvalueList?: string[]
      cpictureList?: Array<string | null>
    }

    interface ProductPropertySkuBo {
      propertyNames: string
      propertyValues: string
      price: number
      picture?: string | null
    }

    interface ProductDetailVO {
      title?: string
      detaill?: string
      picture?: string
      maxPrice?: number
      sellPrice?: number
    }

    interface InitialState {
      c?: {
        shop?: {
          shopName?: string
          telephone?: string
          mainProduct?: string
        }
        sortuser?: Array<{
          typeName: string
        }>
        propertyList?: PropertyItem[]
        detail?: {
          sdiProductsPicList?: Array<{
            picture: string
          }>
          productPropertySkuBoList?: ProductPropertySkuBo[]
          productDetailVO?: ProductDetailVO
        }
      }
      products?: {
        productPropertySkuBoList?: ProductPropertySkuBo[]
        productDetailVO?: ProductDetailVO
      }
    }
  }
}
