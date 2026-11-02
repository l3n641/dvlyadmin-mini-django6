import type { BaseModel, Id } from './api'

/** 部门 */
export interface SysDept extends BaseModel {
    parent?: Id | null
    name: string
    key?: string
    owner?: string
    phone?: string
    email?: string
    sort: number
    status: boolean
    children?: SysDept[]
    hasChildren?: boolean
}

/** 菜单按钮 */
export interface MenuButton extends BaseModel {
    menu?: Id
    name: string
    value: string
    api?: string
    method?: number
    data_scope?: number
    dept?: Id[]
    checked?: boolean
}

/** 菜单列字段权限 */
export interface MenuField extends BaseModel {
    menu?: Id
    model?: string
    field_name: string
    title: string
    can_view?: boolean
    can_create?: boolean
    can_update?: boolean
}

/** 菜单 */
export interface SysMenu extends BaseModel {
    parent?: Id | null
    name: string
    icon?: string
    sort?: number
    is_link?: boolean
    is_catalog?: boolean
    web_path?: string
    component?: string
    component_name?: string
    status?: boolean
    cache?: boolean
    visible?: boolean
    type?: number
    is_autopm?: boolean
    menu_buttons?: MenuButton[]
    menu_fields?: MenuField[]
    children?: SysMenu[]
}

/** 角色菜单权限项 */
export interface RoleMenuPermissionItem {
    id?: Id
    role?: Id
    menu: Id
    data_scope: number
    dept: Id[]
}

/** 角色按钮权限项 */
export interface RoleButtonPermissionItem {
    id?: Id
    role?: Id
    menu_button: Id
    data_scope: number
    dept: Id[]
}

/** 角色列权限项 */
export interface RoleFieldPermissionItem {
    id?: Id
    role?: Id
    field?: Id
    field_name?: string
    can_create: boolean
    can_update: boolean
    can_view: boolean
}

/** 角色 */
export interface SysRole extends BaseModel {
    name: string
    key: string
    sort: number
    status: boolean
    admin?: boolean
    data_range?: number
    remark?: string
    dept?: Id[]
    menu?: Id[]
    permission?: Id[]
}

/** 带权限详情的角色（authorityManage 使用） */
export interface SysRolePermission extends SysRole {
    role_menu_permission: RoleMenuPermissionItem[]
    role_button_permission: RoleButtonPermissionItem[]
    role_field_permission: RoleFieldPermissionItem[]
}

/** 数据权限配置表单 */
export interface DataScopeConfig {
    data_scope: number | ''
    dept: Id[] | ''
}

/** 用户 */
export interface SysUser extends BaseModel {
    username: string
    name: string
    avatar?: string
    email?: string
    mobile?: string
    gender?: number
    dept?: Id | null
    deptName?: string
    role?: Id[]
    roleNames?: string[]
    is_active?: boolean
    status?: boolean
    password?: string
    sort?: number
}

/** 重置密码参数 */
export interface ResetPassParams {
    id?: Id
    newPassword: string
    confirmPassword: string
}

/** 数据字典 */
export interface SysDictionary extends BaseModel {
    parent?: Id | null
    label: string
    value: string
    sort: number
    status?: boolean
    remark?: string
    children?: SysDictionary[]
    loading?: boolean
}

/** 操作日志 */
export interface OperationLog extends BaseModel {
    req_modular?: string
    req_path?: string
    req_method?: string
    req_ip?: string
    ip_area?: string
    req_browser?: string
    req_body?: string | Record<string, unknown>
    resp_code?: string | number
    json_result?: string | Record<string, unknown>
}

/** 登录日志 */
export interface LoginLog extends BaseModel {
    username?: string
    ip?: string
    ip_area?: string
    agent?: string
    os?: string
    status?: boolean
    msg?: string
}

/** 消息通知 */
export interface MessageNotice extends BaseModel {
    title: string
    content: string
    target_type: number
    tag_type?: number
    users?: Array<{ id: Id } | Id>
    msg_title?: string
    to_path?: string
    msg_content?: string
    target_user?: Id[]
    status?: boolean
}

/** 我的消息 */
export interface UserMessage extends BaseModel {
    is_read: boolean
    notification: MessageNotice
}

/** 系统配置项 */
export interface SysConfigOption {
    label: string
    value: string | number
}

export interface SysConfigItem extends BaseModel {
    parent?: Id | null
    title: string
    key: string
    value?: unknown
    form_item_type?: number | null
    form_item_type_label?: string
    rule?: string[] | string | null
    placeholder?: string | null
    data_options?: SysConfigOption[] | string | null
    setting?: SysConfigOption[] | null
    tip?: string | null
    sort: number
    edit?: boolean
    new_key?: string
}

/** API 白名单项 */
export interface ApiWhiteListItem {
    api: string
    method: string
}
