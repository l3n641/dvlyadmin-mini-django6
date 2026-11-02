/**
 * CRUD 页面配置类型（配合各模块 crud.ts 的 createCrudConfig 使用）
 */
import type { ApiFn, DownloadFn, ExportFn, IdParams, ImportFn, PageData, PageQuery } from './api'

/** 表格列配置 */
export interface CrudColumn {
    label: string
    prop: string
    width?: string | number
    minWidth?: string | number
    fixed?: boolean | 'left' | 'right'
    /** 导出时使用的字段名（默认与 prop 相同） */
    exportField?: string
    /** 列是否隐藏（列设置使用） */
    hide?: boolean
}

/** CRUD 标准请求方法 */
export interface CrudRequest<T = unknown> {
    list: ApiFn<PageQuery, PageData<T>>
    add: ApiFn<Partial<T>, T>
    edit: ApiFn<Partial<T>, T>
    del: ApiFn<IdParams>
    export?: ExportFn | null
    import?: ImportFn | null
    dltemplate?: DownloadFn | null
    detail?: ApiFn | null
}

export interface CrudSearchBar {
    showSearchBar: boolean
}

export interface CrudPagination {
    hidePagination: boolean
}

export interface CrudRowHandle {
    width: number
    fixed: boolean | 'left' | 'right'
}

export interface CrudTreeProps {
    children: string
    hasChildren: string
}

export interface CrudTable {
    tableName: string
    pageSize: number
    rowKey: string
    lazy: boolean
    isTree: boolean
    border: boolean
    showSelectable: boolean
    hideImport: boolean
    hideExport: boolean
    treeProps?: CrudTreeProps
    defaultExpandAll?: boolean
}

/**
 * CRUD 配置
 * @template T 行数据类型
 * @template R 请求方法集合（可在 CrudRequest 基础上扩展 setStatus 等额外接口）
 */
export interface CrudOptions<T = unknown, R extends CrudRequest<T> = CrudRequest<T>> {
    request: R
    searchBar: CrudSearchBar
    pagination: CrudPagination
    rowHandle: CrudRowHandle
    table: CrudTable
    columns: CrudColumn[]
}

/** createCrudConfig 的入参：各段均可部分覆盖 */
export interface CrudConfigOverrides<T = unknown, R extends CrudRequest<T> = CrudRequest<T>> {
    request?: Partial<R>
    searchBar?: Partial<CrudSearchBar>
    pagination?: Partial<CrudPagination>
    rowHandle?: Partial<CrudRowHandle>
    table?: Partial<CrudTable>
    columns?: CrudColumn[]
}

/** 弹窗模式 */
export type DialogMode = 'add' | 'edit' | 'detail'
