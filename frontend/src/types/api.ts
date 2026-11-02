/**
 * 后端接口通用类型定义
 * 对应 backend/utils/jsonResponse.py 中的 SuccessResponse / DetailResponse / ErrorResponse
 */

/** 主键类型 */
export type Id = string | number

/** 通用请求参数 */
export type ApiParams = Record<string, unknown>

/** 统一响应结构 */
export interface ApiResponse<T = unknown> {
    code: number
    msg: string
    data: T
}

/** SuccessResponse 分页数据结构 */
export interface PageData<T> {
    page: number
    limit: number
    total: number
    data: T[]
}

/** 分页响应 */
export type PageResponse<T> = ApiResponse<PageData<T>>

/** 列表查询参数（分页 + 任意过滤条件） */
export interface PageQuery extends ApiParams {
    page?: number
    limit?: number
}

/** 删除 / 编辑类请求所携带的 id（批量删除时为数组） */
export interface IdParams extends ApiParams {
    id: Id | Id[]
}

/** 通用 API 函数签名 */
export type ApiFn<P = ApiParams, R = unknown> = (params?: P) => Promise<ApiResponse<R>>

/** 导出（blob 下载）函数签名 */
export type ExportFn = (queryParams?: ApiParams, params?: ApiParams) => Promise<import('axios').AxiosResponse<Blob>>

/** 导入函数签名 */
export type ImportFn = (params: { formData: FormData }) => Promise<ApiResponse>

/** 模板下载函数签名 */
export type DownloadFn = (params?: ApiParams) => Promise<import('axios').AxiosResponse<Blob>>

/** 标准 CRUD 接口集合 */
export interface CrudApi<T = Record<string, unknown>> {
    list: ApiFn<PageQuery, PageData<T>>
    add: ApiFn<Partial<T>, T>
    edit: ApiFn<Partial<T>, T>
    del: ApiFn<IdParams>
    export?: ExportFn
    import?: ImportFn
    downloadTemplate?: DownloadFn
}

/** 公共基础字段（CoreModel） */
export interface BaseModel {
    id: Id
    creator_name?: string
    create_datetime?: string
    update_datetime?: string
}
