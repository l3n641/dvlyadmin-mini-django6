import { nextTick } from "vue"
import { createRouter, createWebHashHistory, type Router, type RouteLocationNormalized, type RouteRecordRaw } from 'vue-router';
import NProgress from 'nprogress';
import 'nprogress/nprogress.css';
import { staticRoutes, dynamicRoutes, CustomStaticRoutes, NotFound, RedirectRoute } from './routes';
import config from "@/config/index";
import { getToken, autoStorage } from '@/utils/util'
import { storeToRefs } from 'pinia';
import { useRoutesList } from '@/store/routesList';
import { ElNotification } from "element-plus"
import { cancelRequestState } from "@/store/cancelRequest";
import { useUserState, type MenuRouteItem } from "@/store/userState";
import { useTabsStore } from '@/store/tabs'
import { withAutoBreadcrumb } from '@/router/autoBreadcrumb'

const router: Router = createRouter({
    history: createWebHashHistory(),
    routes: [...staticRoutes, ...dynamicRoutes],
});

// 设置标题
document.title = config.APP_TITLE

// 加载注册缓存后台路由
await updateDynamicRoutes()

router.beforeEach(async (to, from, next) => {
    // 处理根路径重定向
    if (to.path === '/') {
        // 检查是否是从/home来的重定向
        if (from.path === '/home') {
            return next(false) // 取消导航，避免循环
        }
        return next('/home') // 正常重定向
    }
    NProgress.configure({ showSpinner: false });
    if (to.meta.title) NProgress.start();
    
    // 清除所有 pending 的请求
    cancelRequestState().clearAllCancelToken();
    const token = getToken();

    // 1. 处理登录页面的特殊情况
    if (to.path === '/login') {
        NProgress.done();
        return token ? next('/home') : next();
    }

    if (["/500", "/404"].includes(to.path)) {
        NProgress.done();
        return next()
    }
    
    // 2. 处理未认证情况
    if (!token) {
        autoStorage.clear();
        NProgress.done();
        // 如果需要认证且没有token，重定向到登录页
        const mustAuth = (to.meta?.requireAuth || to.name === "notFound" || to.name === undefined) ? true : false
        return mustAuth ? next('/login') : next();
    }

    const storesRoutesList = useRoutesList();
    const { routesList } = storeToRefs(storesRoutesList);
    const userState = useUserState();

    let isGetBackendRoute = false;
    // 3. 已认证用户处理动态路由
    try {
        // 加载动态路由（如果尚未加载）
        if (routesList.value.length === 0 && !isGetBackendRoute) {
            await nextTick();
            await userState.getSystemWebRouter(router);
            isGetBackendRoute = true
            // 等待路由完全注册后再重定向
            await nextTick()
            // 重新触发导航以确保新路由生效
            return next(to.fullPath); 
        }
        // 检查目标路由是否存在
        const hasRoute = checkRouteExists(router, to);
        // 检查首页特殊情况（与 checkRouteExists 同口径：resolve 真实匹配，
        // 避免 getRoutes().path 字符串比较对嵌套/重定向场景误判）
        if (to.path === '/home') {
            const homeResolved = router.resolve('/home');
            const hasHome = homeResolved.matched.length > 0
                && !homeResolved.matched.some(r => r.path.includes(':pathMatch'))
                && to.name !== "notFound";
            if (!hasHome) {
                const firstRoute = getFirstMenuRoutePath(routesList.value);
                NProgress.done();
                // 确保不会重定向回/home
                const target = firstRoute && firstRoute !== '/home' ? firstRoute : '/404';
                return next(target)
            }
        }
        // 如果路由不存在
        if (!hasRoute) {
            NProgress.done();
            // 检查是否是动态路由加载后导致的404
            if (isGetBackendRoute) {
                return next('/404')
            } else {
                await userState.getSystemWebRouter(router)
                isGetBackendRoute = true
            }
            const retryHasRoute = checkRouteExists(router, to);
            // 重试必须带 fullPath 重新导航：路由表刚重建，裸 next() 会沿用进入守卫时
            // 的旧匹配记录（catch-all 404），导致"路由注册成功却仍渲染404"
            return retryHasRoute ? next(to.fullPath) : next('/404');
        }
        
        next();
    } catch {
        NProgress.done();
        next('/500');
    }
});

async function updateDynamicRoutes() {
    const userState = localStorage.getItem('userState') || null
    const jsonUserState = userState ? JSON.parse(userState) as { menus?: MenuRouteItem[] } : null
    const menus = jsonUserState ? jsonUserState?.menus : null
    if (menus) {
        dynamicRoutes[0].children = transformMenuComponents(menus)
        const newdynamicRoutes = dynamicRoutes
        await initRoutes(newdynamicRoutes)
    }
}

/**
 * 将菜单数据中的 componentPath 转换为动态导入的 component
 */
function transformMenuComponents(menus: MenuRouteItem[]): RouteRecordRaw[] {
    return menus.map((menu) => {
        const transformedMenu: RouteRecordRaw = {
            ...menu,
            children: menu.children ? transformMenuComponents(menu.children) : undefined,
        } as RouteRecordRaw;

        if (menu.meta?.componentPath) {
            transformedMenu.component = () => import(/* @vite-ignore */ `${menu.meta.componentPath}`);
        }

        return transformedMenu;
    });
}

export async function initRoutes(dRoutes: RouteRecordRaw[] = dynamicRoutes): Promise<Router> {
    const newrouter = await setAddRoute(dRoutes);
    return newrouter
}

async function setAddRoute(dRoutes: RouteRecordRaw[] = dynamicRoutes): Promise<Router> {
	const routeChildren = await setFilterRoute(dRoutes);
    // 先移除所有动态路由（避免重复添加）
    routeChildren.forEach((route: RouteRecordRaw) => {
        if (route.name) router.removeRoute(route.name); 
    });
    // 添加新路由
    routeChildren.forEach((route: RouteRecordRaw) => {
		router.addRoute(route);
	});
    router.addRoute(RedirectRoute);
    router.addRoute(NotFound[0]); // 外部404（非嵌套，未登录时有用）
    
    // 返回一个 Promise 确保路由更新完成
    return new Promise(resolve => {
        nextTick(() => resolve(router));
    });
}

// 保留嵌套路由层级
async function setFilterRoute(dRoutes: RouteRecordRaw[] = dynamicRoutes): Promise<RouteRecordRaw[]> {
    const filterRoute: RouteRecordRaw[] = dRoutes
	filterRoute[0].children = [...(filterRoute[0].children || []), ...CustomStaticRoutes, ...NotFound];
    const res = withAutoBreadcrumb(filterRoute)
	return res;
}

// 检查路由是否存在
function checkRouteExists(router: Router, to: RouteLocationNormalized): boolean {
  if (to.name && to.name !== "notFound" && to.name !== "404" && router.hasRoute(to.name)) return true;
  const resolved = router.resolve(to.fullPath);
  if (resolved.matched.length === 0) return false;
  return !resolved.matched.some(r => r.path.includes(':pathMatch'));
}

function getCacheActiveTab(): string {
    const tabsStore = useTabsStore()
    return tabsStore.activeTab
}

function getFirstMenuRoutePath(menuList: RouteRecordRaw[]): string {
    const c_tab_path = getCacheActiveTab()
    if (c_tab_path && c_tab_path !== "/404" && c_tab_path !== "/500") {
        return c_tab_path
    }
    const firstMenu = findFirstAvailableMenu(menuList)
    if (firstMenu) {
        return firstMenu.path
    }
    return ''
}

// 递归查找第一个可用菜单
function findFirstAvailableMenu(menus: RouteRecordRaw[]): RouteRecordRaw | null {
    for (const menu of menus) {
        if (menu.name === '404') {
            return menu
        }
        if (menu.meta?.hidden || menu.meta?.type === 3 || menu.name === 'notFound' || menu.name === 'RedirectTo') {
            continue
        }

        if (menu.meta?.type === 1 || menu.meta?.type === 2) {
            return menu
        }

        if ((menu.meta?.type === 0 || menu.meta?.type === 2) && menu.children?.length) {
            const childMenu = findFirstAvailableMenu(menu.children)
            if (childMenu) {
                return childMenu
            }
        }
    }
    return null
}

router.afterEach(() => {
    NProgress.done();
});

router.onError((error: Error) => {
	NProgress.done();
	ElNotification.error({
		title: '路由错误',
		message: error.message
	});
});

export default router;
