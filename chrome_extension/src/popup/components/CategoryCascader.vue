<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { CategoryNode } from '@/shared/types'

const props = defineProps<{
  modelValue: number | string
  categories: CategoryNode[]
  disabled?: boolean
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: number | string): void
}>()

const isOpen = ref(false)
// 当前各级选中的节点链路
const selectedPath = ref<CategoryNode[]>([])

// 根据 modelValue 在整个分类树中查找链路
function findPathById(nodes: CategoryNode[], targetId: number | string): CategoryNode[] | null {
  for (const node of nodes) {
    if (String(node.id) === String(targetId)) {
      return [node]
    }
    if (node.children && node.children.length > 0) {
      const sub = findPathById(node.children, targetId)
      if (sub) {
        return [node, ...sub]
      }
    }
  }
  return null
}

// 监听 categories 或 modelValue 变动，自动同步 selectedPath
watch(
  [() => props.categories, () => props.modelValue],
  ([cats, val]) => {
    if (!val || !cats || cats.length === 0) {
      selectedPath.value = []
      return
    }
    const path = findPathById(cats, val)
    if (path) {
      selectedPath.value = path
    }
  },
  { immediate: true },
)

// 选中的文本显示（面包屑）
const displayText = computed(() => {
  if (selectedPath.value.length === 0) return ''
  return selectedPath.value.map((n) => n.name).join(' / ')
})

// 面板展开时，用户正在浏览的各级节点列表
const activePath = ref<CategoryNode[]>([])

function toggleDropdown() {
  if (props.disabled) return
  isOpen.value = !isOpen.value
  if (isOpen.value) {
    activePath.value = [...selectedPath.value]
  }
}

// 获取各列要显示的分类列表
const columns = computed(() => {
  const cols: CategoryNode[][] = []
  if (!props.categories || props.categories.length === 0) return cols

  cols.push(props.categories)
  for (let i = 0; i < activePath.value.length; i++) {
    const parent = activePath.value[i]
    if (parent.children && parent.children.length > 0) {
      cols.push(parent.children)
    } else {
      break
    }
  }
  return cols
})

function handleSelect(colIndex: number, node: CategoryNode) {
  activePath.value = [...activePath.value.slice(0, colIndex), node]
  // 如果没有子分类了，说明选到了叶子，直接确认选择并关闭
  if (!node.children || node.children.length === 0) {
    confirmSelection()
  }
}

function confirmSelection() {
  selectedPath.value = [...activePath.value]
  const last = selectedPath.value[selectedPath.value.length - 1]
  emit('update:modelValue', last ? last.id : '')
  isOpen.value = false
}

function handleClear() {
  selectedPath.value = []
  activePath.value = []
  emit('update:modelValue', '')
  isOpen.value = false
}
</script>

<template>
  <div class="cascader-container">
    <div class="input-row">
      <div
        class="input-box"
        :class="{ disabled, active: isOpen }"
        @click="toggleDropdown"
      >
        <span v-if="displayText" class="selected-text">{{ displayText }}</span>
        <span v-else class="placeholder">请选择商品分类...</span>
        <span class="arrow">{{ isOpen ? '▲' : '▼' }}</span>
      </div>
      <button
        type="button"
        class="btn-clear"
        :disabled="disabled || !modelValue"
        @click="handleClear"
      >
        不设分类
      </button>
    </div>

    <!-- 级联选择下拉面板 -->
    <div v-if="isOpen" class="dropdown-panel">
      <div v-if="categories.length === 0" class="empty-hint">暂无分类数据</div>
      <div v-else class="columns-wrapper">
        <div
          v-for="(col, colIndex) in columns"
          :key="colIndex"
          class="column"
        >
          <div
            v-for="item in col"
            :key="item.id"
            class="column-item"
            :class="{
              selected: activePath[colIndex]?.id === item.id,
              hasChildren: item.children && item.children.length > 0,
            }"
            @click="handleSelect(colIndex, item)"
          >
            <span class="item-name">{{ item.name }}</span>
            <span v-if="item.children && item.children.length > 0" class="item-arrow">›</span>
          </div>
        </div>
      </div>
      <div v-if="activePath.length > 0" class="panel-footer">
        <span class="current-crumb">
          当前选中: {{ activePath.map((n) => n.name).join(' / ') }}
        </span>
        <button type="button" class="btn-confirm" @click="confirmSelection">确定</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.cascader-container {
  position: relative;
  width: 100%;
}

.input-row {
  display: flex;
  gap: 8px;
  align-items: center;
}

.input-box {
  flex: 1;
  min-height: 32px;
  padding: 4px 10px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  background: #ffffff;
  cursor: pointer;
  font-size: 13px;
  user-select: none;
  transition: border-color 0.15s, box-shadow 0.15s;
}

.input-box:hover:not(.disabled) {
  border-color: #9ca3af;
}

.input-box.active {
  border-color: #3b82f6;
  box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.15);
}

.input-box.disabled {
  background-color: #f3f4f6;
  cursor: not-allowed;
  opacity: 0.7;
}

.selected-text {
  color: #111827;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.placeholder {
  color: #9ca3af;
}

.arrow {
  font-size: 10px;
  color: #6b7280;
  margin-left: 6px;
}

.btn-clear {
  padding: 6px 12px;
  font-size: 12px;
  border: 1px solid #d1d5db;
  background-color: #f9fafb;
  color: #374151;
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;
}

.btn-clear:hover:not(:disabled) {
  background-color: #f3f4f6;
  color: #111827;
}

.btn-clear:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.dropdown-panel {
  position: absolute;
  top: calc(100% + 4px);
  left: 0;
  right: 0;
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
  z-index: 50;
  overflow: hidden;
}

.empty-hint {
  padding: 16px;
  text-align: center;
  color: #9ca3af;
  font-size: 13px;
}

.columns-wrapper {
  display: flex;
  max-height: 220px;
  overflow-x: auto;
  border-bottom: 1px solid #f3f4f6;
}

.column {
  flex: 1;
  min-width: 110px;
  max-width: 180px;
  overflow-y: auto;
  border-right: 1px solid #f3f4f6;
  padding: 4px 0;
}

.column:last-child {
  border-right: none;
}

.column-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 12px;
  font-size: 12px;
  color: #374151;
  cursor: pointer;
  user-select: none;
}

.column-item:hover {
  background-color: #f3f4f6;
}

.column-item.selected {
  background-color: #eff6ff;
  color: #2563eb;
  font-weight: 500;
}

.item-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.item-arrow {
  font-size: 14px;
  color: #9ca3af;
  margin-left: 4px;
}

.panel-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  background-color: #f9fafb;
}

.current-crumb {
  flex: 1;
  min-width: 0;
  font-size: 12px;
  color: #4b5563;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-right: 8px;
}

.btn-confirm {
  padding: 4px 10px;
  font-size: 12px;
  border-radius: 4px;
  background-color: #2563eb;
  color: #ffffff;
  border: none;
  cursor: pointer;
}

.btn-confirm:hover {
  background-color: #1d4ed8;
}
</style>
