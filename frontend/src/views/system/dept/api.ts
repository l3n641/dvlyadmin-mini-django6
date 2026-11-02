import {
    ajaxGet,
    ajaxPost,
    ajaxDelete,
    ajaxPut,
    ajaxDownloadExcel,
    uploadFileParams,
    downloadFile
} from '@/api/request';
import type { ApiParams, IdParams, PageData, PageQuery } from '@/types/api';
import type { SysDept } from '@/types/system';

const api = {
    // 部门管理
    list: (params?: PageQuery) => ajaxGet<PageData<SysDept>>({ url: `/api/system/dept/`, params }),
    // 部门管理 -- 新增
    add: (params?: Partial<SysDept>) => ajaxPost<SysDept>({ url: `/api/system/dept/`, params }),
    // 部门管理 -- 编辑
    edit: (params?: Partial<SysDept>) => ajaxPut<SysDept>({ url: `/api/system/dept/`, params }),
    // 部门管理 -- 删除
    del: (params?: IdParams) => ajaxDelete({ url: `/api/system/dept/`, params }),
    // 部门管理 -- 禁用启用
    setStatus: (params?: IdParams) => ajaxPost({ url: `/api/system/dept/set_status/`, params }),
    // 部门管理 -- 导出
    export: (queryParams?: ApiParams, params?: ApiParams) => ajaxDownloadExcel({ url: `/api/system/dept/export_data/`, queryParams, params }),
    // 部门管理 -- 导入
    import: (params: { formData: FormData }) => uploadFileParams({ url: `/api/system/dept/import_data/`, params }),
    // 部门管理 -- 下载导入模板
    downloadTemplate: (params?: ApiParams) => downloadFile({ url: `/api/system/dept/download_template/`, params }),
}

export default api
