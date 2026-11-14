<template>
    <ly-dialog title="商品电子面单预览与打印" v-model="visible" width="480px" destroy-on-close @closed="emits('closed')">
        <div id="goods-label-print-area" class="goods-label-card">
            <div class="goods-label-main">
                <div class="goods-label-info">
                    <div class="goods-label-row goods-code-highlight">
                        <span class="goods-label-title">商品编码：</span>
                        <span class="goods-label-value">{{ labelData.goods_code }}</span>
                    </div>
                    <div class="goods-label-row" v-if="labelData.spu">
                        <span class="goods-label-title">SPU：</span>
                        <span class="goods-label-value">{{ labelData.spu }}</span>
                    </div>
                    <div class="goods-label-row">
                        <span class="goods-label-title">商品描述：</span>
                        <span class="goods-label-value">{{ labelData.goods_desc || '-' }}</span>
                    </div>
                    <div class="goods-label-row">
                        <span class="goods-label-title">商品规格：</span>
                        <span class="goods-label-value">{{ labelData.goods_specs || '-' }}（{{ labelData.goods_unit || '-' }}）</span>
                    </div>
                    <div class="goods-label-row">
                        <span class="goods-label-title">供应商：</span>
                        <span class="goods-label-value">{{ labelData.goods_supplier || '-' }}</span>
                    </div>
                </div>
                <div class="goods-label-code">
                    <svg :viewBox="`0 0 ${matrixSize} ${matrixSize}`" class="qr-svg" shape-rendering="crispEdges">
                        <rect width="100%" height="100%" fill="#ffffff" />
                        <template v-for="(row, rIdx) in qrMatrix" :key="rIdx">
                            <template v-for="(cell, cIdx) in row" :key="cIdx">
                                <rect v-if="cell" :x="cIdx" :y="rIdx" width="1" height="1" fill="#000000" />
                            </template>
                        </template>
                    </svg>
                    <div class="bar-code-text">{{ (labelData.bar_code || '').slice(0, 16) }}</div>
                </div>
            </div>
        </div>
        <template #footer>
            <el-button @click="visible = false">关 闭</el-button>
            <el-button type="primary" icon="Printer" @click="handlePrint">打印标签</el-button>
        </template>
    </ly-dialog>
</template>

<script setup lang="ts">
    import { ref, computed } from 'vue'
    import lyDialog from "@/components/dialog/dialog.vue"
    import type { Goods } from '../api'

    const emits = defineEmits<{
        closed: []
    }>()

    const visible = ref(false)
    const labelData = ref<Partial<Goods>>({})
    const matrixSize = 21

    const qrMatrix = computed(() => {
        const size = matrixSize
        const grid: boolean[][] = Array.from({ length: size }, () => Array(size).fill(false))

        const drawFinder = (startR: number, startC: number) => {
            for (let r = 0; r < 7; r++) {
                for (let c = 0; c < 7; c++) {
                    const isBorder = r === 0 || r === 6 || c === 0 || c === 6
                    const isInner = r >= 2 && r <= 4 && c >= 2 && c <= 4
                    grid[startR + r][startC + c] = isBorder || isInner
                }
            }
        }
        drawFinder(0, 0)
        drawFinder(0, size - 7)
        drawFinder(size - 7, 0)

        const seedStr = String(labelData.value.bar_code || labelData.value.goods_code || 'GreaterWMS')
        let hash = 2166136261
        for (let i = 0; i < seedStr.length; i++) {
            hash ^= seedStr.charCodeAt(i)
            hash = Math.imul(hash, 16777619)
        }

        for (let r = 0; r < size; r++) {
            for (let c = 0; c < size; c++) {
                const inTopLeft = r < 8 && c < 8
                const inTopRight = r < 8 && c >= size - 8
                const inBottomLeft = r >= size - 8 && c < 8
                if (inTopLeft || inTopRight || inBottomLeft) continue
                hash ^= (r * 31 + c * 17) & 0xff
                hash = Math.imul(hash, 16777619)
                grid[r][c] = (Math.abs(hash) % 2) === 1
            }
        }
        return grid
    })

    const handleOpen = (row: Goods | null) => {
        labelData.value = row || {}
        visible.value = true
    }

    const handlePrint = () => {
        const printEl = document.getElementById('goods-label-print-area')
        if (!printEl) return
        const printWindow = window.open('', '_blank', 'width=520,height=360')
        if (!printWindow) return
        printWindow.document.write(`
            <html>
                <head>
                    <title>商品标签 - ${labelData.value.goods_code || ''}</title>
                    <style>
                        body { margin: 16px; font-family: "Microsoft YaHei", sans-serif; }
                        .goods-label-card { border: 2px solid #222; border-radius: 6px; padding: 14px; width: 390px; }
                        .goods-label-main { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
                        .goods-label-info { flex: 1; }
                        .goods-label-row { margin-bottom: 8px; font-size: 14px; color: #333; }
                        .goods-code-highlight { font-size: 18px; font-weight: bold; color: #000; }
                        .goods-label-title { color: #555; }
                        .goods-label-code { width: 100px; text-align: center; }
                        .qr-svg { width: 90px; height: 90px; border: 1px solid #eee; padding: 4px; }
                        .bar-code-text { font-size: 10px; color: #666; word-break: break-all; margin-top: 4px; }
                    </style>
                </head>
                <body>
                    ${printEl.outerHTML}
                    <script>
                        window.onload = function() {
                            window.print();
                            window.close();
                        };
                    <\/script>
                </body>
            </html>
        `)
        printWindow.document.close()
    }

    defineExpose({
        handleOpen
    })
</script>

<style scoped>
.goods-label-card {
    border: 2px solid #303133;
    border-radius: 8px;
    padding: 16px;
    background: #fff;
}
.goods-label-main {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
}
.goods-label-info {
    flex: 1;
}
.goods-label-row {
    margin-bottom: 8px;
    font-size: 14px;
    line-height: 1.5;
}
.goods-code-highlight {
    font-size: 17px;
    font-weight: 700;
    color: var(--el-color-primary);
}
.goods-label-title {
    color: #606266;
}
.goods-label-value {
    color: #303133;
}
.goods-label-code {
    width: 110px;
    display: flex;
    flex-direction: column;
    align-items: center;
}
.qr-svg {
    width: 96px;
    height: 96px;
    border: 1px solid #dcdfe6;
    padding: 4px;
    background: #fff;
}
.bar-code-text {
    font-size: 11px;
    color: #909399;
    margin-top: 4px;
}
</style>
