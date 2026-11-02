import {
    ajaxGet,
    ajaxPost,
    ajaxDelete,
    ajaxPut
} from '@/api/request';
import type { IdParams, PageData, PageQuery } from '@/types/api';
import type { SysRole } from '@/types/system';

const api = {
    // 角色管理
    list: (params?: PageQuery) => ajaxGet<PageData<SysRole>>({ url: `/api/system/role/`, params }),
    // 角色管理 -- 新增
    add: (params?: Partial<SysRole>) => ajaxPost<SysRole>({ url: `/api/system/role/`, params }),
    // 角色管理 -- 编辑
    edit: (params?: Partial<SysRole>) => ajaxPut<SysRole>({ url: `/api/system/role/`, params }),
    // 角色管理 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/system/role/`, params }),
    // 角色管理 -- 禁用启用
    setStatus: (params?: IdParams) => ajaxPost({ url: `/api/system/role/set_status/`, params }),
}

export default api
