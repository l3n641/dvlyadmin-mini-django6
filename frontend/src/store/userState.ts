import { defineStore } from 'pinia';
import type { Component } from 'vue';
import type { Router, RouteRecordRaw, RouteRecordName } from 'vue-router';
import Api from '@/api/api'
import config from '@/config'
import XEUtils from "xe-utils";
import { dynamicRoutes } from '@/router/routes';
import { generateLocalRoutes, initRoutes, resetDynamicRoutes } from '@/utils/routeGenerator'
import { useKeepAliveStore } from "@/store/keepAlive";
import defaultLogo from '@/assets/lybbn/imgs/logo.png'
import type { Id } from '@/types/api'

export interface UserRoleInfo {
    id?: Id
    name: string
    key?: string
}

export interface UserInfo {
    id?: Id
    username: string
    nickname?: string
    name?: string
    avatar?: string
    gender?: number
    mobile?: string
    email?: string
    department?: string
    dept?: Id
    dept_info?: { dept_id?: Id; dept_name?: string }
    role?: Id[]
    role_info?: UserRoleInfo[]
    create_datetime?: string
    last_login?: string
}

export interface UserSysConfig {
    sysVersion: string
    loginCaptcha: boolean
    logo: string
    systitle: string
}

/** 后端 web_router 返回的菜单项 */
export interface BackendMenuItem {
    id: Id
    parent: Id | null
    web_path: string
    component?: string
    component_name: string
    type: number
    link_url?: string
    name: string
    icon?: string
    visible?: boolean
    cache?: boolean
    redirect?: string
    children?: BackendMenuItem[]
}

/** 转换后的菜单路由项 */
export interface MenuRouteMeta {
    type?: number
    link?: string
    title?: string
    icon?: string
    hidden?: boolean
    requiresAuth?: boolean
    requireAuth?: boolean
    isKeepAlive?: boolean
    isDynamic?: boolean
    affix?: boolean
    componentPath?: string | null
    [key: string]: unknown
}

export interface MenuRouteItem {
    id?: Id
    parent?: Id | null
    path: string
    name?: RouteRecordName
    redirect?: string
    component?: () => Promise<Component>
    meta: MenuRouteMeta
    children?: MenuRouteItem[]
}

export interface PermissionsState {
    menus: BackendMenuItem[]
    buttons: string[]
    columns: Record<string, Record<string, unknown>>[]
}

export const useUserState = defineStore('userState', {
	state: () => {
        return {
            userInfo: {
                username: ""
            } as UserInfo,
            sysConfig: {
                sysVersion: config.APP_VER,
                loginCaptcha: false,
                logo: defaultLogo,
                systitle: config.APP_NAME
            } as UserSysConfig,
            // 完整菜单树 (用于菜单渲染),是获取后台菜单转换后的路由配置
            menus: [] as MenuRouteItem[],
            // 扁平化权限集合 (用于快速权限检查)
            permissions: {
                menus: [],    // 原始菜单路径
                buttons: [],  // {menuName:buttonCode} menuName 菜单组件名 有唯一性
                columns: []   // {tableName: {columnName: permissionType}}
            } as PermissionsState,
            // 菜单/路由重建进行中的单飞锁（不持久化，persist pick 未包含）
            _webRouterLock: null as Promise<void> | null
        }
    },
	getters: {
        // 检查是否有菜单权限
        hasMenuPermission: (state) => (menuName: string | BackendMenuItem) => {
            if (typeof menuName === 'string') {
                return state.permissions.menus.some(m => m.component_name === menuName || m.name === menuName || m.web_path === menuName)
            }
            return state.permissions.menus.includes(menuName)
        },
        // 检查是否有按钮权限
        hasButtonPermission: (state) => (menuName: RouteRecordName | null | undefined, buttonCode: string) => {
            const pcode = `${String(menuName)}:${buttonCode}`
            return state.permissions.buttons.includes(pcode)
        },
    },
	actions: {
		/**
         * 获取用户信息
         */
        async getSystemUserInfo() {
            const res = await Api.systemUserUserInfo<UserInfo>()
            if (res.code === 2000) {
                this.userInfo = res.data
            }
        },
        /**
         * 获取菜单按钮权限
         */
        async getMenuButtonPermission() {
            Api.apiSystemMenuButtonPermission<string[]>().then((res) => {
                if (res.code === 2000) {
					this.permissions.buttons = res.data
                }
            })
        },
        getComponentPath(component: unknown): string | null {
            if (typeof component !== 'function') return null;

            // 匹配动态导入的路径
            const match = component.toString().match(/import\(["'](.*)["']\)/);
            return match ? match[1] : null;
        },
        /**
         * 转换后端菜单为路由配置
         * @param menus 后端菜单数据
         */
        transformMenuToRoutes(menus: BackendMenuItem[]): MenuRouteItem[] {
            const Component404 = () => import('@/views/system/error/404.vue')
            const localvuefiles = generateLocalRoutes()
            const KeepAliveStore = useKeepAliveStore()

            return menus.map(menu => {
                const route: MenuRouteItem = {
                    id: menu.id,
                    parent: menu.parent,
                    path: menu.web_path,
                    name: menu.component_name,
                    meta: {
                        type: menu.type,
                        link: menu.link_url,
                        title: menu.name,
                        icon: menu.icon,
                        hidden: !menu.visible,
                        requiresAuth: true,
                        isKeepAlive: menu.cache,
                        isDynamic: true,
                        affix: false, // 默认全部为非固定
                    }
                }
                KeepAliveStore.updateKeepAlive(route)
                // 动态加载组件(优先使用后台配置返回的菜单)
                if (menu.type === 1 && menu.component) {
                    try {
                        let componentPath = menu.component;
                        if (!componentPath.startsWith('/')) {
                            componentPath = `/${componentPath}`;
                        }
                        const fitem = localvuefiles.find(item => {
                            if (item.path === componentPath) {
                                return true
                            }
                            if (item.name === menu.component_name) return true;
                            return false
                        })
                        if (fitem) {
                            route.component = fitem.component
                        } else {
                            console.error("未找到本地vue文件，重启vite再试:", menu.component_name, fitem)
                            route.component = Component404
                        }
                    } catch (error) {
                        console.error('动态导入组件失败:', menu.component, error);
                        route.component = Component404
                    }
                    
                } else if (menu.type === 1 && menu.name && !menu.component) {
                    // 后台没配置组件的位置的话，利用route的name和文件名来匹配本地vue文件
                    const fitem = localvuefiles.find(item => item.name === menu.component_name)
                    if (fitem) {
                        route.component = fitem.component
                    } else {
                        console.error("未找到本地vue文件，重启vite再试:", menu.component_name, fitem)
                        route.component = Component404
                    }
                }

                if (menu.type === 2) {
                    route.component = () => import('@/layout/components/iframeView.vue')
                    route.name = menu.web_path
                }

                if (menu.type === 3) {
                    route.component = () => import('@/layout/components/linkView.vue')
                }

                if (menu.type === 0) {
                    route.name = route.name || `${route.id}-directory`; // 确保目录类型有 name,消除警告
                    route.path = route.path || `/${route.id}-directory`
                }

                // 处理子路由
                if (menu.children?.length) {
                    route.children = this.transformMenuToRoutes(menu.children)
                    // 自动重定向到第一个子路由
                    if (!menu.redirect && route.children.length > 0) {
                        route.redirect = `${route.path}/${route.children[0].path}`
                    }
                }
                route.meta.componentPath = this.getComponentPath(route.component)
                return route
            })
        },
        /**
         * 更新动态路由
         */
        async updateDynamicRoutes(router: Router): Promise<boolean> {
            try {
                // 清理旧路由
                await resetDynamicRoutes(router)
                dynamicRoutes[0].children = this.menus as unknown as RouteRecordRaw[]
                const newdynamicRoutes = dynamicRoutes
                await initRoutes(router, newdynamicRoutes)
                return true
            } catch (error) {
                console.error('路由更新失败:', error)
                return false
            }
        },

        /**
         * 获取菜单
         */
        async getSystemWebRouter(router: Router) {
            if (this._webRouterLock) return this._webRouterLock
            this._webRouterLock = (async () => {
                try {
                    const res = await Api.apiSystemWebRouter<BackendMenuItem[]>();
                    if (res.code === 2000) {
                        const tmpdata = this.transformMenuToRoutes(res.data)
                        this.permissions.menus = res.data
                        this.menus = XEUtils.toArrayTree(tmpdata, { parentKey: 'parent', strict: true })
                    } else {
                        this.permissions.menus = []
                        this.menus = []
                    }
                    await this.updateDynamicRoutes(router)
                } finally {
                    this._webRouterLock = null
                }
            })()
            return this._webRouterLock
        },
        /**
         * 取系统配置
         */
        async getSystemConfig() {
            Api.getSysConfig<UserSysConfig>().then((res) => {
                if (res.code === 2000) {
                    this.sysConfig = res.data
                    this.sysConfig.sysVersion = config.APP_VER
                    if (!this.sysConfig?.logo) {
                        this.sysConfig.logo = defaultLogo
                    }
                    if (!this.sysConfig?.systitle) {
                        this.sysConfig.systitle = config.APP_NAME
                    }
                }
            })
        }
	},
    persist: [
        {
            pick: ['userInfo', 'sysConfig', 'menus', 'permissions'],
            storage: localStorage,
        }
    ],
});
