<template>
    <div :class="{'ly-is-full': isFull}" class="lycontainer">
        <el-card class="tableSelect" ref="tableSelect" shadow="hover" v-if="crudOptions.searchBar.showSearchBar">
            <lySearchBar :model="formInline" @search="search" @reset="handleEdit(null, 'reset')">
                <template #default>
                    <el-form-item label="商品编码">
                        <el-input v-model.trim="formInline.goods_code" maxlength="60" clearable style="width: 150px" placeholder="请输入商品编码" />
                    </el-form-item>
                    <el-form-item label="SPU">
                        <el-input v-model.trim="formInline.spu" maxlength="60" clearable style="width: 150px" placeholder="请输入SPU" />
                    </el-form-item>
                    <el-form-item label="条形码">
                        <el-input v-model.trim="formInline.goods_barcode" maxlength="60" clearable style="width: 150px" placeholder="请输入条形码" />
                    </el-form-item>
                    <el-form-item label="商品描述">
                        <el-input v-model.trim="formInline.goods_desc" maxlength="60" clearable style="width: 160px" placeholder="请输入商品描述" />
                    </el-form-item>
                    <el-form-item label="供应商">
                        <el-select v-model="formInline.goods_supplier" clearable filterable placeholder="全部供应商" style="width: 150px" @change="search">
                            <el-option
                                v-for="item in supplierList"
                                :key="item.id"
                                :label="item.supplier_name"
                                :value="item.supplier_name"
                            />
                        </el-select>
                    </el-form-item>
                    <el-form-item label="商品类别">
                        <el-tree-select
                            v-model="formInline.goods_class"
                            node-key="goods_class"
                            :data="goodsClassTree"
                            default-expand-all
                            check-strictly
                            filterable
                            clearable
                            :render-after-expand="false"
                            :props="{ label: 'goods_class', value: 'goods_class', children: 'children' }"
                            placeholder="全部类别"
                            style="width: 170px"
                            @change="search"
                        />
                    </el-form-item>
                    <el-form-item label="商品品牌">
                        <el-select v-model="formInline.goods_brand" clearable filterable placeholder="全部品牌" style="width: 140px" @change="search">
                            <el-option
                                v-for="item in goodsBrandList"
                                :key="item.id"
                                :label="item.goods_brand"
                                :value="item.goods_brand"
                            />
                        </el-select>
                    </el-form-item>
                </template>
            </lySearchBar>
        </el-card>
        <el-card class="lytable" shadow="hover">
            <ly-table v-bind="tableBindProps" ref="tableref" @selection-change="selectionChange">
                <template v-slot:topbar>
                    <el-button type="primary" icon="Plus" @click="handleAddClick" v-auth="'Create'">新增商品</el-button>
                    <el-button type="danger" plain icon="Delete" :disabled="selection.length === 0" title="批量删除" @click="batch_del" v-auth="'Delete'"></el-button>
                </template>
                <template #goods_image="scope">
                    <ly-image
                        v-if="scope.row.goods_image"
                        :src="scope.row.goods_image"
                        :preview-src-list="getPreviewList(scope.row)"
                        fit="cover"
                        preview-teleported
                        hide-on-click-modal
                        style="width: 46px; height: 46px; border-radius: 4px; display: block;"
                    />
                    <span v-else style="color: #909399; font-size: 12px;">暂无图片</span>
                </template>
                <el-table-column label="操作" :fixed="crudOptions.rowHandle.fixed" :width="crudOptions.rowHandle.width">
                    <template #header>
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div>操作</div>
                            <div @click="setFull">
                                <el-tooltip content="全屏" placement="bottom">
                                    <el-icon style="cursor: pointer;"><full-screen /></el-icon>
                                </el-tooltip>
                            </div>
                        </div>
                    </template>
                    <template #default="scope">
                        <span class="table-operate-btn" @click="handleEdit(scope.row, 'print')">打印标签</span>
                        <span class="table-operate-btn" @click="handleEdit(scope.row, 'edit')" v-auth="'Update'">编辑</span>
                        <span class="table-operate-btn delete" @click="handleEdit(scope.row, 'delete')" v-auth="'Delete'">删除</span>
                    </template>
                </el-table-column>
            </ly-table>
        </el-card>
        <saveDialog ref="saveDialogRef" @refreshData="handleRefresh" v-if="isDialogVisible" @closed="isDialogVisible = false" />
        <printLabelDialog ref="printDialogRef" v-if="isPrintVisible" @closed="isPrintVisible = false" />
    </div>
</template>

<script setup lang="ts" name="goodsList">
    import { ref, onMounted, nextTick, computed } from 'vue'
    import { ElMessage, ElMessageBox } from 'element-plus'
    import XEUtils from 'xe-utils'
    import saveDialog from "./components/moduleSave.vue"
    import printLabelDialog from "./components/printLabelDialog.vue"
    import lySearchBar from '@/components/lySearchBar.vue'
    import { createCrudConfig } from './crud'
    import type { Goods, GoodsClassOption } from './api'
    import type { Id } from '@/types/api'
    import type LyTable from '@/components/lyTable/index.vue'
    import { useUserState } from '@/store/userState'
    import { useRoute } from 'vue-router'

    const route = useRoute()
    const userState = useUserState()

    const crudOptions = ref(createCrudConfig().crudOptions)

    const hasBtnPermission = (btnCode: string) => {
        return userState.hasButtonPermission(route.name as string, btnCode)
    }

    const isFull = ref(false)
    const isDialogVisible = ref(false)
    const isPrintVisible = ref(false)
    const formInline = ref<{
        goods_code?: string
        spu?: string
        goods_barcode?: string
        goods_desc?: string
        goods_supplier?: string
        goods_class?: string
        goods_brand?: string
    }>({})
    const tableref = ref<InstanceType<typeof LyTable> | null>(null)
    const saveDialogRef = ref<InstanceType<typeof saveDialog> | null>(null)
    const printDialogRef = ref<InstanceType<typeof printLabelDialog> | null>(null)
    const selection = ref<Goods[]>([])

    const supplierList = ref<Array<{ id: Id; supplier_name: string }>>([])
    const goodsClassList = ref<GoodsClassOption[]>([])
    const goodsClassTree = computed(() =>
        XEUtils.toArrayTree(goodsClassList.value, { parentKey: 'parent', strict: false }) as GoodsClassOption[]
    )
    const goodsBrandList = ref<Array<{ id: Id; goods_brand: string }>>([])

    const loadOptions = async () => {
        const res = await crudOptions.value.request.options()
        if (res.code == 2000 && res.data) {
            supplierList.value = res.data.supplier_list || []
            goodsClassList.value = res.data.goods_class_list || []
            goodsBrandList.value = res.data.goods_brand_list || []
        }
    }

    function selectionChange(selections: Goods[]) {
        selection.value = selections
    }

    const getPreviewList = (row: Goods): string[] => {
        const list = Array.isArray(row.goods_images) ? row.goods_images.filter(Boolean) : []
        if (!row.goods_image) return list
        return [row.goods_image, ...list.filter(url => url !== row.goods_image)]
    }

    const tableBindProps = computed(() => ({
        ...crudOptions.value.table,
        ...crudOptions.value.pagination,
        apiObj: crudOptions.value.request.list,
        apiImportObj: crudOptions.value.request.import,
        apiExportObj: crudOptions.value.request.export,
        apiTemplateObj: crudOptions.value.request.dltemplate,
        params: formInline.value,
        column: crudOptions.value.columns,
        hideExport: !hasBtnPermission('Export'),
        hideImport: !hasBtnPermission('Import')
    }))

    const setFull = () => {
        isFull.value = !isFull.value
        window.dispatchEvent(new Event('resize'))
    }

    const handleAddClick = () => {
        isDialogVisible.value = true
        nextTick(() => {
            saveDialogRef.value?.handleOpen(null, "add")
        })
    }

    function batch_del() {
        ElMessageBox.confirm(`确定删除选中的 ${selection.value.length} 个商品吗？`, '提示', {
            confirmButtonText: "确定",
            cancelButtonText: "取消",
            type: 'warning'
        }).then(() => {
            const ids = selection.value.map(item => item.id)
            crudOptions.value.request.del({ id: ids }).then((res) => {
                if (res.code == 2000) {
                    search()
                    ElMessage.success("删除成功")
                } else {
                    ElMessage.warning(res.msg)
                }
            })
        }).catch(() => {})
    }

    const handleEdit = (row: Goods | null, flag: 'print' | 'edit' | 'delete' | 'reset') => {
        switch (flag) {
            case 'print':
                if (!row) break
                isPrintVisible.value = true
                nextTick(() => {
                    printDialogRef.value?.handleOpen(row)
                })
                break
            case 'edit':
                isDialogVisible.value = true
                nextTick(() => {
                    saveDialogRef.value?.handleOpen(row, "edit")
                })
                break
            case 'delete':
                if (!row) break
                ElMessageBox.confirm(`您确定要删除商品【${row.goods_code}】吗？`, "警告", {
                    closeOnClickModal: false,
                    type: "warning"
                }).then(() => {
                    crudOptions.value.request.del({ id: row.id }).then((res) => {
                        if (res.code == 2000) {
                            ElMessage.success(res.msg)
                            search()
                        } else {
                            ElMessage.warning(res.msg)
                        }
                    })
                }).catch(() => {})
                break
            case 'reset':
                formInline.value = {}
                search()
                break
        }
    }

    const search = () => {
        tableref.value?.reload(formInline.value)
    }

    const getData = () => {
        tableref.value?.getData()
    }

    const handleRefresh = () => {
        loadOptions()
        getData()
    }

    onMounted(() => {
        loadOptions()
    })
</script>
