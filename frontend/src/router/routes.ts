import type { RouteRecordRaw } from 'vue-router';

// 动态路由
export const dynamicRoutes: RouteRecordRaw[] = [
	{
		path: '/',
		name: 'layout',
		component: () => import('@/layout/index.vue'),
        redirect: '/home',
        meta: {
			title: "",
			isKeepAlive: false,
            requireAuth: false,
		},
		children: [],
	},
]

// 自定义layout的children的静态路由，优先级高于后台api的动态路由
export const CustomStaticRoutes: RouteRecordRaw[] = [
	{
		path: "/404",
        name: '404',
		component: () => import('@/views/system/error/404.vue'),
		meta: {
			title: "404 notFound",
            requireAuth: false,
            hidden: true,
		},
	},
	{
		path: "/500",
        name: '500',
		component: () => import('@/views/system/error/500.vue'),
		meta: {
			title: "500 错误",
            requireAuth: false,
            hidden: true,
		}
	},
	{
		path: "/crawlProduct/add",
		name: "crawlProductAdd",
		component: () => import('@/views/productCrawl/crawlProduct/crawlProductEdit.vue'),
		meta: {
			title: "新增采集商品",
			requireAuth: true,
			hidden: false,
			isKeepAlive: false,
		},
	},
	{
		path: "/crawlProduct/edit/:id",
		name: "crawlProductEdit",
		component: () => import('@/views/productCrawl/crawlProduct/crawlProductEdit.vue'),
		meta: {
			title: "编辑采集商品",
			requireAuth: true,
			hidden: false,
			isKeepAlive: false,
		},
	},
	{
		path: "/pimWorkbench/:id",
		name: "pimListingWorkbenchEdit",
		component: () => import('@/views/pimListing/listingWorkbench.vue'),
		meta: {
			title: "编辑刊登草稿",
			requireAuth: true,
			hidden: true,
			isKeepAlive: false,
		},
	},
	{
		path: "/pimProfiles/add",
		name: "pimProfileAdd",
		component: () => import('@/views/pimListing/masterProfileEdit.vue'),
		meta: {
			title: "新增产品母档案",
			requireAuth: true,
			hidden: true,
			isKeepAlive: false,
		},
	},
	{
		path: "/pimProfiles/edit/:id",
		name: "pimProfileEdit",
		component: () => import('@/views/pimListing/masterProfileEdit.vue'),
		meta: {
			title: "编辑产品母档案",
			requireAuth: true,
			hidden: true,
			isKeepAlive: false,
		},
	},
]

// 404路由
export const NotFound: RouteRecordRaw[] = [
	{
		path: "/:pathMatch(.*)*",
        name: 'notFound',
		component: () => import('@/views/system/error/404.vue'),
		meta: {
			title: "404 notFound",
            requireAuth: false,
            hidden: true,
		},
	},
]

// 静态路由
export const staticRoutes: RouteRecordRaw[] = [
	{
		path: "/login",
        name: 'login',
		component: () => import('@/views/system/login/index.vue'),
		meta: {
			title: "登录",
            requireAuth: false,
            hidden: false,
		}
	},
	{
		path: "/register",
        name: 'register',
		component: () => import('@/views/system/login/register.vue'),
		meta: {
			title: "注册",
            requireAuth: false,
            hidden: false,
		}
	},
	{
		path: "/404",
        // 不能叫 'notFound'：与 NotFound catch-all 同名，initRoutes 注册 catch-all 时
        // 会同名顶掉这条精确记录，导致 /404 匹配行为不稳定
        name: '404static',
		component: () => import('@/views/system/error/404.vue'),
		meta: {
			title: "404 notFound",
            requireAuth: false,
            hidden: true,
		},
	},
	{
		path: "/500",
        name: '500',
		component: () => import('@/views/system/error/500.vue'),
		meta: {
			title: "500 错误",
            requireAuth: false,
            hidden: true,
		}
	},
]

// 重定向路由
export const RedirectRoute: RouteRecordRaw = {
	path: '/redirect',
	component: () => import('@/layout/index.vue'),
	name: 'RedirectTo',
	meta: {
		title: "Redirect",
		requireAuth: true,
		hidden: false,
	},
	children: [
		{
			path: '/redirect/:path(.*)',
			name: "Redirect",
			component: () => import('@/views/system/redirect/index.vue'),
			meta: {
				title: "Redirect",
				requireAuth: true,
				hidden: false,
			},
		},
	],
};
