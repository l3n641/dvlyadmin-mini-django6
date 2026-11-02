import type { SysConfig } from '@/config'
import type { SystemApi } from '@/api/api'
import type { Message } from 'element-plus'

export {}

declare global {
  interface Document {
    webkitIsFullScreen?: boolean
    mozFullScreen?: boolean
    msFullscreenElement?: Element | null
    webkitExitFullscreen?: () => void
    mozCancelFullScreen?: () => void
    msExitFullscreen?: () => void
  }
}

declare module 'vue' {
  interface ComponentCustomProperties {
    $CONFIG: SysConfig
    $API: SystemApi
    $message: Message
  }
}
