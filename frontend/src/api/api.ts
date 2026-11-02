import {
    ajaxGet,
    ajaxPost,
    ajaxDelete,
    ajaxPut,
    uploadImg,
    ajaxDownloadExcel,
    downloadFile,
    getDownloadFile,
    type RequestParams,
    type UploadImgParams,
    type DownloadParam,
} from './request';
import type { ApiParams, Id } from '@/types/api'

/**
 * 系统公共接口
 * 每个接口都支持通过泛型 R 指定响应 data 的类型，例如：Api.systemUserUserInfo<UserInfo>()
 */
const Api = {
    // 获取验证码
    getCaptcha: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/captcha/`, params }),
    // 登录
    getToken: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/token/`, params }),
    // 刷新登录token
    refreshToken: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/token/refresh/`, params }),
    // 获取菜单
    apiSystemWebRouter: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/menu/web_router/`, params }),
    // 获取路由json
    apiSchemeJson: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/schema/lyjson/`, params }),
    // 上传图片
    apiSysImgUpload: <R = unknown>(params: UploadImgParams) => uploadImg<R>({ url: `/api/system/sys_image_upload/`, params }),

    /**
     * 个人中心
     */
    // 获取当前个人用户信息
    systemUserUserInfo: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/user/user_info/`, params }),
    // 更新修改当前个人用户信息
    systemUserUserInfoEdit: <R = unknown>(params?: RequestParams) => ajaxPut<R>({ url: `/api/system/user/user_info/`, params }),
    // 用户重置个人密码
    systemUserChangePassword: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/user/change_password/`, params }),
    // 用户修改头像
    systemUserChangeAvatar: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/user/change_avatar/`, params }),

    /**
     * 菜单管理
     */
    // 菜单管理列表
    apiSystemMenu: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/menu/`, params }),
    // 菜单管理列表 -- 新增菜单
    apiSystemMenuAdd: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/menu/`, params }),
    // 菜单管理列表 -- 编辑菜单
    apiSystemMenuEdit: <R = unknown>(params?: RequestParams) => ajaxPut<R>({ url: `/api/system/menu/`, params }),
    // 菜单管理列表 -- 删除菜单
    apiSystemMenuDelete: <R = unknown>(params?: RequestParams) => ajaxDelete<R>({ url: `/api/system/menu/`, params }),
    // 菜单管理列表 -- 更新排序
    apiSystemMenuUpdateSort: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/menu/update_sort/`, params }),

    // 获取菜单按钮模板
    apiSystemButtonTemplate: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/button/`, params }),
    // 菜单按钮模板 -- 新增
    apiSystemButtonTemplateAdd: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/button/`, params }),
    // 菜单按钮模板 -- 编辑
    apiSystemButtonTemplateEdit: <R = unknown>(params?: RequestParams) => ajaxPut<R>({ url: `/api/system/button/`, params }),
    // 菜单按钮模板 -- 删除
    apiSystemButtonTemplateDelete: <R = unknown>(params?: RequestParams) => ajaxDelete<R>({ url: `/api/system/button/`, params }),

    // 获取菜单按钮API
    apiSystemMenuButton: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/menu_button/`, params }),
    // 菜单按钮API -- 新增
    apiSystemMenuButtonAdd: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/menu_button/`, params }),
    // 菜单按钮API -- 编辑
    apiSystemMenuButtonEdit: <R = unknown>(params?: RequestParams) => ajaxPut<R>({ url: `/api/system/menu_button/`, params }),
    // 菜单按钮API -- 删除
    apiSystemMenuButtonDelete: <R = unknown>(params?: RequestParams) => ajaxDelete<R>({ url: `/api/system/menu_button/`, params }),
    // 菜单按钮API -- 批量生成
    apiSystemMenuButtonBatchGenerate: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/menu_button/batch_generate/`, params }),
    // 根据角色获取菜单按钮
    apiSystemMenuButtonPermission: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/menu_button/menu_button_permission/`, params }),

    // 获取菜单列
    apiSystemMenuField: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/menu_field/`, params }),
    // 获取菜单列 -- 新增
    apiSystemMenuFieldAdd: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/menu_field/`, params }),
    // 获取菜单列 -- 编辑
    apiSystemMenuFieldEdit: <R = unknown>(params?: RequestParams) => ajaxPut<R>({ url: `/api/system/menu_field/`, params }),
    // 获取菜单列 -- 删除
    apiSystemMenuFieldDelete: <R = unknown>(params?: RequestParams) => ajaxDelete<R>({ url: `/api/system/menu_field/`, params }),
    // 获取所有自定义modles信息
    apiSystemMenuFieldGetModels: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/menu_field/get_models/`, params }),
    // 自动生成列
    apiSystemMenuFieldAutoCreate: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/menu_field/auto_create/`, params }),

    // 部门管理
    apiSystemDept: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/dept/`, params }),
    // 部门管理 -- 新增
    apiSystemDeptAdd: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/dept/`, params }),
    // 部门管理 -- 编辑
    apiSystemDeptEdit: <R = unknown>(params?: RequestParams) => ajaxPut<R>({ url: `/api/system/dept/`, params }),
    // 部门管理 -- 删除
    apiSystemDeptDelete: <R = unknown>(params?: RequestParams) => ajaxDelete<R>({ url: `/api/system/dept/`, params }),
    // 部门管理 -- 禁用启用
    apiSystemDeptSetStatus: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/dept/set_status/`, params }),
    // 部门管理 -- 导出
    apiSystemDeptExport: (queryParams?: ApiParams, params?: RequestParams) => ajaxDownloadExcel({ url: `/api/system/dept/export_data/`, queryParams, params }),

    // 角色管理
    apiSystemRole: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/role/`, params }),
    // 角色管理 -- 新增
    apiSystemRoleAdd: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/role/`, params }),
    // 角色管理 -- 编辑
    apiSystemRoleEdit: <R = unknown>(params?: RequestParams) => ajaxPut<R>({ url: `/api/system/role/`, params }),
    // 角色管理 -- 删除
    apiSystemRoleDelete: <R = unknown>(params?: RequestParams) => ajaxDelete<R>({ url: `/api/system/role/`, params }),
    // 角色管理 -- 禁用启用
    apiSystemRoleSetStatus: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/role/set_status/`, params }),
    // 角色管理 -- 根据角色获取菜单
    apiSystemRoleIdToMenuid: <R = unknown>(id: Id) => ajaxGet<R>({ url: `/api/system/role_id_to_menu/${id}/` }),

    // 权限管理 - 获取角色+权限列表
    apiSystemRolePermission: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/role_permission/`, params }),
    // 权限管理 - 保存
    apiSystemRolePermissionSave: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/role_permission/save_permission/`, params }),

    // 用户管理 - 列表
    apiSystemUser: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/user/`, params }),

    /**
     * 日志管理
     */
    // 日志管理 查询
    systemOperationlog: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/operation_log/`, params }),
    // 日志管理 我的日志
    getOwnerOperationLogs: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/operation_log/getOwnerLogs/`, params }),
    // 日志管理 删除
    systemOperationlogDelete: <R = unknown>(params?: RequestParams) => ajaxDelete<R>({ url: `/api/system/operation_log/`, params }),
    // 日志管理 清空全部日志
    systemOperationlogDeletealllogsDelete: <R = unknown>(params?: RequestParams) => ajaxDelete<R>({ url: `/api/system/operation_log/deletealllogs/`, params }),

    /**
     * 登录日志管理
     */
    // 登录日志管理 查询
    systemLoginlog: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/login_log/`, params }),
    // 登录日志管理 我的日志
    getOwnerLoginlog: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/login_log/getOwnerLogs/`, params }),
    // 登录日志管理 删除
    systemLoginlogDelete: <R = unknown>(params?: RequestParams) => ajaxDelete<R>({ url: `/api/system/login_log/`, params }),
    // 登录日志管理 清空全部日志
    systemLoginlogDeletealllogs: <R = unknown>(params?: RequestParams) => ajaxDelete<R>({ url: `/api/system/login_log/deletealllogs/`, params }),

    /**
     * 字典管理
     */
    // 字典管理
    systemDictionary: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/dictionary/`, params }),
    // 字典管理 -- 新增
    systemDictionaryAdd: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/dictionary/`, params }),
    // 字典管理 -- 编辑
    systemDictionaryEdit: <R = unknown>(params?: RequestParams) => ajaxPut<R>({ url: `/api/system/dictionary/`, params }),
    // 字典管理 -- 删除
    systemDictionaryDelete: <R = unknown>(params?: RequestParams) => ajaxDelete<R>({ url: `/api/system/dictionary/`, params }),
    // 字典管理 -- 设置状态
    systemDictionarySetStatus: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/dictionary/set_status/`, params }),

    /**
     * 系统配置
     */
    // 获取系统配置，无需认证
    getSysConfig: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/getconfig/`, params }),
    // 系统配置
    platformsettingsSysconfig: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/sysconfig/`, params }),
    // 系统配置 -- 新增
    platformsettingsSysconfigAdd: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/sysconfig/`, params }),
    // 系统配置 -- 编辑
    platformsettingsSysconfigEdit: <R = unknown>(params?: RequestParams) => ajaxPut<R>({ url: `/api/system/sysconfig/`, params }),
    // 系统配置 -- 删除
    platformsettingsSysconfigDelete: <R = unknown>(params?: RequestParams) => ajaxDelete<R>({ url: `/api/system/sysconfig/`, params }),
    // 系统配置 -- 保存子项
    platformsettingsSysconfigSavecontent: <R = unknown>(params?: RequestParams) => ajaxPut<R>({ url: `/api/system/sysconfig/save_content/`, params }),
    // 系统配置 -- 获取所有models列表信息
    platformsettingsSysconfigGetmodelsInfoList: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/sysconfig/get_models_info_list/`, params }),

    // 消息公告
    messagesMessagenotice: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/msg/`, params }),
    // 消息公告-新增
    messagesMessagenoticeAdd: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/msg/`, params }),
    // 消息公告-修改
    messagesMessagenoticeEdit: <R = unknown>(params?: RequestParams) => ajaxPut<R>({ url: `/api/system/msg/`, params }),
    // 消息公告-删除
    messagesMessagenoticeDelete: <R = unknown>(params?: RequestParams) => ajaxDelete<R>({ url: `/api/system/msg/`, params }),

    // 我的消息 列表
    getOwnMessage: <R = unknown>(params?: RequestParams) => ajaxGet<R>({ url: `/api/system/msg/ownmsg/`, params }),
    // 我的消息 删除
    delOwnMessage: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/msg/delownmsg/`, params }),
    // 我的消息 设置已读
    readOwnMessage: <R = unknown>(params?: RequestParams) => ajaxPost<R>({ url: `/api/system/msg/readownmsg/`, params }),

    // 文件下载
    downloadFile: (params: DownloadParam) => downloadFile(params),
    getDownloadFile: (params: { url: string; params?: Record<string, string> }) => getDownloadFile(params),
}

export type SystemApi = typeof Api

export default Api
