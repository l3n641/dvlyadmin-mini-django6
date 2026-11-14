import api, { type GalleryImageItem, type Goods, type GoodsOptionsData } from "./api"
import type { ApiFn, ApiParams } from "@/types/api"
import type { CrudColumn, CrudConfigOverrides, CrudOptions, CrudRequest } from "@/types/crud"

export interface GoodsCrudRequest extends CrudRequest<Goods> {
    options: ApiFn<ApiParams, GoodsOptionsData>
    imageGallery: ApiFn<{ keyword?: string }, { list: GalleryImageItem[] }>
}

/**
 * 创建商品列表CRUD配置
 */
export function createCrudConfig(options: CrudConfigOverrides<Goods, GoodsCrudRequest> = {}): { crudOptions: CrudOptions<Goods, GoodsCrudRequest> } {
    const tableName = "goodsListTable"
    const request: GoodsCrudRequest = {
        add: api.add,
        del: api.del,
        edit: api.edit,
        list: api.list,
        options: api.options,
        imageGallery: api.imageGallery,
        export: api.export,
        detail: null,
        import: api.import,
        dltemplate: api.downloadTemplate,
        ...(options.request || {})
    }

    const defaultColumns: CrudColumn[] = [
        {
            label: "商品编码",
            prop: "goods_code",
            minWidth: "150",
            fixed: "left"
        },
        {
            label: "商品图片",
            prop: "goods_image",
            width: "90"
        },
        {
            label: "SPU",
            prop: "spu",
            minWidth: "140"
        },
        {
            label: "商品条形码",
            prop: "goods_barcode",
            minWidth: "150"
        },
        {
            label: "商品描述",
            prop: "goods_desc",
            minWidth: "180"
        },
        {
            label: "供应商",
            prop: "goods_supplier",
            minWidth: "150"
        },
        {
            label: "商品重量(g)",
            prop: "goods_weight",
            minWidth: "120"
        },
        {
            label: "商品长度(mm)",
            prop: "goods_w",
            minWidth: "125"
        },
        {
            label: "商品宽度(mm)",
            prop: "goods_d",
            minWidth: "125"
        },
        {
            label: "商品高度(mm)",
            prop: "goods_h",
            minWidth: "125"
        },
        {
            label: "最小单位体积(m³)",
            prop: "unit_volume",
            minWidth: "145"
        },
        {
            label: "商品单位",
            prop: "goods_unit",
            minWidth: "100"
        },
        {
            label: "商品类别",
            prop: "goods_class",
            minWidth: "120"
        },
        {
            label: "商品品牌",
            prop: "goods_brand",
            minWidth: "120"
        },
        {
            label: "商品颜色",
            prop: "goods_color",
            minWidth: "100"
        },
        {
            label: "商品形状",
            prop: "goods_shape",
            minWidth: "100"
        },
        {
            label: "商品规格",
            prop: "goods_specs",
            minWidth: "120"
        },
        {
            label: "商品产地",
            prop: "goods_origin",
            minWidth: "120"
        },
        {
            label: "安全库存",
            prop: "safety_stock",
            minWidth: "100"
        },
        {
            label: "商品成本",
            prop: "goods_cost",
            minWidth: "100"
        },
        {
            label: "商品价格",
            prop: "goods_price",
            minWidth: "100"
        },
        {
            label: "创建人",
            prop: "creator_name",
            width: "110"
        },
        {
            label: "创建时间",
            prop: "create_datetime",
            minWidth: "170"
        },
        {
            label: "更新时间",
            prop: "update_datetime",
            minWidth: "170"
        }
    ]

    return {
        crudOptions: {
            request: request,
            searchBar: {
                showSearchBar: true,
                ...(options.searchBar || {})
            },
            pagination: {
                hidePagination: false,
                ...(options.pagination || {})
            },
            rowHandle: {
                width: 210,
                fixed: "right",
                ...(options.rowHandle || {})
            },
            table: {
                tableName: tableName,
                pageSize: 20,
                rowKey: "id",
                lazy: false,
                isTree: false,
                border: true,
                showSelectable: true,
                hideImport: false,
                hideExport: false,
                ...(options.table || {})
            },
            columns: options.columns || defaultColumns
        }
    }
}
