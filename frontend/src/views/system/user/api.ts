import {
    ajaxPost,
    ajaxDelete,
    ajaxPut,
    ajaxDownloadExcel,
    uploadFileParams,
    downloadFile
} from '@/api/request';
import Api from "@/api/api"
import type { ApiParams, IdParams, PageData, PageQuery } from '@/types/api';
import type { ResetPassParams, SysUser } from '@/types/system';

const api = {
    // 用户管理
    list: (params?: PageQuery) => Api.apiSystemUser<PageData<SysUser>>(params),
    // 用户管理 -- 新增
    add: (params?: Partial<SysUser>) => ajaxPost<SysUser>({ url: `/api/system/user/`, params }),
    // 用户管理 -- 编辑
    edit: (params?: Partial<SysUser>) => ajaxPut<SysUser>({ url: `/api/system/user/`, params }),
    // 用户管理 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/system/user/`, params }),
    // 用户管理 -- 禁用启用
    setStatus: (params?: IdParams) => ajaxPost({ url: `/api/system/user/set_status/`, params }),
    // 用户管理 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/system/user/export_data/`, queryParams, params }),
    // 用户管理 -- 导入
    import: (params: { formData: FormData }) => uploadFileParams({ url: `/api/system/user/import_data/`, params }),
    // 用户管理 -- 下载导入模板
    downloadTemplate: (params?: ApiParams) => downloadFile({ url: `/api/system/user/download_template/`, params }),
    // 用户管理 -- 重置密码
    resetPass: (params?: ResetPassParams) => ajaxPut({ url: `/api/system/user/reset_password/`, params }),
}

export default api
