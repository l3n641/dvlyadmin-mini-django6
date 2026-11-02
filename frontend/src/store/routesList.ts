import { defineStore } from 'pinia';
import type { RouteRecordRaw } from 'vue-router';

export const useRoutesList = defineStore('routesList', {
	state: () => {
        return {
			// 不存储到浏览器是刷新浏览器后可触发再次从后台加载路由
            routesList: [] as RouteRecordRaw[]
        }
    },
	getters: {},
	actions: {
		setRoutesList(data: RouteRecordRaw[]) {
			this.routesList = data;
		},
	}
});
