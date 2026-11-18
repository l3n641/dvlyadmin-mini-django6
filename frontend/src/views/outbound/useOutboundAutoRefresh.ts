import { onActivated, onBeforeUnmount, onDeactivated, onMounted } from 'vue'
import { useRoute } from 'vue-router'

export const ROUTE_RECLICK_EVENT = 'ly-route-reclick'

/**
 * 监听 keep-alive 页面再次激活以及同路由菜单/标签重复点击事件，自动刷新列表数据
 */
export function useOutboundAutoRefresh(refreshFn: () => void) {
    const route = useRoute()
    const currentPath = route.path
    let hasDeactivated = false

    const handleRouteReclick = (event: Event) => {
        const customEvent = event as CustomEvent<{ path?: string }>
        if (customEvent.detail?.path === currentPath) {
            refreshFn()
        }
    }

    onMounted(() => {
        window.addEventListener(ROUTE_RECLICK_EVENT, handleRouteReclick)
    })

    onBeforeUnmount(() => {
        window.removeEventListener(ROUTE_RECLICK_EVENT, handleRouteReclick)
    })

    onDeactivated(() => {
        hasDeactivated = true
    })

    onActivated(() => {
        if (hasDeactivated) {
            hasDeactivated = false
            refreshFn()
        }
    })
}
