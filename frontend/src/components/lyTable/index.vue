<!--
 * @Descripttion: 封装数据表格组件table
 * @version: 1.2
 * @Author: lybbn
 * @Date: 2023-11-02
*  @Date: 2025-05-30
 * @program: dvlyadmin-mini
-->
<template>
	<div class="lyTable" :style="{ height: _height }" ref="lyTableMain" v-loading="loading">
		<div class="lytopaction" v-if="!hideTopBar">
			<div class="lyflexcenter">
				<slot name="topbar"></slot>
				<el-button icon="Download" type="primary" @click="handleExport" title="导出" v-if="!hideExport"></el-button>
				<lyImportFile ref="lyImportRef" :apiObj="apiImportObj" :apiTemplateObj="apiTemplateObj" @success="handleImportSuccess" style="margin-left: 12px;" v-auth="'Import'"></lyImportFile>
			</div>
			<TableActions
				style="float: right;"
				ref="lyTableActionRef"
				v-if="!hideDo && !doPositionBottom"
				:hide-refresh="hideRefresh"
				:hide-setting="hideSetting"
				:user-column="userColumn"
				:hideExport="hideExport"
				:hideImport="hideImport"
				:column="column"
				:config="config"
				@refresh="refreshData"
				@column-change="columnSettingChange"
				@column-save="columnSettingSave"
				@column-back="columnSettingBack"
				@size-change="configSizeChange"
				@sequence-change="val => config.sequence = val"
				@border-change="val => config.border = val"
				@stripe-change="val => config.stripe = val"
				@import="handleImport"
				@export="handleExport"
			/>
		</div>
		<div class="lyTable-table" :style="{ height: _table_height }">
			<el-table
				v-bind="$attrs"
				:data="tableData"
				:row-key="rowKey"
				:key="toggleIndex"
				ref="lyTable"
				:height="height === 'auto' ? undefined : '100%'"
				:size="config.size"
				:border="config.border"
				:stripe="config.stripe"
				:tree-props="treeProps"
				:default-expand-all="defaultExpandAll"
				:summary-method="remoteSummary ? remoteSummaryMethod : summaryMethod"
				@sort-change="sortChange"
				@filter-change="filterChange"
				@selection-change="handleSelectionChange"
			>
				<el-table-column
					type="selection"
					width="60"
					align="center"
					v-if="showSelectable"
					></el-table-column>
				<el-table-column
					type="index"
					width="60"
					align="center"
					label="序号"
					v-if="config.sequence"
				>
					<template #default="scope">
						<span v-text="getTableIndex(scope.$index)"></span>
					</template>
				</el-table-column>
				<slot></slot>
				<template v-for="(item, index) in userColumn" :key="index">
					<el-table-column
						v-if="!item.hide"
						:column-key="item.prop"
						:label="item.label"
						:prop="item.prop"
						:min-width="item.minWidth"
						:width="item.width"
						:sortable="item.sortable"
						:fixed="item.fixed"
						:filters="item.filters"
						:filter-method="remoteFilter || !item.filters ? undefined : filterHandler"
						:show-overflow-tooltip="getShowOverflowTooltip(item.showOverflowTooltip)"
					>
						<template #default="scope">
							<slot :name="item.prop" v-bind="scope">
								{{ getNestedValue(scope.row, item.prop) }}
							</slot>
						</template>
					</el-table-column>
				</template>
				<slot name="lytable-r"></slot>
				<template #empty>
					<el-empty :description="emptyText" :image="emptyImage" :image-size="emptyImageSize"></el-empty>
				</template>
			</el-table>
		</div>
		<div class="lyTable-page"
			:class="{
				'lyTable-page-bk': paginationColorBackground,
				'lyTable-page-border': config.border
			}"
			v-if="!hidePagination || (!hideDo && doPositionBottom)"
		>
			<div class="lyTable-pagination lyPagination-page">
				<el-pagination
					v-if="!hidePagination"
					:disabled="paginationDisabled"
					:background="paginationBackground"
					:size="paginationSmall ? 'small' : 'default'"
					:layout="paginationLayout"
					:total="total"
					:page-size="lyPageSize"
					:page-sizes="pageSizes"
					v-model:current-page="currentPage"
					@current-change="paginationChange"
					@update:page-size="pageSizeChange"
				></el-pagination>
			</div>
			<TableActions
				ref="lyTableActionRef"
				v-if="!hideDo && doPositionBottom"
				:hide-refresh="hideRefresh"
				:hide-setting="hideSetting"
				:user-column="userColumn"
				:hideExport="hideExport"
				:hideImport="hideImport"
				:column="column"
				:config="config"
				@refresh="refreshData"
				@column-change="columnSettingChange"
				@column-save="columnSettingSave"
				@column-back="columnSettingBack"
				@size-change="configSizeChange"
				@sequence-change="val => config.sequence = val"
				@border-change="val => config.border = val"
				@stripe-change="val => config.stripe = val"
				@import="handleImport"
				@export="handleExport"
			/>
		</div>
		<LyDialog v-model="dialogExportVisible" top="30vh" title="导出字段" width="560px" :before-close="handleExportDialogClose" :showFullScreen="false">
            <el-checkbox v-model="diaExportCheckAll" :indeterminate="isIndeterminate" @change="handleExportCheckAllChange">
                <span style="font-weight: bold;font-size: 15px;">全选</span>（勾选需要导出的字段）
            </el-checkbox>
            <div class="checkbox-container">
                <el-checkbox-group
                    :model-value="selectExportItems as unknown as (string | number)[]"
                    @update:model-value="(val) => { selectExportItems = val as unknown as TableColumnItem[] }"
                    @change="handleCheckedExportChange"
                >
                    <el-checkbox v-for="item in column" :key="item.prop" :label="item.label" :value="item as unknown as string" class="custom-checkbox">
                    	{{ item.label }}
                    </el-checkbox>
                </el-checkbox-group>
            </div>
            <template #footer>
                <el-button @click="handleExportDialogClose" :loading="loadingSubmitSave">取消</el-button>
                <el-button type="primary" @click="submitExport" :loading="loadingSubmitSave">导出</el-button>
            </template>
        </LyDialog>
	</div>
</template>

<script setup lang="ts">
	import { ref, watch, computed, onMounted, onActivated, onDeactivated,nextTick, onUnmounted, type PropType } from 'vue'
	import { ElMessage, type TableInstance, type TableColumnCtx, type CheckboxValueType, type SummaryMethod } from 'element-plus'
	import tableConfig, { type TableColumnItem } from "./table"
	// import ColumnSetting from './columnSetting.vue'
	import TableActions, { type TableStyleConfig } from './TableActions.vue'
	import { debounce } from 'lodash-es';
	import LyDialog from "@/components/dialog/dialog.vue"
	import lyImportFile from '@/components/lyImportFile.vue'
	import XEUtils from 'xe-utils'
	import type { ApiParams, ApiResponse, DownloadFn, ExportFn, Id, ImportFn } from '@/types/api'
	import type { CrudTreeProps } from '@/types/crud'

	type TableRow = Record<string, unknown>
	type TableListResponse = ApiResponse<{
		data?: TableRow[]
		total?: number
		summary?: Record<string, string | number>
		[key: string]: unknown
	}>
	type TableApiFn = {
		bivarianceHack(params?: object): Promise<ApiResponse<unknown>>
	}['bivarianceHack']

	const props = defineProps({
		tableName: { type: String, default: "lyTable" },
		successCode: { type: Number, default: 2000 },
		apiObj: { type: Function as PropType<TableApiFn | null>, default: null },//api列表接口
		apiImportObj: { type: Function as PropType<ImportFn | null>, default: null },//api导入接口
		apiExportObj: { type: Function as PropType<ExportFn | null>, default: null },//api导出接口
		apiTemplateObj: { type: Function as PropType<DownloadFn | null>, default: null },//api导入模板下载
		params: { type: Object as PropType<ApiParams>, default: () => ({}) },
		data: { type: Array as PropType<TableRow[] | object[]>, default: () => [] },
		height: { type: [String, Number], default: "100%" },
		size: { type: String as PropType<'' | 'default' | 'small' | 'large'>, default: "default" },
		border: { type: Boolean, default: false },
		stripe: { type: Boolean, default: false },
		showSelectable: { type: Boolean, default: false },//显示复选框
		showSequence: { type: Boolean, default: false },//显示索引
		pageSize: { type: Number, default: tableConfig.pageSize },//显示一页几行数据
		pageSizes: { type: Array as PropType<number[]>, default: tableConfig.pageSizes },
		rowKey: { type: String, default: "id" },
		treeProps: { type: Object as PropType<CrudTreeProps>, default: () => ({children: 'children', hasChildren: 'hasChildren'}) },
		isTree: { type: Boolean, default: false },//把扁平数据是否转换为树形结构数据。使用XEUtils
		defaultExpandAll:{ type: Boolean, default: false },
		summaryMethod: { type: Function as PropType<SummaryMethod<TableRow> | undefined>, default: undefined },
		column: { type: Array as PropType<TableColumnItem[]>, default: () => [] },
		remoteSort: { type: Boolean, default: false },
		remoteFilter: { type: Boolean, default: false },
		remoteSummary: { type: Boolean, default: false },
		hideTopBar:{ type: Boolean, default: false },//隐藏表格顶部操作栏
		doPositionBottom:{ type: Boolean, default: true },//操作栏是否在底部
		hidePagination: { type: Boolean, default: false },//隐藏分页
		hideDo: { type: Boolean, default: false },//隐藏底部操作栏
		hideRefresh: { type: Boolean, default: false },//隐藏刷新
		hideSetting: { type: Boolean, default: false },//隐藏设置
		hideExport:{ type: Boolean, default: false },//隐藏导出按钮
        hideImport:{ type: Boolean, default: true },//隐藏导入按钮
		paginationLayout: { type: String, default: tableConfig.paginationLayout },
		paginationSmall: { type: Boolean, default: true },
		paginationBackground: { type: Boolean, default: true },
		paginationDisabled: { type: Boolean, default: false },
		paginationColorBackground: { type: Boolean, default: true },
		emptyImage: { type: String, default: "" },
		emptyImageSize: { type: Number, default: 150 },
	})

	const emit = defineEmits(['dataChange', 'selectionChange'])
	
	const lyTableMain = ref<HTMLElement | null>(null)
	const lyTable = ref<TableInstance | null>(null)
	const lyColumnSetting = ref(null)
	let lyTableActionRef = ref<InstanceType<typeof TableActions> | null>(null)
	let lyImportRef = ref<InstanceType<typeof lyImportFile> | null>(null)

	// Computed properties
	const _height = computed(() => Number(props.height) ? `${Number(props.height)}px` : props.height)
	const _table_height = computed(() => props.hidePagination && (props.hideDo || !props.doPositionBottom) ? "100%" : "calc(100% - 50px)")

	// Reactive state
	const lyPageSize = ref(props.pageSize)
	const isActivat = ref(true)
	const emptyText = ref("暂无数据")
	const toggleIndex = ref(0)
	const tableData = ref<TableRow[]>([])
	const total = ref(0)
	const currentPage = ref(1)
	const prop = ref<string | null>(null)
	const order = ref<string | null>(null)
	const loading = ref(false)
	const tableHeight = ref('100%')
	const tableParams = ref<ApiParams>({ ...props.params })
	const userColumn = ref<TableColumnItem[]>([])
	const customColumnShow = ref(false)
	const summary = ref<Record<string, string | number>>({})

	const config = ref<TableStyleConfig>({
		size: props.size,
		border: props.border,
		stripe: props.stripe,
		sequence:props.showSequence
	})

	// Watchers
	watch(() => props.data, (newVal) => {
		tableData.value = newVal as TableRow[]
		total.value = newVal.length
	})

	watch(() => props.apiObj, () => {
		tableParams.value = { ...props.params }
		refreshData()
	})

	watch(() => props.column, (newVal) => {
		userColumn.value = newVal
	})

	watch(() => props.params, (newVal) => {
		tableParams.value = { ...newVal }
	}, { immediate: true, deep: true })

	// Methods
	const getNestedValue = (obj: TableRow, propPath: string): unknown => {
		const propsArr = propPath.split('.')
		if (propsArr.length === 1) return obj[propPath]
		
		let value: unknown = obj
		for (const p of propsArr) {
			if (value && typeof value === 'object') {
				value = (value as Record<string, unknown>)[p]
			} else {
				value = undefined
			}
			if (!value) break
		}
		return value
	}

	const loadingPage = (bools: boolean) => {
		loading.value = bools
	}

	const getTableIndex = ($index: number) => {
		return (currentPage.value - 1) * lyPageSize.value + $index + 1
	}

	const getShowOverflowTooltip = (flag?: boolean) => {
		if (flag === false) return false
		if (flag === true) return true
		return true
	}

	const getCustomColumn = async () => {
		if (props.tableName) {
			const userCol = await tableConfig.columnSettingGet(props.tableName, props.column)
			userColumn.value = userCol.length < 1 ? props.column : userCol
		} else {
			userColumn.value = props.column
		}
	}

	const getData = async () => {
		if (!props.apiObj) return
		loading.value = true
		const reqData: ApiParams = {
			[tableConfig.request.page]: currentPage.value,
			[tableConfig.request.pageSize]: lyPageSize.value,
			[tableConfig.request.prop]: prop.value,
			[tableConfig.request.order]: order.value
		}

		if (props.hidePagination) {
			delete reqData[tableConfig.request.page]
			delete reqData[tableConfig.request.pageSize]
		}

		Object.assign(reqData, tableParams.value)

		try {
			const res = await props.apiObj(reqData) as TableListResponse
			if (res.code !== props.successCode) {
				emptyText.value = res.msg
			} else {
				emptyText.value = "暂无数据"
				let tdata = res.data.data || []
				if (props.isTree) {
					tdata = XEUtils.toArrayTree(tdata, { parentKey: 'parent', strict: false })
				}
				tableData.value = tdata || []
				total.value = res.data.total || 0
				summary.value = res.data.summary || {}
				emit('dataChange', res, tableData.value)
				// 数据更新后，根据配置手动展开所有行(修复异步加载数据导致el-table自动展开树形数据失效问题)
				nextTick(() => {
					if (lyTable.value && props.defaultExpandAll) {
						tableData.value.forEach(row => {
							lyTable.value?.toggleRowExpansion(row, true); // 强制展开
						});
					}
				});
			}
		} catch (error: unknown) {
			const err = error as { statusText?: string }
			emptyText.value = err?.statusText || "请求失败"
		} finally {
			loading.value = false
			lyTable.value?.setScrollTop(0)
		}
	}

	const paginationChange = () => {
		getData()
	}

	const pageSizeChange = (size: number) => {
		lyPageSize.value = size
		getData()
	}

	const refreshData = () => {
		lyTable.value?.clearSelection()
		getData()
	}

	const updateData = (params?: ApiParams | object, page = 1) => {
		currentPage.value = page
		lyTable.value?.clearSelection()
		Object.assign(tableParams.value, params || {})
		getData()
	}

	const search = (page = 1) => {
		currentPage.value = page
		lyTable.value?.clearSelection()
		lyTable.value?.clearSort()
		lyTable.value?.clearFilter()
		getData()
	}

	const reload = (params?: ApiParams | object, page = 1) => {
		currentPage.value = page
		tableParams.value = { ...(params || {}) } as ApiParams
		lyTable.value?.clearSelection()
		lyTable.value?.clearSort()
		lyTable.value?.clearFilter()
		getData()
	}

	const columnSettingChange = (userCol: TableColumnItem[]) => {
		userColumn.value = userCol
		toggleIndex.value += 1
	}

	const columnSettingSave = async (userCol: TableColumnItem[]) => {
		let settingref = lyTableActionRef.value?.lyColumnSetting
		if (!settingref) return
		
		settingref.isSave = true
		try {
			await tableConfig.columnSettingSave(props.tableName, userCol)
			ElMessage.success('保存成功')
		} catch (error) {
			ElMessage.error('保存失败')
		} finally {
			settingref.isSave = false
		}
	}

	const columnSettingBack = async () => {
		let settingref = lyTableActionRef.value?.lyColumnSetting
		if (!settingref) return
		
		settingref.isSave = true
		try {
			const column = await tableConfig.columnSettingReset(props.tableName, props.column)
			userColumn.value = column
			settingref.usercolumn = JSON.parse(JSON.stringify(userColumn.value))
		} catch (error) {
			ElMessage.error('重置失败')
		} finally {
			settingref.isSave = false
		}
	}

	const sortChange = (obj: { column: unknown; prop: string; order: string | null }) => {
		if (!props.remoteSort) return
		
		if (obj.column && obj.prop) {
			prop.value = obj.prop
			order.value = obj.order
		} else {
			prop.value = null
			order.value = null
		}
		getData()
	}

	const filterHandler = (value: string, row: TableRow, column: TableColumnCtx<TableRow>) => {
		const property = column.property
		return row[property] === value
	}

	const filterChange = (filters: Record<string, string[]>) => {
		if (!props.remoteFilter) return
		
		const newFilters: Record<string, string> = {}
		Object.keys(filters).forEach(key => {
			newFilters[key] = filters[key].join(',')
		})
		updateData(newFilters)
	}
    
	let selected_ids = ref<Id[]>([])
	const handleSelectionChange = (selection: TableRow[]) => {
		selected_ids.value = []
		if(selection && selection.length>0){
			selected_ids.value = selection.map(item => item.id as Id)
		}
		emit('selectionChange', selection)
	}

	const remoteSummaryMethod = (param: { columns: TableColumnCtx<TableRow>[]; data: TableRow[] }) => {
		const { columns } = param
		const sums: string[] = []
		columns.forEach((column, index) => {
			if (index === 0) {
				sums[index] = '合计'
				return
			}
			const values = summary.value[column.property]
			sums[index] = values !== undefined && values !== null ? String(values) : ''
		})
		return sums
	}

	const configSizeChange = () => {
		lyTable.value?.doLayout()
	}

	const unshiftRow = (row: TableRow) => {
		tableData.value.unshift(row)
	}

	const pushRow = (row: TableRow) => {
		tableData.value.push(row)
	}

	const updateKey = (row: TableRow, rowKey = props.rowKey) => {
		tableData.value
			.filter(item => item[rowKey] === row[rowKey])
			.forEach(item => {
			Object.assign(item, row)
			})
	}

	const updateIndex = (row: TableRow, index: number) => {
		if (index >= 0 && index < tableData.value.length) {
			Object.assign(tableData.value[index], row)
		}
	}

	const removeIndex = (index: number) => {
		if (index >= 0 && index < tableData.value.length) {
			tableData.value.splice(index, 1)
		}
	}

	const removeIndexes = (indexes: number[] = []) => {
		indexes
			.filter(index => index >= 0 && index < tableData.value.length)
			.sort((a, b) => b - a) // Remove from end to beginning to avoid index issues
			.forEach(index => {
			tableData.value.splice(index, 1)
			})
	}

	const removeKey = (key: Id, rowKey = props.rowKey) => {
		const index = tableData.value.findIndex(item => item[rowKey] === key)
		if (index !== -1) {
			tableData.value.splice(index, 1)
		}
	}

	const removeKeys = (keys: Id[] = [], rowKey = props.rowKey) => {
		const indexes = keys
			.map(key => tableData.value.findIndex(item => item[rowKey] === key))
			.filter(index => index !== -1)
			.sort((a, b) => b - a) // Remove from end to beginning to avoid index issues
		
		indexes.forEach(index => {
			tableData.value.splice(index, 1)
		})
	}

	const handleResize = debounce(() => {
		lyTable.value?.doLayout(); // 调用表格的布局方法
	}, 200);

	const cleanup = () => {
		handleResize.cancel(); // 必须取消防抖函数
		window.removeEventListener('resize', handleResize);
	};

	// Native table methods
	const clearSelection = () => lyTable.value?.clearSelection()
	const toggleRowSelection = (row: TableRow, selected?: boolean) => lyTable.value?.toggleRowSelection(row, selected)
	const toggleAllSelection = () => lyTable.value?.toggleAllSelection()
	const toggleRowExpansion = (row: TableRow, expanded?: boolean) => lyTable.value?.toggleRowExpansion(row, expanded)
	const setCurrentRow = (row: TableRow) => lyTable.value?.setCurrentRow(row)
	const clearSort = () => lyTable.value?.clearSort()
	const clearFilter = (columnKey?: string[]) => lyTable.value?.clearFilter(columnKey)
	const doLayout = () => lyTable.value?.doLayout()
	const sort = (propName: string, orderVal: string) => lyTable.value?.sort(propName, orderVal)

	let dialogExportVisible = ref(false)
	let diaExportCheckAll = ref(true)
	let isIndeterminate = ref(true)
	let selectExportItems = ref<TableColumnItem[]>([])
	let loadingSubmitSave = ref(false)
	function handleExportDialogClose(){
		dialogExportVisible.value = false
		selectExportItems.value = []
        isIndeterminate.value = true
		loadingSubmitSave.value = false
	}

	function handleCheckedExportChange(val: CheckboxValueType[]){
		const checkedCount = val.length
        diaExportCheckAll.value = checkedCount === props.column.length
        isIndeterminate.value = checkedCount > 0 && checkedCount < props.column.length
	}

	function handleExportCheckAllChange(val: CheckboxValueType){
		if(val){
            selectExportItems.value = []
            selectExportItems.value = props.column
        }else{
            selectExportItems.value = []
        }
        isIndeterminate.value = false
	}

	function handleExport(){
        dialogExportVisible.value = true
        selectExportItems.value = []
		nextTick(()=>{
			handleExportCheckAllChange(diaExportCheckAll.value)
		})
    }

	async function submitExport(){
		if(selectExportItems.value.length<1){
			ElMessage.warning("请选择需要导出的字段")
			return
		}
		if(!props.apiExportObj){
			ElMessage.warning("请配置导出接口")
			return
		}
		try {
			// 构建导出字段映射
			let export_fields: Record<string, string> = {}
			selectExportItems.value.forEach(item => {
				let fieldname = item.prop
				if(item?.exportField){
					fieldname = item.exportField
				}
				export_fields[fieldname] =  item.label
			})
			//数据过滤
			let reqData: ApiParams = {}

			Object.assign(reqData, tableParams.value)
			//勾选的数据id数组
			const res = await props.apiExportObj(reqData,{export_fields:export_fields,selected_ids:selected_ids.value})
			const resWithCode = res as unknown as { code?: number; msg?: string }
			if (resWithCode?.code && resWithCode.code !== props.successCode) {
				ElMessage.warning(resWithCode.msg)
				return
			}

			let fileName = new Date().getTime() +".xlsx"
			let dispositionStr = res.headers["content-disposition"] as string | undefined;
			if (dispositionStr == null || dispositionStr === "") {

			}else{
				// 获取文件名
				let dispositionArr = dispositionStr.split(";");
				fileName = decodeURIComponent(dispositionArr[1]);
				fileName = fileName.split("=")[1];
			}
			const blob = new Blob([res.data], {
				type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
			});
			// 创建下载链接
			const url = window.URL.createObjectURL(blob)
			const link = document.createElement('a')
			link.href = url
            link.download = fileName //下载后文件名
			document.body.appendChild(link)
			link.click()
			document.body.removeChild(link); //下载完成移除元素
            window.URL.revokeObjectURL(url);  //释放blob对象
			ElMessage.success('导出成功')
			handleExportDialogClose()
		} catch (error: unknown) {
			const err = error as { response?: { data?: { error?: string } }; message?: string }
			ElMessage.error('导出失败: ' + (err.response?.data?.error || err.message))
		}

	}

	function handleImport(){
		nextTick(()=>{
			lyImportRef.value?.open()
		})
	}

    function handleImportSuccess(_res: ApiResponse, close: () => void){
		ElMessage.success("导入成功")
		refreshData()
        close()
    }

	// Lifecycle hooks
	onMounted(() => {
		if (props.column) getCustomColumn()
		if (props.apiObj) {
			getData()
		} else if (props.data && props.data.length) {
			tableData.value = props.data as TableRow[]
			total.value = props.data.length
		}
		window.addEventListener('resize', handleResize);
	})

	onUnmounted(()=>{
		cleanup()
	})

	onActivated(() => {
		if (!isActivat.value) {
			lyTable.value?.doLayout()
		}
	})

	onDeactivated(() => {
		isActivat.value = false
	})

	// Expose methods
	defineExpose({
		loadingPage,
		refreshData,
		updateData,
		search,
		reload,
		unshiftRow,
		pushRow,
		updateKey,
		updateIndex,
		removeIndex,
		removeIndexes,
		removeKey,
		removeKeys,
		clearSelection,
		toggleRowSelection,
		toggleAllSelection,
		toggleRowExpansion,
		setCurrentRow,
		clearSort,
		clearFilter,
		doLayout,
		sort,
		getData,
		tableData,
		tableParams
	})
</script>

<style scoped>
	.lyTable {
		display: flex;
		flex-direction: column;
		height: 100%;
		width: 100%;
		min-height: 0;
		overflow: hidden;
	}

	.lyTable-table {
		flex: 1;
		min-height: 0;
		overflow: hidden;
	}

	.lytopaction{
		display: flex;
		align-items: center;
		justify-content: space-between;
	}

	.lyTable-page {
		height: 50px;
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 0 15px;
		flex-shrink: 0; /* 禁止收缩 */
	}

	.lyTable-page-bk {
		background: var(--el-fill-color-blank);
	}

	.lyTable-page-border {
		border-bottom: 1px solid var(--el-border-color-lighter);
		border-left: 1px solid var(--el-border-color-lighter);
		border-right: 1px solid var(--el-border-color-lighter);
	}

	.lyTable-do {
		white-space: nowrap;
	}

	:deep(.lyTable .el-table__footer .cell) {
		font-weight: bold;
	}

	:deep(.lyTable .el-table__body-wrapper .el-scrollbar__bar.is-horizontal) {
		height: 8px;
		border-radius: 8px;
	}

	:deep(.lyTable .el-table__body-wrapper .el-scrollbar__bar.is-vertical) {
		width: 8px;
		border-radius: 8px;
	}

	.checkbox-container {
		display: flex;
		flex-wrap: wrap;
		gap: 15px;
	}

	.custom-checkbox {
		width: 120px;
		margin-right: 0 !important;
	}

</style>