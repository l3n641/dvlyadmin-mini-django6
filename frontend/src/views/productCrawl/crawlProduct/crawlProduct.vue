<template>
    <div :class="{ 'ly-is-full': isFull }" class="lycontainer">
        <el-card class="tableSelect" ref="tableSelect" shadow="hover" v-if="crudOptions.searchBar.showSearchBar">
            <lySearchBar :model="formInline" @search="search" @reset="handleAction(null, 'reset')">
                <template #default>
                    <el-form-item label="采集状态">
                        <el-select
                            v-model="formInline.crawl_status"
                            clearable
                            placeholder="全部状态"
                            style="width: 135px"
                            @change="search"
                        >
                            <el-option label="待编辑草稿" :value="0" />
                            <el-option label="已完善待认领" :value="1" />
                            <el-option label="已认领入库" :value="2" />
                        </el-select>
                    </el-form-item>
                    <el-form-item label="产品标题">
                        <el-input
                            v-model.trim="formInline.title"
                            maxlength="60"
                            clearable
                            style="width: 170px"
                            placeholder="请输入产品标题"
                        />
                    </el-form-item>
                    <el-form-item label="SPU编码">
                        <el-input
                            v-model.trim="formInline.spu"
                            maxlength="60"
                            clearable
                            style="width: 150px"
                            placeholder="请输入SPU编码"
                        />
                    </el-form-item>
                    <el-form-item label="采集平台">
                        <el-select
                            v-model="formInline.spider_name"
                            clearable
                            placeholder="全部平台"
                            style="width: 145px"
                            @change="search"
                        >
                            <el-option label="义乌购(中文站)" value="yiwugo_cn" />
                            <el-option label="义乌购(英文站)" value="yiwugo_en" />
                            <el-option label="1688(阿里巴巴)" value="1688" />
                            <el-option label="搜款网(VVIC)" value="vvic" />
                            <el-option label="拼多多批发" value="pingduoduo" />
                            <el-option label="速卖通" value="aliexpress" />
                        </el-select>
                    </el-form-item>
                    <el-form-item label="供应商/档口">
                        <el-input
                            v-model.trim="formInline.supplier_name"
                            maxlength="60"
                            clearable
                            style="width: 155px"
                            placeholder="输入档口名称"
                        />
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
                            style="width: 165px"
                            @change="search"
                        />
                    </el-form-item>
                </template>
            </lySearchBar>
        </el-card>

        <el-card class="lytable" shadow="hover">
            <ly-table v-bind="tableBindProps" ref="tableref" @selection-change="selectionChange">
                <template v-slot:topbar>
                    <el-button type="primary" icon="Plus" @click="handleAddClick" v-auth="'Create'">
                        新增采集商品
                    </el-button>
                    <el-button
                        type="success"
                        icon="Check"
                        :disabled="selection.length === 0"
                        :loading="claimingBatch"
                        @click="handleBatchClaim"
                        v-auth="'Claim'"
                    >
                        批量认领到商品库
                    </el-button>
                    <el-button
                        type="danger"
                        plain
                        icon="Delete"
                        :disabled="selection.length === 0"
                        title="批量删除"
                        @click="batch_del"
                        v-auth="'Delete'"
                    />
                    <el-button type="info" plain icon="Connection" @click="openPluginGuide">
                        浏览器采集插件指南
                    </el-button>
                </template>

                <!-- 产品主图列 -->
                <template #main_image="scope">
                    <ly-image
                        v-if="scope.row.main_image"
                        :src="scope.row.main_image"
                        :preview-src-list="getPreviewList(scope.row)"
                        fit="cover"
                        preview-teleported
                        hide-on-click-modal
                        style="width: 50px; height: 50px; border-radius: 5px; display: block;"
                    />
                    <span v-else style="color: #909399; font-size: 12px;">暂无图片</span>
                </template>

                <!-- 产品标题与源链接列 -->
                <template #title="scope">
                    <div class="crawl-title-cell">
                        <div class="crawl-title-text" :title="scope.row.title">
                            {{ scope.row.title }}
                        </div>
                        <div class="crawl-meta-line">
                            <el-tag size="small" type="info" effect="plain">
                                {{ scope.row.platform_label || '义乌购' }}
                            </el-tag>
                            <a
                                v-if="scope.row.spider_url"
                                :href="scope.row.spider_url"
                                target="_blank"
                                rel="noopener noreferrer"
                                class="crawl-source-link"
                            >
                                查看采集源网页 ↗
                            </a>
                        </div>
                    </div>
                </template>

                <!-- 采集状态列 -->
                <template #crawl_status="scope">
                    <el-tag v-if="scope.row.crawl_status === 2" type="success">
                        已认领入库
                    </el-tag>
                    <el-tag v-else-if="scope.row.crawl_status === 1" type="primary">
                        已完善待认领
                    </el-tag>
                    <el-tag v-else type="warning">
                        待编辑草稿
                    </el-tag>
                </template>

                <!-- 变体 SKU 数量列 -->
                <template #sku_count="scope">
                    <div class="sku-count-badge" @click="handleAction(scope.row, 'edit')">
                        <span>{{ scope.row.sku_count || 0 }} 个变体</span>
                        <span v-if="scope.row.claimed_count" class="claimed-sub">
                            (已入库 {{ scope.row.claimed_count }})
                        </span>
                    </div>
                </template>

                <!-- 操作列 -->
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
                        <span
                            class="table-operate-btn"
                            @click="handleAction(scope.row, 'edit')"
                            v-auth="'Update'"
                        >
                            编辑
                        </span>
                        <span
                            class="table-operate-btn"
                            style="color: var(--el-color-success);"
                            @click="handleAction(scope.row, 'claim')"
                            v-auth="'Claim'"
                        >
                            认领入库
                        </span>
                        <span
                            class="table-operate-btn delete"
                            @click="handleAction(scope.row, 'delete')"
                            v-auth="'Delete'"
                        >
                            删除
                        </span>
                    </template>
                </el-table-column>
            </ly-table>
        </el-card>

        <pluginGuideDialog
            ref="guideDialogRef"
            v-if="isGuideVisible"
            @closed="isGuideVisible = false"
        />
    </div>
</template>

<script setup lang="ts" name="crawlProduct">
    import { ref, onMounted, onUnmounted, onActivated, nextTick, computed } from 'vue'
    import { ElMessage, ElMessageBox } from 'element-plus'
    import XEUtils from 'xe-utils'
    import pluginGuideDialog from './components/pluginGuideDialog.vue'
    import lySearchBar from '@/components/lySearchBar.vue'
    import { createCrudConfig } from './crud'
    import type { CrawlProduct, GoodsClassOption } from './api'
    import type LyTable from '@/components/lyTable/index.vue'
    import { useUserState } from '@/store/userState'
    import { useRoute, useRouter } from 'vue-router'

    const route = useRoute()
    const router = useRouter()
    const userState = useUserState()
    const crudOptions = ref(createCrudConfig().crudOptions)

    const hasBtnPermission = (btnCode: string) => {
        return userState.hasButtonPermission(route.name as string, btnCode)
    }

    const isFull = ref(false)
    const isGuideVisible = ref(false)
    const claimingBatch = ref(false)
    const needsRefresh = ref(false)

    const formInline = ref<{
        crawl_status?: number
        title?: string
        spu?: string
        spider_name?: string
        supplier_name?: string
        goods_class?: string
    }>({})

    const tableref = ref<InstanceType<typeof LyTable> | null>(null)
    const guideDialogRef = ref<InstanceType<typeof pluginGuideDialog> | null>(null)
    const selection = ref<CrawlProduct[]>([])

    const goodsClassList = ref<GoodsClassOption[]>([])
    const goodsClassTree = computed(() =>
        XEUtils.toArrayTree(goodsClassList.value, { parentKey: 'parent', strict: false }) as GoodsClassOption[]
    )

    const loadOptions = async () => {
        const res = await crudOptions.value.request.options()
        if (res.code == 2000 && res.data) {
            goodsClassList.value = res.data.goods_class_list || []
        }
    }

    function selectionChange(selections: CrawlProduct[]) {
        selection.value = selections
    }

    const getPreviewList = (row: CrawlProduct): string[] => {
        const list = Array.isArray(row.extra_images) ? row.extra_images.filter(Boolean) : []
        if (!row.main_image) return list
        return [row.main_image, ...list.filter(url => url !== row.main_image)]
    }

    const tableBindProps = computed(() => ({
        ...crudOptions.value.table,
        ...crudOptions.value.pagination,
        apiObj: crudOptions.value.request.list,
        apiExportObj: crudOptions.value.request.export,
        params: formInline.value,
        column: crudOptions.value.columns,
        hideExport: !hasBtnPermission('Export'),
        hideImport: true,
    }))

    const setFull = () => {
        isFull.value = !isFull.value
        window.dispatchEvent(new Event('resize'))
    }

    const handleAddClick = () => {
        router.push('/crawlProduct/add')
    }

    const openPluginGuide = () => {
        isGuideVisible.value = true
        nextTick(() => {
            guideDialogRef.value?.handleOpen()
        })
    }

    const handleBatchClaim = () => {
        if (!selection.value.length) return
        ElMessageBox.confirm(
            `确定将选中的 ${selection.value.length} 款采集产品及其全部变体 SKU 认领同步到「商品管理 -> 商品列表」吗？`,
            '认领入库确认',
            {
                confirmButtonText: '确定认领',
                cancelButtonText: '取消',
                type: 'info',
            }
        ).then(async () => {
            claimingBatch.value = true
            try {
                const ids = selection.value.map(item => item.id)
                const res = await crudOptions.value.request.claim({ ids })
                if (res.code == 2000) {
                    ElMessage.success(res.msg || '认领入库成功')
                    search()
                } else {
                    ElMessage.warning(res.msg || '认领失败')
                }
            } finally {
                claimingBatch.value = false
            }
        }).catch(() => {})
    }

    function batch_del() {
        ElMessageBox.confirm(`确定删除选中的 ${selection.value.length} 款采集产品吗？`, '提示', {
            confirmButtonText: '确定',
            cancelButtonText: '取消',
            type: 'warning',
        }).then(() => {
            const ids = selection.value.map(item => item.id)
            crudOptions.value.request.del({ id: ids }).then((res) => {
                if (res.code == 2000) {
                    search()
                    ElMessage.success('删除成功')
                } else {
                    ElMessage.warning(res.msg)
                }
            })
        }).catch(() => {})
    }

    const handleAction = (row: CrawlProduct | null, flag: 'edit' | 'claim' | 'delete' | 'reset') => {
        switch (flag) {
            case 'edit':
                if (!row?.id) break
                router.push(`/crawlProduct/edit/${row.id}`)
                break
            case 'claim':
                if (!row) break
                ElMessageBox.confirm(
                    `确定将采集产品【${row.spu}】下的所有变体 SKU 认领同步到商品管理吗？`,
                    '认领入库',
                    {
                        confirmButtonText: '立即认领',
                        cancelButtonText: '取消',
                        type: 'info',
                    }
                ).then(async () => {
                    const res = await crudOptions.value.request.claim({ ids: [row.id] })
                    if (res.code == 2000) {
                        ElMessage.success(res.msg || '认领入库成功')
                        search()
                    } else {
                        ElMessage.warning(res.msg || '认领失败')
                    }
                }).catch(() => {})
                break
            case 'delete':
                if (!row) break
                ElMessageBox.confirm(`确定要删除采集产品【${row.spu}】吗？`, '警告', {
                    closeOnClickModal: false,
                    type: 'warning',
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

    const onProductSaved = () => {
        needsRefresh.value = true
    }

    onMounted(() => {
        loadOptions()
        window.addEventListener('crawl-product-saved', onProductSaved)
    })

    onActivated(() => {
        if (needsRefresh.value) {
            needsRefresh.value = false
            handleRefresh()
        }
    })

    onUnmounted(() => {
        window.removeEventListener('crawl-product-saved', onProductSaved)
    })
</script>

<style scoped lang="scss">
    .crawl-title-cell {
        display: flex;
        flex-direction: column;
        gap: 4px;
    }
    .crawl-title-text {
        font-size: 13px;
        font-weight: 500;
        color: var(--el-text-color-primary);
        line-height: 1.35;
        display: -webkit-box;
        -webkit-line-clamp: 2;
        -webkit-box-orient: vertical;
        overflow: hidden;
    }
    .crawl-meta-line {
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .crawl-source-link {
        font-size: 12px;
        color: var(--el-color-primary);
        text-decoration: none;

        &:hover {
            text-decoration: underline;
        }
    }
    .sku-count-badge {
        display: inline-flex;
        flex-direction: column;
        cursor: pointer;
        color: var(--el-color-primary);
        font-size: 13px;
        font-weight: 500;

        &:hover {
            text-decoration: underline;
        }
    }
    .claimed-sub {
        font-size: 11px;
        color: var(--el-color-success);
        font-weight: normal;
    }
</style>
