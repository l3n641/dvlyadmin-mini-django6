import type { Component } from 'vue';
import type { Router, RouteRecordRaw } from 'vue-router';
import { useRoutesList } from '@/store/routesList';
import { CustomStaticRoutes, NotFound, RedirectRoute, dynamicRoutes } from '@/router/routes';
import { withAutoBreadcrumb } from '@/router/autoBreadcrumb';

export interface LocalRouteItem {
    path: string
    component: () => Promise<Component>
    name: string
}

export function generateLocalRoutes(): LocalRouteItem[] {
    // 定义需要排除的路径
    const excludes = [
        '/system/home',
        '/system/login',
        '/system/login/register',
        '/system/redirect',
        '/system/error/404'
    ];

    // 获取所有非components目录的vue文件
    const modules = import.meta.glob<Component>([
        '/src/views/**/*.vue',
        '!/src/views/**/components/**/*.vue'
    ]);

    return Object.entries(modules)
        .map(([path, component]) => {
            const filename = path
                .split('/').pop()!         // 获取最后一部分
                .replace(/\.vue$/, '');   // 移除.vue扩展名

            const routePath = path
                .replace(/^\/src\/views/, '')
                .replace(/\.vue$/, '')
                .replace(/\/index$/, '')
                || '/';

            return {
                path: routePath,
                component,
                name: filename
            };
        })
        // 过滤掉排除路径
        .filter(route => !excludes.includes(route.path));
}

export async function initRoutes(router: Router, dRoutes: RouteRecordRaw[] = dynamicRoutes): Promise<Router> {
    const newrouter = await setAddRoute(router, dRoutes);
    return newrouter;
}

async function setAddRoute(router: Router, dRoutes: RouteRecordRaw[] = dynamicRoutes): Promise<Router> {
	const routeChildren = await setFilterRoute(router, dRoutes);
    // 先移除旧 layout（递归删其 children）：addRoute 同名只替换父记录，
    // 旧 children 会变成孤儿路由残留在 matcher 中，造成重复匹配
    if (router.hasRoute('layout')) router.removeRoute('layout');
    routeChildren.forEach((route: RouteRecordRaw) => {
		router.addRoute(route);
	});
    router.addRoute(RedirectRoute);
    router.addRoute(NotFound[0]); // 外部404（非嵌套，未登录时有用）

    const storesRoutesList = useRoutesList();
	storesRoutesList.setRoutesList(routeChildren[0].children || []);
    return router;
}

// 保留嵌套路由层级
async function setFilterRoute(_router: Router, dRoutes: RouteRecordRaw[] = dynamicRoutes): Promise<RouteRecordRaw[]> {
    const filterRoute: RouteRecordRaw[] = dRoutes;
	filterRoute[0].children = [...(filterRoute[0].children || []), ...CustomStaticRoutes, ...NotFound];
    const res = withAutoBreadcrumb(filterRoute);
	return res;
}

// 重置动态路由
export async function resetDynamicRoutes(router: Router): Promise<void> {
    const routes = router.getRoutes();
    
    routes.forEach(route => {
        // 确保满足所有条件再删除
        if (route.name && route.meta?.isDynamic) {
            try {
                router.removeRoute(route.name);
            } catch (err) {
                console.warn(`删除路由失败: ${String(route.name)}`, err);
            }
        }
    });
}
