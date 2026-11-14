<template>
    <ly-dialog title="库位标签预览与打印" v-model="visible" width="460px" destroy-on-close @closed="emits('closed')">
        <div id="bin-label-print-area" class="bin-label-card">
            <div class="bin-label-main">
                <div class="bin-label-info">
                    <div class="bin-label-row">
                        <span class="bin-label-title">所属仓库：</span>
                        <span class="bin-label-value">{{ labelData.warehouse_name || '-' }}</span>
                    </div>
                    <div class="bin-label-row bin-name-highlight">
                        <span class="bin-label-title">库位名称：</span>
                        <span class="bin-label-value">{{ labelData.bin_name }}</span>
                    </div>
                    <div class="bin-label-row">
                        <span class="bin-label-title">库位尺寸：</span>
                        <span class="bin-label-value">{{ labelData.bin_size }}</span>
                    </div>
                    <div class="bin-label-row">
                        <span class="bin-label-title">库位属性：</span>
                        <span class="bin-label-value">{{ labelData.bin_property }}</span>
                    </div>
                </div>
                <div class="bin-label-code">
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
    import type { BinSet } from '../api'

    const emits = defineEmits<{
        closed: []
    }>()

    const visible = ref(false)
    const labelData = ref<Partial<BinSet>>({})
    const matrixSize = 21

    // 根据 bar_code 生成确定性的 21x21 二维码视觉矩阵（含标准定位角标，参考 GreaterWMS 标签样式）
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

        const seedStr = String(labelData.value.bar_code || labelData.value.bin_name || 'GreaterWMS')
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

    const handleOpen = (row: BinSet | null) => {
        labelData.value = row || {}
        visible.value = true
    }

    const handlePrint = () => {
        const printEl = document.getElementById('bin-label-print-area')
        if (!printEl) return
        const printWindow = window.open('', '_blank', 'width=520,height=360')
        if (!printWindow) return
        printWindow.document.write(`
            <html>
                <head>
                    <title>库位标签 - ${labelData.value.bin_name || ''}</title>
                    <style>
                        body { margin: 16px; font-family: "Microsoft YaHei", sans-serif; }
                        .bin-label-card { border: 2px solid #222; border-radius: 6px; padding: 14px; width: 380px; }
                        .bin-label-main { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
                        .bin-label-info { flex: 1; }
                        .bin-label-row { margin-bottom: 8px; font-size: 14px; color: #333; }
                        .bin-name-highlight { font-size: 18px; font-weight: bold; color: #000; }
                        .bin-label-title { color: #555; }
                        .bin-label-code { width: 100px; text-align: center; }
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
.bin-label-card {
    border: 2px solid #303133;
    border-radius: 8px;
    padding: 16px;
    background: #fff;
}
.bin-label-main {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
}
.bin-label-info {
    flex: 1;
}
.bin-label-row {
    margin-bottom: 8px;
    font-size: 14px;
    line-height: 1.5;
}
.bin-name-highlight {
    font-size: 17px;
    font-weight: 700;
    color: var(--el-color-primary);
}
.bin-label-title {
    color: #606266;
}
.bin-label-value {
    color: #303133;
}
.bin-label-code {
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
