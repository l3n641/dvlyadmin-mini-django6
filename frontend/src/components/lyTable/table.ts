// el-table数据表格配置
import { autoStorage } from '@/utils/util'
import type { CrudColumn } from '@/types/crud'

export interface TableColumnItem extends CrudColumn {
	sortable?: boolean | 'custom'
	filters?: { text: string; value: string }[]
	showOverflowTooltip?: boolean
}

export interface TableConfig {
	successCode: number
	pageSize: number
	pageSizes: number[]
	paginationLayout: string
	request: {
		page: string
		pageSize: string
		prop: string
		order: string
	}
	columnSettingSave(tableName: string, column: TableColumnItem[]): Promise<boolean>
	columnSettingGet(tableName: string, column: TableColumnItem[]): Promise<TableColumnItem[]>
	columnSettingReset(tableName: string, column: TableColumnItem[]): Promise<TableColumnItem[]>
}

const tableConfig: TableConfig = {
	successCode: 2000,												// 请求完成代码
	pageSize: 10,													// table表格每一页条数
	pageSizes: [10, 20, 30, 40, 100, 200],								// table表格可设置的一页条数
	paginationLayout: "total, sizes, prev, pager, next, jumper",	// el-table表格分页布局
	request: {							// 请求规定字段
		page: 'page',					// 规定当前分页字段
		pageSize: 'limit',			// 规定一页条数字段
		prop: 'prop',					// 规定排序字段名字段
		order: 'order'					// 规定排序规格字段
	},
	/**
	 * 自定义列保存处理
	 * @param tableName lyTable组件的props->tableName
	 * @param column 用户配置好的列
	 */
	columnSettingSave(tableName: string, column: TableColumnItem[]): Promise<boolean> {
		return new Promise((resolve) => {
			setTimeout(() => {
				autoStorage.set(tableName, JSON.stringify(column))
				resolve(true)
			}, 500)
		})
	},
	/**
	 * 获取自定义列
	 * @param tableName lyTable组件的props->tableName
	 * @param column 组件接受到的props->column
	 */
	columnSettingGet(tableName: string, column: TableColumnItem[]): Promise<TableColumnItem[]> {
		return new Promise((resolve) => {
			const saved = autoStorage.get<TableColumnItem[] | string>(tableName)
			const userColumn = saved ? (typeof saved === 'string' ? JSON.parse(saved) as TableColumnItem[] : saved) : null
			if (userColumn) {
				resolve(userColumn)
			} else {
				resolve(column)
			}
		})
	},
	/**
	 * 重置自定义列
	 * @param tableName lyTable组件的props->tableName
	 * @param column 组件接受到的props->column
	 */
	columnSettingReset(tableName: string, column: TableColumnItem[]): Promise<TableColumnItem[]> {
		return new Promise((resolve) => {
			setTimeout(() => {
				autoStorage.remove(tableName)
				resolve(column)
			}, 500)
		})
	}
}

export default tableConfig

