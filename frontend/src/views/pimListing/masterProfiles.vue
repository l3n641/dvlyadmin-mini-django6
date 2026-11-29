<template>
    <div class="pim-page-container">
        <div class="toolbar-card">
            <div class="toolbar-left">
                <el-select
                    v-model="queryForm.target_type"
                    placeholder="产品类型"
                    clearable
                    style="width: 140px"
                    @change="handleSearch"
                >
                    <el-option label="物理单品 (SINGLE)" value="SINGLE" />
                    <el-option label="组合装 (BUNDLE)" value="BUNDLE" />
                </el-select>
                <el-input
                    v-model.trim="queryForm.search"
                    placeholder="搜索 SKU / 葡语标准标题 / 品牌 / GTIN"
                    clearable
                    style="width: 280px"
                    @keyup.enter="handleSearch"
                    @clear="handleSearch"
                />
                <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
                <el-button :icon="Refresh" @click="handleReset">重置</el-button>
            </div>
            <div class="toolbar-right">
                <el-button type="primary" :icon="Plus" @click="goToAddPage">
                    新增产品母档案
                </el-button>
            </div>
        </div>

        <div class="table-card">
            <el-table :data="tableData" v-loading="loading" border stripe>
                <el-table-column type="index" label="#" width="50" align="center" />
                <el-table-column label="主图" width="76" align="center">
                    <template #default="{ row }">
                        <div class="list-thumb-box">
                            <el-image
                                v-if="row.images && row.images.length > 0"
                                :src="resolveMediaUrl(row.images[0])"
                                :preview-src-list="row.images.map(resolveMediaUrl)"
                                preview-teleported
                                fit="cover"
                                class="list-thumb-img"
                            />
                            <el-icon v-else :size="18" class="list-thumb-empty">
                                <Picture />
                            </el-icon>
                        </div>
                    </template>
                </el-table-column>
                <el-table-column label="类型" width="110" align="center">
                    <template #default="{ row }">
                        <el-tag :type="row.target_type === 'BUNDLE' ? 'success' : 'primary'" size="small">
                            {{ row.target_type === 'BUNDLE' ? '组合装 BOM' : '物理单品' }}
                        </el-tag>
                    </template>
                </el-table-column>
                <el-table-column prop="target_sku" label="目标 SKU" min-width="150" show-overflow-tooltip />
                <el-table-column prop="standard_title" label="葡语标准标题" min-width="200" show-overflow-tooltip />
                <el-table-column label="关联商品 SKU" min-width="180">
                    <template #default="{ row }">
                        <div v-if="row.bom_items && row.bom_items.length > 0" class="bom-tags-wrap">
                            <el-tag
                                v-for="(item, idx) in row.bom_items"
                                :key="`${item.goods_code}_${idx}`"
                                size="small"
                                type="info"
                                effect="plain"
                            >
                                {{ item.goods_code }} × {{ item.quantity || 1 }}
                            </el-tag>
                        </div>
                        <span v-else class="muted-empty">-</span>
                    </template>
                </el-table-column>
                <el-table-column prop="brand_name" label="品牌" width="100" show-overflow-tooltip />
                <el-table-column label="零售价" width="95" align="right">
                    <template #default="{ row }">{{ Number(row.retail_price || 0).toFixed(2) }}</template>
                </el-table-column>
                <el-table-column label="采购成本" width="95" align="right">
                    <template #default="{ row }">{{ Number(row.purchase_cost || 0).toFixed(2) }}</template>
                </el-table-column>
                <el-table-column label="克重 (g)" width="85" align="right">
                    <template #default="{ row }">{{ row.weight_g ?? 0 }}</template>
                </el-table-column>
                <el-table-column label="最大可售库存" width="115" align="right">
                    <template #default="{ row }">
                        <el-tag size="small" type="info" effect="plain">
                            {{ row.max_sellable_qty ?? 0 }}
                        </el-tag>
                    </template>
                </el-table-column>
                <el-table-column prop="updated_at" label="更新时间" width="165" />
                <el-table-column label="操作" width="210" align="center" fixed="right">
                    <template #default="{ row }">
                        <el-button type="success" link size="small" :icon="Upload" @click="goToWorkbench(row)">
                            去刊登
                        </el-button>
                        <el-button type="primary" link size="small" :icon="Edit" @click="goToEditPage(row)">
                            编辑
                        </el-button>
                        <el-button type="danger" link size="small" :icon="Delete" @click="handleDelete(row)">
                            删除
                        </el-button>
                    </template>
                </el-table-column>
            </el-table>

            <Pagination v-bind:child-msg="pageparm" @callFather="callFather" />
        </div>
    </div>
</template>

<script setup lang="ts" name="masterProfiles">
import { onActivated, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Delete, Edit, Picture, Plus, Refresh, Search, Upload } from '@element-plus/icons-vue'
import Pagination from '@/components/Pagination.vue'
import { resolveMediaUrl } from '@/views/productCrawl/crawlProduct/components/specHelper'
import pimApi, { type MasterProductProfile } from './api'

const router = useRouter()

const loading = ref(false)
const tableData = ref<MasterProductProfile[]>([])
const pageparm = ref({ page: 1, limit: 20, total: 0 })

const queryForm = reactive({
    page: 1,
    limit: 20,
    target_type: '',
    search: '',
})

const getData = async () => {
    loading.value = true
    try {
        const params: Record<string, unknown> = {
            page: queryForm.page,
            limit: queryForm.limit,
        }
        if (queryForm.target_type) params.target_type = queryForm.target_type
        if (queryForm.search) params.search = queryForm.search

        const res = await pimApi.listProfiles(params)
        if (res.code === 2000 && res.data) {
            tableData.value = res.data.data || []
            pageparm.value.page = res.data.page
            pageparm.value.limit = res.data.limit
            pageparm.value.total = res.data.total
        }
    } finally {
        loading.value = false
    }
}

const callFather = (parm: { page: number; limit: number }) => {
    queryForm.page = parm.page
    queryForm.limit = parm.limit
    getData()
}

const handleSearch = () => {
    queryForm.page = 1
    getData()
}

const handleReset = () => {
    queryForm.target_type = ''
    queryForm.search = ''
    queryForm.page = 1
    getData()
}

const goToAddPage = () => {
    router.push('/pimProfiles/add')
}

const goToEditPage = (row: MasterProductProfile) => {
    router.push(`/pimProfiles/edit/${row.id}`)
}

const handleDelete = async (row: MasterProductProfile) => {
    try {
        await ElMessageBox.confirm(`确认删除产品母档案「${row.target_sku}」？`, '删除确认', {
            type: 'warning',
        })
        const res = await pimApi.deleteProfile(row.id)
        if (res.code === 2000) {
            ElMessage.success('删除成功')
            getData()
        } else {
            ElMessage.error(res.msg || '删除失败')
        }
    } catch {
        // 取消
    }
}

const goToWorkbench = (row: MasterProductProfile) => {
    router.push({ path: '/pimWorkbench', query: { profile_id: String(row.id) } })
}

const handleProfileSaved = () => {
    getData()
}

onMounted(() => {
    getData()
    window.addEventListener('pim-profile-saved', handleProfileSaved)
})

onActivated(() => {
    getData()
})

onBeforeUnmount(() => {
    window.removeEventListener('pim-profile-saved', handleProfileSaved)
})
</script>

<style lang="scss" scoped>
.pim-page-container {
    padding: 12px 16px;
}

.toolbar-card,
.table-card {
    background: var(--el-bg-color);
    border: 1px solid var(--el-border-color-lighter);
    border-radius: 8px;
    padding: 14px 16px;
    margin-bottom: 12px;
}

.toolbar-card {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
}

.toolbar-left,
.toolbar-right {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}

.list-thumb-box {
    width: 46px;
    height: 46px;
    margin: 0 auto;
    border-radius: 6px;
    border: 1px solid var(--el-border-color-lighter);
    background: #f9fafb;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
}

.list-thumb-img {
    width: 46px;
    height: 46px;
}

.list-thumb-empty {
    color: #cbd5e1;
}

.bom-tags-wrap {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
}

.muted-empty {
    color: #9ca3af;
}
</style>
