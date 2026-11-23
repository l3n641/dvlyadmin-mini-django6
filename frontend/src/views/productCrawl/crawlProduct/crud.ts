import api, {
    type ClaimResultData,
    type CrawlProduct,
    type GalleryImageItem,
    type GoodsOptionsData,
} from "./api"
import type { ApiFn, ApiParams, Id } from "@/types/api"
import type { CrudColumn, CrudConfigOverrides, CrudOptions, CrudRequest } from "@/types/crud"

export interface CrawlProductCrudRequest extends CrudRequest<CrawlProduct> {
    detail: ApiFn<{ id?: Id }, CrawlProduct>
    claim: ApiFn<{ ids: Id[] }, ClaimResultData>
    options: ApiFn<ApiParams, GoodsOptionsData>
    imageGallery: ApiFn<{ keyword?: string }, { list: GalleryImageItem[] }>
}

/**
 * 创建采集商品箱 CRUD 配置
 */
export function createCrudConfig(
    options: CrudConfigOverrides<CrawlProduct, CrawlProductCrudRequest> = {}
): { crudOptions: CrudOptions<CrawlProduct, CrawlProductCrudRequest> } {
    const tableName = "crawlProductTable"
    const request: CrawlProductCrudRequest = {
        add: api.add,
        del: api.del,
        edit: api.edit,
        list: api.list,
        detail: api.detail,
        claim: api.claim,
        options: api.options,
        imageGallery: api.imageGallery,
        export: api.export,
        import: null,
        dltemplate: null,
        ...(options.request || {}),
    }

    const defaultColumns: CrudColumn[] = [
        {
            label: "产品主图",
            prop: "main_image",
            width: "90",
            fixed: "left",
        },
        {
            label: "产品标题 / 采集源",
            prop: "title",
            minWidth: "280",
            fixed: "left",
        },
        {
            label: "SPU编码",
            prop: "spu",
            minWidth: "150",
        },
        {
            label: "采集状态",
            prop: "crawl_status",
            width: "125",
        },
        {
            label: "变体SKU数",
            prop: "sku_count",
            width: "125",
        },
        {
            label: "采购成本(¥)",
            prop: "cost",
            width: "115",
        },
        {
            label: "销售价格(¥)",
            prop: "default_price",
            width: "115",
        },
        {
            label: "供应商 / 档口",
            prop: "supplier_name",
            minWidth: "180",
        },
        {
            label: "商品类别",
            prop: "goods_class",
            minWidth: "130",
        },
        {
            label: "商品品牌",
            prop: "goods_brand",
            minWidth: "115",
        },
        {
            label: "商品单位",
            prop: "goods_unit",
            width: "95",
        },
        {
            label: "商品产地",
            prop: "goods_origin",
            minWidth: "115",
        },
        {
            label: "创建人",
            prop: "creator_name",
            width: "100",
        },
        {
            label: "采集时间",
            prop: "create_datetime",
            minWidth: "165",
        },
    ]

    return {
        crudOptions: {
            request: request,
            searchBar: {
                showSearchBar: true,
                ...(options.searchBar || {}),
            },
            pagination: {
                hidePagination: false,
                ...(options.pagination || {}),
            },
            rowHandle: {
                width: 220,
                fixed: "right",
                ...(options.rowHandle || {}),
            },
            table: {
                tableName: tableName,
                pageSize: 20,
                rowKey: "id",
                lazy: false,
                isTree: false,
                border: true,
                showSelectable: true,
                hideImport: true,
                hideExport: false,
                ...(options.table || {}),
            },
            columns: options.columns || defaultColumns,
        },
    }
}
