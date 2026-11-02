/*
 * @Descripttion: 工具集
 * @version: 1.1
 * @LastEditors: lybbn
 * @LastEditTime: 2024/07/13
 * @Program: django-vue-lyadmin mini
 */

import CryptoJS from 'crypto-js'
import appConfig from '@/config'
import Cookies from 'js-cookie'
import useClipboard from 'vue-clipboard3'
const { toClipboard } = useClipboard()
import { MsgError, MsgOk } from '@/utils/message'

export function safeDelete(obj: object | null | undefined, key: PropertyKey) {
	try {
		if (obj && typeof obj === 'object') {
			delete (obj as Record<PropertyKey, unknown>)[key]
		}
	} catch (e) {
		console.warn('删除属性失败:', e)
	}
}

// 拷贝文字
export const copyText = async function (content: string) {
    try {
        await toClipboard(content)
        MsgOk('复制成功')
    } catch (e) {
        MsgError('复制失败')
    }
}

// 数据拷贝
export const deepClone = function<T>(data: T): T {
    if (data) {
       return JSON.parse(JSON.stringify(data))
    }
    return data
}

export const autoStorage = {
	set(key: string, val: unknown) {
		// 过期时间（秒），0 表示永不过期
		const datetime: number = 0
		let newVal: string = typeof val === 'string' ? val : String(val)
		// 加密
		if (appConfig.LS_ENCRYPTION === "AES") {
			const encVal = crypto.AES.encrypt(JSON.stringify(val), appConfig.LS_ENCRYPTION_KEY)
			newVal = JSON.stringify({
				content: encVal,
				datetime: datetime === 0 ? 0 : new Date().getTime() + datetime * 1000
			})
		} else if (typeof val === 'object' && val !== null) {
			newVal = JSON.stringify(val)
		}
		
		appConfig.STORAGE_METHOD === "localStorage" ? window.localStorage.setItem(key, newVal) : window.sessionStorage.setItem(key, newVal)
	},
	get<T = unknown>(key: string): T | null {
		try {
			const result = appConfig.STORAGE_METHOD === "localStorage" ? window.localStorage.getItem(key) : window.sessionStorage.getItem(key)
			if (result != null) {
				// 解密
				if (appConfig.LS_ENCRYPTION === "AES") {
					const parsed = JSON.parse(result)
					let nowTime = new Date().getTime()
					if (nowTime > parsed.datetime && parsed.datetime !== 0) {
						autoStorage.remove(key)
						return null
					}
					return JSON.parse(crypto.AES.decrypt(parsed.content, appConfig.LS_ENCRYPTION_KEY)) as T
				}
				if (result === "true") {
					return true as T
				} else if (result === "false") {
					return false as T
				}
				try {
					return JSON.parse(result) as T
				} catch {
					return result as T
				}
			}
			return null
		} catch (err) {
            return null
        }
	},
	remove(key: string) {
        appConfig.STORAGE_METHOD === "localStorage" ? window.localStorage.removeItem(key) : window.sessionStorage.removeItem(key)
	},
	clear() {
        appConfig.STORAGE_METHOD === "localStorage" ? window.localStorage.clear() : window.sessionStorage.clear()
		Cookies.remove('logintoken')
	},
	clearAll() {
		window.localStorage.clear()
		window.sessionStorage.clear()
	}
}

export const getToken = function(key: string = 'logintoken'): string | null {
    return autoStorage.get<string>(key)
}

export const setToken = function(key: string = 'logintoken', val: string) {
    return autoStorage.set(key, val)
}

export const getRereshToken = function(key: string = 'refreshtoken'): string | null {
    return autoStorage.get<string>(key)
}

export const setRefreshToken = function(key: string = 'refreshtoken', val: string) {
    return autoStorage.set(key, val)
}

export const Local = {
    // 设置永久缓存
	set(key: string, val: unknown) {
		window.localStorage.setItem(key, JSON.stringify(val))
	},
	// 获取永久缓存
	get<T = unknown>(key: string): T | null {
		const json = window.localStorage.getItem(key)
		return json ? JSON.parse(json) : null
	},
	// 移除永久缓存
	remove(key: string) {
		window.localStorage.removeItem(key)
	},
	// 移除全部永久缓存
	clear() {
		window.localStorage.clear()
	},
}

export const Session = {
    // 设置临时缓存
	set(key: string, val: unknown) {
		window.sessionStorage.setItem(key, JSON.stringify(val))
	},
	// 获取临时缓存
	get<T = unknown>(key: string): T | null {
		const json = window.sessionStorage.getItem(key)
		return json ? JSON.parse(json) : null
	},
	// 移除临时缓存
	remove(key: string) {
		window.sessionStorage.removeItem(key)
	},
	// 移除全部临时缓存
	clear() {
		window.sessionStorage.clear()
	},
}

export const dateFormat = function (dateInput: string | number | Date, fmt: string = 'yyyy-MM-dd hh:mm:ss'): string {
	const date = new Date(dateInput)
	const o: Record<string, number> = {
		"M+" : date.getMonth() + 1,                 // 月份
		"d+" : date.getDate(),                    // 日
		"h+" : date.getHours(),                   // 小时
		"m+" : date.getMinutes(),                 // 分
		"s+" : date.getSeconds(),                 // 秒
		"q+" : Math.floor((date.getMonth() + 3) / 3), // 季度
		"S"  : date.getMilliseconds()             // 毫秒
	}
	if (/(y+)/.test(fmt)) {
		fmt = fmt.replace(RegExp.$1, (date.getFullYear() + "").substring(4 - RegExp.$1.length))
	}
	for (const k in o) {
		if (new RegExp("(" + k + ")").test(fmt)) {
			fmt = fmt.replace(RegExp.$1, (RegExp.$1.length === 1) ? (o[k].toString()) : (("00" + o[k]).substring(("" + o[k]).length)))
		}
	}
	return fmt
}

/** AES 加解密配置 */
export interface AesConfig {
	iv?: string
	mode?: keyof typeof CryptoJS.mode
	padding?: keyof typeof CryptoJS.pad
}

export const crypto = {
	// MD5加密
	MD5(data: string): string {
		return CryptoJS.MD5(data).toString()
	},
	// BASE64加解密
	BASE64: {
		encrypt(data: string): string {
			return CryptoJS.enc.Base64.stringify(CryptoJS.enc.Utf8.parse(data))
		},
		decrypt(cipher: string): string {
			return CryptoJS.enc.Base64.parse(cipher).toString(CryptoJS.enc.Utf8)
		}
	},
	// AES加解密
	AES: {
		encrypt(data: string, secretKey: string, config: AesConfig = {}): string {
			if (secretKey.length % 8 !== 0) {
				console.warn("[lybbn error]: 秘钥长度需为8的倍数，否则解密将会失败。")
			}
			const result = CryptoJS.AES.encrypt(data, CryptoJS.enc.Utf8.parse(secretKey), {
				iv: CryptoJS.enc.Utf8.parse(config.iv || ""),
				mode: CryptoJS.mode[config.mode || "ECB"],
				padding: CryptoJS.pad[config.padding || "Pkcs7"]
			})
			return result.toString()
		},
		decrypt(cipher: string, secretKey: string, config: AesConfig = {}): string {
			const result = CryptoJS.AES.decrypt(cipher, CryptoJS.enc.Utf8.parse(secretKey), {
				iv: CryptoJS.enc.Utf8.parse(config.iv || ""),
				mode: CryptoJS.mode[config.mode || "ECB"],
				padding: CryptoJS.pad[config.padding || "Pkcs7"]
			})
			return CryptoJS.enc.Utf8.stringify(result)
		}
	}
}

/** 兼容各浏览器厂商前缀的全屏元素 */
export interface FullscreenElement extends HTMLElement {
	msRequestFullscreen?: () => void
	mozRequestFullScreen?: () => void
	webkitRequestFullscreen?: () => void
}

export const fullScreen = function (element: FullscreenElement) {
	const doc = document
	const isFull = !!(doc.webkitIsFullScreen || doc.mozFullScreen || doc.msFullscreenElement || doc.fullscreenElement)
	if (isFull) {
		if (doc.exitFullscreen) {
			doc.exitFullscreen()
		} else if (doc.msExitFullscreen) {
			doc.msExitFullscreen()
		} else if (doc.mozCancelFullScreen) {
			doc.mozCancelFullScreen()
		} else if (doc.webkitExitFullscreen) {
			doc.webkitExitFullscreen()
		}
	} else {
		if (element.requestFullscreen) {
			element.requestFullscreen()
		} else if (element.msRequestFullscreen) {
			element.msRequestFullscreen()
		} else if (element.mozRequestFullScreen) {
			element.mozRequestFullScreen()
		} else if (element.webkitRequestFullscreen) {
			element.webkitRequestFullscreen()
		}
	}
}

// 检查是否为IP
/** el-form 自定义校验规则参数 */
export interface ValidatorRule {
	required?: boolean
}

export const checkIsIp = function(rule: ValidatorRule, value: string | null | undefined, callback: (error?: Error) => void) {
    if (value === '' || typeof value === 'undefined' || value == null) {
		const required = rule.required
		if (!required) {
			callback()
			return
		}
        callback(new Error("请输入IP"))
    } else {
        const reg = /^(\d{1,2}|1\d\d|2[0-4]\d|25[0-5])\.(\d{1,2}|1\d\d|2[0-4]\d|25[0-5])\.(\d{1,2}|1\d\d|2[0-4]\d|25[0-5])\.(\d{1,2}|1\d\d|2[0-4]\d|25[0-5])$/
        if (!reg.test(value) && value !== '') {
            callback(new Error("请输入正确IP"))
        } else {
            callback()
        }
    }
}

// 检查是否为IPv4 子网
export const checkIsIpv4Subnet = function(rule: ValidatorRule, value: string | null | undefined, callback: (error?: Error) => void) {
    if (value === '' || typeof value === 'undefined' || value == null) {
		const required = rule.required
		if (!required) {
			callback()
			return
		}
        callback(new Error("请输入子网"))
    } else {
        const reg = /^((25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)(\/(3[0-2]|[12]?[0-9]))$/
        if (!reg.test(value) && value !== '') {
            callback(new Error("请输入正确ipv4网段"))
        } else {
            callback()
        }
    }
}

// 检查是否为有效容器 镜像名:标签 形式（镜像名必须）
export const checkIsDockerImageAndTag = function(rule: ValidatorRule, value: string | null | undefined, callback: (error?: Error) => void) {
    if (value === '' || typeof value === 'undefined' || value == null) {
		const required = rule.required
		if (!required) {
			callback()
			return
		}
        callback(new Error("请输入必填项，如：mysql:latest"))
    } else {
        const reg = /^[a-zA-Z0-9@:/\.-_,]{1,200}(?::[a-zA-Z0-9@:/\.-_,]{1,200})?$/
        if (!reg.test(value) && value !== '') {
            callback(new Error("格式错误：支持字母、数字、@:/.-_ 且长度1-200"))
        } else {
            callback()
        }
    }
}

// 触发全屏
export const triggerFullScreen = function(element: FullscreenElement) {
	if (element.requestFullscreen) {
		element.requestFullscreen()
	} else if (element.mozRequestFullScreen) {
		element.mozRequestFullScreen()
	} else if (element.webkitRequestFullscreen) {
		element.webkitRequestFullscreen()
	} else if (element.msRequestFullscreen) {
		element.msRequestFullscreen()
	}
}

// 退出全屏
export const exitFullScreen = function() {
	const doc = document
	const exitMethod = doc.exitFullscreen || doc.mozCancelFullScreen || doc.webkitExitFullscreen
	const win = window as Window & { ActiveXObject?: new (name: string) => { SendKeys: (keys: string) => void } }
	if (exitMethod) {
		exitMethod.call(document)
	} else if (typeof win.ActiveXObject !== "undefined") { // IE
		const wscript = new win.ActiveXObject("WScript.Shell")
		if (wscript) wscript.SendKeys("{F11}")
	}
}

// 字节转换，到指定单位结束 is_unit：是否显示单位 fixed：小数点位置 end_unit：结束单位
export const formatUnitSize = function (bytes: number | string | undefined, is_unit: boolean = true, fixed: number = 2, end_unit: string = ''): string | number | undefined {
    if (bytes === undefined) return 0

    let numBytes = typeof bytes === 'string' ? parseInt(bytes) : bytes
    
    const unit = [' B', ' KB', ' MB', ' GB', 'TB']
    const divisor = 1024

    for (let i = 0; i < unit.length; i++) {
        if ((end_unit && unit[i].trim() === end_unit.trim()) || (!end_unit && numBytes < divisor)) {
            const val = i === 0 ? numBytes : (fixed === 0 ? numBytes : numBytes.toFixed(fixed))
            return is_unit ? val + unit[i] : parseFloat(String(val))
        }
        numBytes /= divisor
    }
}

export const downloadFileContent = function (content: BlobPart, fileName: string) {
    const downloadUrl = window.URL.createObjectURL(new Blob([content]))
    const a = document.createElement('a')
    a.style.display = 'none'
    a.href = downloadUrl
    a.download = fileName
    const event = new MouseEvent('click')
    a.dispatchEvent(event)
}

export const addCopySuffix = function (name: string): string {
	const parts = name.split('.')
	if (parts.length > 1) {
	  	// 如果有扩展名，则在扩展名之前加上'-副本'
	  	return parts.slice(0, -1).join('.') + '-副本.' + parts[parts.length - 1]
	} else {
	  	// 如果没有扩展名，则在最后加上'-副本'
	  	return name + '-副本'
	}
}

export const getFileExt = function (fileName: string): string {
	// 从文件名中获取扩展名
	const lastDotIndex = fileName.lastIndexOf('.')
	if (lastDotIndex === -1) {
		return ''
	} else {
		return fileName.substring(lastDotIndex + 1).toLowerCase()
	}
}

// 生成指定长度随机字符串
export const generateRandomString = function (length: number): string {
	const characters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
	let result = ''
	for (let i = 0; i < length; i++) {
	  const randomIndex = Math.floor(Math.random() * characters.length)
	  result += characters.charAt(randomIndex)
	}
	return result
}

// 获取路径中的文件名，如果为目录则获取目录名
export const getFileNameFromPath = function(path: string): string {
	const isWindowsPath = /^[A-Za-z]:\//.test(path)
	if (isWindowsPath) {
		if (path.length > 3) {
			path = path.replace(/\/$/, '')
		} else {
			return ""
		}
	} else {
		if (path.length > 1) {
			path = path.replace(/\/$/, '')
		}
		if (path === "/") {
			return ""
		}
	}
    // 使用 split('/') 将路径按照斜杠分割成数组，并取最后一个元素作为文件名
    const parts = path.split('/')
    return parts[parts.length - 1]
}

// 获取assets静态资源
export const getAssetsFile = (fileName: string = "", forder: string | null = null): string | undefined => {
	const path = forder ? `/src/assets/lybbn/imgs/${forder}/${fileName}` : `/src/assets/lybbn/imgs/${fileName}`
	const modules = import.meta.glob<{ default: string }>(`@/assets/lybbn/imgs/**/*.{png,svg,jpg,jpeg}`, { eager: true })
	if (modules[path]) return modules[path].default
	return undefined
}

export const formatSecondsTime = (seconds: number): string => {
	if (seconds < 60) {
	  return `${seconds}秒`
	} else if (seconds < 3600) {
	  const mins = Math.floor(seconds / 60)
	  const secs = seconds % 60
	  return `${mins}分钟${secs}秒`
	} else {
	  const hours = Math.floor(seconds / 3600)
	  const mins = Math.floor((seconds % 3600) / 60)
	  const secs = seconds % 60
	  return `${hours}小时${mins}分钟${secs}秒`
	}
}

export const UnitsTime = [
    { label: "秒", value: 's' },
    { label: "分钟", value: 'm' },
    { label: "小时", value: 'h' },
    { label: "天", value: 'd' },
    { label: "周", value: 'w' },
    { label: "月", value: 'M' },
    { label: "年", value: 'y' },
]

export const isEmpty = function(value: unknown): boolean {
	if (value === null || value === undefined) {
		return true
	}

	if (typeof value === 'string' && value.trim() === '') {
		return true
	}

	if (Array.isArray(value) && value.length === 0) {
		return true
	}

	if (typeof value === 'object' && Object.keys(value).length === 0) {
		return true
	}

	return false
}

export function isNumber(value: unknown): value is number {
	return typeof value === 'number' && !isNaN(value)
}

export function formatTimestampDatetime(timestamp: number | string | null | undefined): string {
	if (!timestamp) {
	  return ''
	}
	if (!isNumber(timestamp)) {
		return timestamp
	}
	if (timestamp < 1000000000000) {
		timestamp = timestamp * 1000
	}
	const date = new Date(timestamp)
	
	const year = date.getFullYear()
	const month = ('0' + (date.getMonth() + 1)).slice(-2)
	const day = ('0' + date.getDate()).slice(-2)
	const hour = ('0' + date.getHours()).slice(-2)
	const minute = ('0' + date.getMinutes()).slice(-2)
	const second = ('0' + date.getSeconds()).slice(-2)

	return `${year}-${month}-${day} ${hour}:${minute}:${second}`
}

export function formatTimestampDate(timestamp: number | string | null | undefined): string {
	if (!timestamp) {
	  return ''
	}
	if (!isNumber(timestamp)) {
		return timestamp
	}
	if (timestamp < 1000000000000) {
		timestamp = timestamp * 1000
	}
	const date = new Date(timestamp)
	
	const year = date.getFullYear()
	const month = ('0' + (date.getMonth() + 1)).slice(-2)
	const day = ('0' + date.getDate()).slice(-2)
	const hour = ('0' + date.getHours()).slice(-2)
	const minute = ('0' + date.getMinutes()).slice(-2)
	const second = ('0' + date.getSeconds()).slice(-2)

	return `${year}-${month}-${day}`
}

export function convertToBeijingTime(utcString: string): string {
	if (!utcString) { return utcString }
	const utcDate = new Date(utcString)

	const year = utcDate.getUTCFullYear()
	const month = utcDate.getUTCMonth()
	const date = utcDate.getUTCDate()
	const hours = utcDate.getUTCHours()
	const minutes = utcDate.getUTCMinutes()
	const seconds = utcDate.getUTCSeconds()

	const beijingDate = new Date(Date.UTC(year, month, date, hours + 8, minutes, seconds))
	return beijingDate.toISOString().slice(0, 19).replace('T', ' ')
}

export function isNull(value: unknown): value is null | undefined {
	return (value === null) || (value === undefined)
}

export function getTableHeight(tableSelectHeight: number, allowPage: boolean = true): number {
    const pagination_height = allowPage ? 176 : 0
    const height = (window.innerHeight || document.documentElement.clientHeight || document.body.clientHeight) - tableSelectHeight
    const ua = navigator.userAgent
    if (ua && /Android/.test(ua)) {
        return 700
    } else if (ua && /iPhone|ipad|ipod|ios/.test(ua)) {
        return 700
    } else {
        return height - pagination_height
    }
}

/**
 * 从响应头解析文件名（兼容 RFC 5987 和传统格式）
 */
export function extractFilenameFromHeaders(headers: Record<string, unknown>): string | null {
	const disposition = headers['content-disposition']
	if (typeof disposition !== 'string') return null
	if (!disposition) return null

	// 1. 匹配 RFC 5987 格式（现代浏览器）：filename*=UTF-8''中文名.xlsx
	const utf8Filename = disposition.match(/filename\*=UTF-8''([^;]+)/i)
	if (utf8Filename) {
		return decodeURIComponent(utf8Filename[1])
	}

	// 2. 匹配传统格式：filename="%E4%B8%AD%E6%96%87.xlsx"
	const legacyFilename = disposition.match(/filename="([^"]+)"/i)
	if (legacyFilename) {
		return decodeURIComponent(legacyFilename[1])
	}

	// 3. 无引号格式：filename=%E4%B8%AD%E6%96%87.xlsx
	const rawFilename = disposition.match(/filename=([^;]+)/i)
	if (rawFilename) {
		return decodeURIComponent(rawFilename[1].trim())
	}

	return null
}

/**
 * 时间日期格式化
 */
export const dateFormats = (dateObj: Date | string, format: string): string => {
	if (typeof dateObj === 'string') {
		return dateObj
	}
	const date: Record<string, number> = {
		'M+': dateObj.getMonth() + 1,
		'd+': dateObj.getDate(),
		'h+': dateObj.getHours(),
		'm+': dateObj.getMinutes(),
		's+': dateObj.getSeconds(),
		'q+': Math.floor((dateObj.getMonth() + 3) / 3),
		'S+': dateObj.getMilliseconds()
	}
	if (/(y+)/i.test(format)) {
		format = format.replace(RegExp.$1, (dateObj.getFullYear() + '').substring(4 - RegExp.$1.length))
	}
	for (const k in date) {
		if (new RegExp('(' + k + ')').test(format)) {
			format = format.replace(RegExp.$1, RegExp.$1.length === 1
			? date[k].toString() : ('00' + date[k]).substring(('' + date[k]).length))
		}
	}
	return format
}
