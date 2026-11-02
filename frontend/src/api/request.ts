import axios, {
    type InternalAxiosRequestConfig,
    type AxiosResponse,
    type AxiosRequestConfig,
    type AxiosProgressEvent,
    type AxiosError,
    type Method,
} from 'axios';
import { ElMessage, ElMessageBox } from 'element-plus'
import { getToken, autoStorage, getRereshToken, setToken, setRefreshToken } from '@/utils/util'
import sysConfig from "@/config"
import { cancelRequestState } from "@/store/cancelRequest";
import type { ApiParams, ApiResponse, Id } from '@/types/api'

const API_BASE_URL: string = sysConfig.API_URL

/** 请求参数：普通对象或 FormData */
export type RequestParams = ApiParams | FormData | object

export interface AjaxOption {
    url: string
    params?: RequestParams
    queryParams?: ApiParams
    id?: Id
}

type AjaxMethod = 'GET' | 'GET2' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'

interface RefreshTokenResponse {
    code?: number
    access: string
    refresh: string
}

const request = axios.create({
    timeout: sysConfig.TIMEOUT,
});

request.interceptors.request.use((config: InternalAxiosRequestConfig) => {
    const cancelRequest = cancelRequestState()
	config.cancelToken = new axios.CancelToken(cancel => {
    	cancelRequest.addCancelToken(cancel)
  	})
    return config
})

const alertLoginExpired = () => {
    ElMessageBox.alert('登录信息失效,请重新登录！', '登录失效', {
        confirmButtonText: '确定',
        type: 'warning',
        callback: () => {
            // 跳转登录页 callback点击确定按钮后的回调函数
            autoStorage.clear()
            ElMessage.success('已退出登录!')
            window.location.href = "/"
        }
    })
}

// http response 拦截器
request.interceptors.response.use(
    async (response: AxiosResponse) => {
        if (response.data?.code === 4001 || response.data?.code === 401) {
            try {
                const refreshToken = getRereshToken()
                const refreshResponse = await axios.post<RefreshTokenResponse>(API_BASE_URL + '/api/token/refresh/', {
                    refresh: refreshToken,
                });
                if (Object.prototype.hasOwnProperty.call(refreshResponse.data, "code") && refreshResponse.data.code === 4001) {
                    alertLoginExpired()
                } else {
                    // 刷新成功，将新的 Access Token 存储起来
                    setToken('logintoken', refreshResponse.data.access)
                    setRefreshToken('refreshtoken', refreshResponse.data.refresh)
                    response.data.msg = "已自动刷新登录信息"
                }
                return response
            } catch (refreshError) {
                console.error('Failed to refresh access token:', refreshError);
                // 刷新 Token 失败，可能是 Refresh Token 过期了,需要重新登录
                alertLoginExpired()
                return response
            }
        } else {
            return response
        }
    },
    (error: AxiosError) => {
        if (error.response && error.response.status === 404) {
            if (import.meta.env.PROD) {
                window.location.href = "/404"
                return
            }
        } else if (error.message === "canceled") {
			return new Promise(() => {})
		} else if (error.message && error.message.indexOf('timeout') !== -1) {
			ElMessage.error('网络超时');
		} else if (error.message === 'Network Error') {
            if (error.config?.data === '{"action":"restart","type":"panel"}') {
                return new Promise(() => {})
            } else if (error.config?.data === '{"action":"restart","type":"server"}') {
                return new Promise(() => {})
            }
			ElMessage.error('网络连接错误');
		} else {
			if (error.response && error.response.data) {
                ElMessage.error(error.response.statusText);
            } else {
                ElMessage.error('接口路径找不到')
            }
		}
		return Promise.reject(error);
	}
)

const isFormData = (val: unknown): val is FormData => Object.prototype.toString.call(val) === '[object FormData]'

/** 取出参数中的 id 用于拼接 RESTful 路径 */
const getParamId = (params: RequestParams): string => {
    if (isFormData(params)) return ''
    const id = (params as ApiParams).id
    return id ? `${id}/` : ''
}

function ajax<T>(opt: AjaxOption, method: AjaxMethod): Promise<ApiResponse<T>> {
    const token = getToken()
    let params: RequestParams

    if (opt.params) {
        // 对传入的参数进行深拷贝，防止传入的参数对象被页面上其他逻辑改变，导致签名错误
        if (!isFormData(opt.params)) {
            params = JSON.parse(JSON.stringify(opt.params));
        } else {
            params = opt.params
        }
    } else {
        params = {}
    }

    const headers = {
        Authorization: sysConfig.TOKEN_PREFIX + token,
    }

    let config: AxiosRequestConfig
    if (method === 'PUT' || method === 'DELETE') {
        config = {
            url: API_BASE_URL + opt.url + getParamId(params),
            method: method,
            headers,
            data: params
        }
    } else if (method === 'GET2') {
        // 单例详情获取
        config = {
            url: API_BASE_URL + opt.url + getParamId(params),
            method: 'GET',
            headers,
            data: params
        }
    } else {
        config = {
            url: API_BASE_URL + opt.url,
            method: method as Method,
            headers,
        }
        if (method === "GET") config.params = params;
        if (method === "POST" || method === "PATCH") config.data = params;
    }
    return request.request<ApiResponse<T>>(config).then(res => res.data)
}

function isEmpty(query: unknown): boolean {
    return (
        query === "" ||
        query === null ||
        query === undefined ||
        (typeof query === 'object' && Object.keys(query).length === 0)
    )
}

/**
 * 构建URL参数
 */
const buildUrlQuery = (baseUrl: string, queryParams?: ApiParams): string => {
    if (!queryParams || isEmpty(queryParams)) {
        return baseUrl
    }

    const queryString = Object.entries(queryParams)
        .filter(([, value]) => value !== undefined && value !== null)
        .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
        .join('&');

    return queryString ? `${baseUrl}?${queryString}` : baseUrl;
}

export function ajaxGet<T = unknown>(opt: AjaxOption) {
    return ajax<T>(opt, "GET")
}
export function ajaxPut<T = unknown>(opt: AjaxOption) {
    return ajax<T>(opt, "PUT")
}
export function ajaxDelete<T = unknown>(opt: AjaxOption) {
    return ajax<T>(opt, "DELETE")
}
export function ajaxPost<T = unknown>(opt: AjaxOption) {
    return ajax<T>(opt, "POST")
}
export function ajaxPatch<T = unknown>(opt: AjaxOption) {
    return ajax<T>(opt, "PATCH")
}
// 单例详情获取get /api/test/12xxxxxxxx/
export function ajaxGetDetailByID<T = unknown>(opt: AjaxOption) {
    return ajax<T>(opt, "GET2")
}
// 下载excel文件流（blob）
export function ajaxDownloadExcel(opt: AjaxOption): Promise<AxiosResponse<Blob>> {
    const token = getToken()
    const config: AxiosRequestConfig = {
        url: buildUrlQuery(API_BASE_URL + opt.url, opt.queryParams),
        method: 'POST',
        headers: {
            Authorization: sysConfig.TOKEN_PREFIX + token,
        },
        responseType: 'blob', // 此属性非常重要，不然数据是乱码
        data: opt.params ? JSON.parse(JSON.stringify(opt.params)) : {}
    }
    return new Promise((resolve) => {
        request.request<Blob>(config).then(res => {
            resolve(res)
        }).catch(res => {
            resolve(res)
        })
    })
}

// websocket获取jwt请求token
export function getJWTAuthorization(): string {
    const token = getToken()
    const jwt = 'JWTlybbn' + token
    return jwt
}

export interface DownloadParam {
    url: string
    params?: ApiParams
}

export function downloadFile(param: DownloadParam): Promise<AxiosResponse<Blob>> {
    const token = getToken()
    return axios<Blob>({
        method: "post",
        url: API_BASE_URL + param.url,
        headers: {
            Authorization: 'JWT ' + token,
        },
        data: param.params ? JSON.parse(JSON.stringify(param.params)) : null,
        responseType: 'blob'
    });
}

export function getDownloadFile(param: { url: string; params?: Record<string, string> }) {
    const urlParams = new URLSearchParams(param.params);
    let url = API_BASE_URL + param.url;
    url += '?' + urlParams.toString()
    window.location.href = url
}

export interface UploadImgParams {
    file: Blob | File
    onProgress?: (e: { percent: number }) => void
}

// 上传图片
export function uploadImg<T = unknown>(param: { url: string; params: UploadImgParams }): Promise<ApiResponse<T>> {
    const formData = new FormData()
    formData.append('file', param.params.file)
    const token = getToken()
    return axios<ApiResponse<T>>({
        method: 'post',
        url: API_BASE_URL + param.url,
        headers: {
            'Content-Type': 'multipart/form-data',
            Authorization: sysConfig.TOKEN_PREFIX + token,
        },
        data: formData,
        onUploadProgress: (progressEvent: AxiosProgressEvent) => {
            const loadProgress = progressEvent.total ? (progressEvent.loaded / progressEvent.total * 100) : 0
            if (param.params.onProgress) {
                param.params.onProgress({ percent: loadProgress })
            }
        }
    }).then(res => res.data);
}

export function uploadFile<T = unknown>(param: { url: string; formData: FormData }, onProgress?: (e: AxiosProgressEvent) => void): Promise<ApiResponse<T>> {
    const token = getToken()
    return axios<ApiResponse<T>>({
        method: 'post',
        url: API_BASE_URL + param.url,
        headers: {
            'Content-Type': 'multipart/form-data',
            Authorization: sysConfig.TOKEN_PREFIX + token,
        },
        data: param.formData,
        onUploadProgress: (progressEvent) => {
            if (onProgress) {
                onProgress(progressEvent);
            }
        },
    }).then(response => response.data)
}

export function uploadFileParams<T = unknown>(param: { url: string; params: { formData: FormData } }, onProgress?: (e: AxiosProgressEvent) => void): Promise<ApiResponse<T>> {
    const token = getToken()
    return axios<ApiResponse<T>>({
        method: 'post',
        url: API_BASE_URL + param.url,
        headers: {
            'Content-Type': 'multipart/form-data',
            Authorization: sysConfig.TOKEN_PREFIX + token,
        },
        data: param.params.formData,
        onUploadProgress: (progressEvent) => {
            if (onProgress) {
                onProgress(progressEvent);
            }
        },
    }).then(response => response.data)
}

export default request;
