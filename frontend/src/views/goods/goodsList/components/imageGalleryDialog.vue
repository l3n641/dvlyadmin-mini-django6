<template>
    <ly-dialog title="商品图册（已上传图片）" v-model="visible" width="780px" append-to-body destroy-on-close @closed="emits('closed')">
        <div class="gallery-toolbar">
            <el-input
                v-model.trim="keyword"
                placeholder="按文件名搜索图片"
                clearable
                style="width: 240px"
                @keyup.enter="loadGallery"
                @clear="loadGallery"
            />
            <el-button type="primary" plain icon="Search" @click="loadGallery">查询</el-button>
            <el-button icon="Refresh" @click="loadGallery">刷新</el-button>
            <span class="gallery-count">共 {{ galleryList.length }} 张，已选 {{ selectedSet.size }} 张</span>
        </div>

        <div class="gallery-body" v-loading="loading">
            <el-empty v-if="!loading && displayGalleryList.length === 0" description="暂无已上传图片" />
            <div v-else class="gallery-grid">
                <div
                    v-for="(item, idx) in displayGalleryList"
                    :key="item.url"
                    class="gallery-item"
                    :class="{ 'is-selected': selectedSet.has(item.url) }"
                    @click="toggleSelect(item.url)"
                >
                    <ly-image
                        :src="item.url"
                        fit="cover"
                        class="gallery-thumb"
                    />
                    <span v-if="mainImageUrl && item.url === mainImageUrl" class="gallery-main-badge">主图</span>
                    <span v-if="selectedSet.has(item.url)" class="gallery-check">
                        <el-icon><Check /></el-icon>
                    </span>
                    <div class="gallery-meta" :title="item.name">
                        <span class="gallery-name">{{ item.name }}</span>
                        <el-button
                            type="primary"
                            link
                            size="small"
                            @click.stop="openPreview(idx)"
                        >
                            预览
                        </el-button>
                    </div>
                </div>
            </div>
        </div>

        <el-image-viewer
            v-if="previewVisible"
            :url-list="previewUrlList"
            :initial-index="previewIndex"
            @close="previewVisible = false"
        />

        <template #footer>
            <el-button @click="visible = false">取 消</el-button>
            <el-button type="primary" @click="handleConfirm">确定选择</el-button>
        </template>
    </ly-dialog>
</template>

<script setup lang="ts">
    import { ref, computed } from 'vue'
    import { Check } from '@element-plus/icons-vue'
    import lyDialog from '@/components/dialog/dialog.vue'
    import api, { type GalleryImageItem } from '../api'

    const emits = defineEmits<{
        confirm: [urls: string[]]
        closed: []
    }>()

    const visible = ref(false)
    const loading = ref(false)
    const keyword = ref('')
    const galleryList = ref<GalleryImageItem[]>([])
    const selectedOrder = ref<string[]>([])
    const mainImageUrl = ref('')
    const selectedSet = computed(() => new Set(selectedOrder.value))

    const displayGalleryList = computed(() => {
        if (!mainImageUrl.value) return galleryList.value
        const mainItem = galleryList.value.find(item => item.url === mainImageUrl.value)
        if (!mainItem) return galleryList.value
        return [mainItem, ...galleryList.value.filter(item => item.url !== mainImageUrl.value)]
    })

    const previewVisible = ref(false)
    const previewIndex = ref(0)
    const previewUrlList = computed(() => displayGalleryList.value.map(item => item.url))

    const loadGallery = async () => {
        loading.value = true
        try {
            const res = await api.imageGallery(keyword.value ? { keyword: keyword.value } : undefined)
            if (res.code == 2000 && res.data) {
                galleryList.value = res.data.list || []
            }
        } finally {
            loading.value = false
        }
    }

    const handleOpen = async (currentUrls: string[] = [], mainUrl = '') => {
        selectedOrder.value = [...currentUrls]
        mainImageUrl.value = mainUrl || currentUrls[0] || ''
        keyword.value = ''
        visible.value = true
        await loadGallery()
    }

    const toggleSelect = (url: string) => {
        const idx = selectedOrder.value.indexOf(url)
        if (idx >= 0) {
            selectedOrder.value.splice(idx, 1)
        } else {
            selectedOrder.value.push(url)
        }
    }

    const openPreview = (idx: number) => {
        previewIndex.value = idx
        previewVisible.value = true
    }

    const handleConfirm = () => {
        emits('confirm', [...selectedOrder.value])
        visible.value = false
    }

    defineExpose({
        handleOpen
    })
</script>

<style scoped lang="scss">
    .gallery-toolbar {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 14px;
        flex-wrap: wrap;
    }
    .gallery-count {
        margin-left: auto;
        font-size: 13px;
        color: var(--el-text-color-secondary);
    }
    .gallery-body {
        min-height: 220px;
        max-height: 440px;
        overflow-y: auto;
        padding: 2px;
    }
    .gallery-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(124px, 1fr));
        gap: 12px;
    }
    .gallery-item {
        position: relative;
        border: 1px solid var(--el-border-color);
        border-radius: 6px;
        overflow: hidden;
        cursor: pointer;
        background: var(--el-fill-color-blank);
        transition: border-color 0.2s, box-shadow 0.2s;

        &:hover {
            border-color: var(--el-color-primary-light-3);
        }

        &.is-selected {
            border-color: var(--el-color-primary);
            box-shadow: 0 0 0 1px var(--el-color-primary-light-5);
        }
    }
    .gallery-thumb {
        width: 100%;
        height: 112px;
        display: block;
    }
    .gallery-main-badge {
        position: absolute;
        top: 6px;
        left: 6px;
        padding: 1px 6px;
        font-size: 11px;
        line-height: 16px;
        color: #fff;
        background: var(--el-color-primary);
        border-radius: 4px;
        pointer-events: none;
    }
    .gallery-check {
        position: absolute;
        top: 6px;
        right: 6px;
        width: 22px;
        height: 22px;
        border-radius: 50%;
        background: var(--el-color-primary);
        color: #fff;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 13px;
    }
    .gallery-meta {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 4px;
        padding: 4px 6px;
        border-top: 1px solid var(--el-border-color-lighter);
        background: var(--el-fill-color-light);
    }
    .gallery-name {
        font-size: 12px;
        color: var(--el-text-color-regular);
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
</style>
