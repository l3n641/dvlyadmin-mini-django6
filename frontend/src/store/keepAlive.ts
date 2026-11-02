import { defineStore } from 'pinia'

export const useKeepAliveStore = defineStore('keepAlive', {
    state: () => {
        return {
            routeShow: true,
            keepAliveRoute: [] as string[], // 希望缓存的页面name，如['server']，后台菜单的cache会覆盖此变量
        }
    },
    getters: {},
    actions: {
        // 根据路由更新缓存列表（自动去重）
        updateKeepAlive(route: { name?: string | symbol | null; meta?: { isKeepAlive?: boolean } }) {
            const routeName = route.name ? String(route.name) : ''
            if (route.meta?.isKeepAlive && routeName) {
                if (!this.keepAliveRoute.includes(routeName)) {
                    this.keepAliveRoute = [...this.keepAliveRoute, routeName];
                }
            } else if (!route.meta?.isKeepAlive && routeName) {
                if (this.keepAliveRoute.includes(routeName)) {
                    this.keepAliveRoute = this.keepAliveRoute.filter(name => name !== routeName);
                }
            }
        },
        // 清空所有缓存
        clearKeepAlive() {
            this.keepAliveRoute = [];
        },
    },
    persist: [
        {
            pick: ['keepAliveRoute'],
            storage: sessionStorage,
        }
    ],
})
