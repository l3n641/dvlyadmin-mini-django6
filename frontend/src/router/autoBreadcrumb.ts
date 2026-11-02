import type { RouteRecordRaw } from 'vue-router'

export interface BreadcrumbItem {
    title: string
    path: string | null
}

/**
 * 自动生成面包屑配置
 */
function generateBreadcrumb<T extends RouteRecordRaw>(route: T, allRoutes: T[], _parentPath: string = ''): BreadcrumbItem[] {
    const pathSegments = route.path ? route.path.split('/').filter(Boolean) : []
    const breadcrumb: BreadcrumbItem[] = []

    // 查找父路由
    const parentRoute = allRoutes.find(r => {
        const parentSegments = r.path ? r.path.split('/').filter(Boolean) : []
        return parentSegments.length === pathSegments.length - 1 && route.path.startsWith(r.path + '/')
    })

    // 如果有父路由，继承父路由的面包屑
    if (parentRoute) {
        const parentBreadcrumb = generateBreadcrumb(parentRoute, allRoutes, _parentPath)
        breadcrumb.push(...parentBreadcrumb.slice(0, -1)) // 不包含父路由的最后一项
    } else if (pathSegments.length > 1) {
        // 添加首页
        breadcrumb.push({ title: '首页', path: '/' })
    }

    // 添加当前路由项
    const isDynamic = route.path?.includes(':')
    let title = "未命名"
    try {
        const metaTitle = route.meta?.title
        title = (typeof metaTitle === 'string' && metaTitle) || 
                (pathSegments[pathSegments.length - 1]
                ?.replace(/-/g, ' ')
                ?.replace(/\b\w/g, (l: string) => l.toUpperCase())
                ?.replace(/:/g, '')) || "未命名";
    } catch {
        title = "未命名"
    }

    breadcrumb.push({
        title,
        path: isDynamic ? null : route.path
    })

    return breadcrumb
}

/**
 * 包装路由配置，自动添加breadcrumb
 */
export function withAutoBreadcrumb<T extends RouteRecordRaw>(routes: T[]): T[] {
    return routes.map(route => {
        const processedRoute: T = { ...route }

        // 处理子路由
        if (Array.isArray(route.children)) {
            processedRoute.children = withAutoBreadcrumb(route.children)
        }

        // 自动生成breadcrumb
        if (!processedRoute.meta) {
            processedRoute.meta = {}
        }

        if (processedRoute.path && typeof processedRoute.path === 'string' && processedRoute.path !== '/') {
            processedRoute.meta.breadcrumb = generateBreadcrumb(processedRoute, routes)
        }

        return processedRoute
    })
}
