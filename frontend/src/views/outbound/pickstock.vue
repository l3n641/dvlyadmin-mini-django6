<template>
    <DnDetailTable
        table-name="pickstockTable"
        :columns="columns"
        :fixed-params="{ dn_status: 3, pick_only: true }"
    />
</template>

<script setup lang="ts" name="pickstock">
import type { CrudColumn } from '@/types/crud'
import DnDetailTable from './components/DnDetailTable.vue'

const columns: CrudColumn[] = [
    { label: '发货单号', prop: 'dn_code', minWidth: '165', fixed: 'left' },
    { label: '商品编码', prop: 'goods_code', minWidth: '140' },
    { label: '商品主图', prop: 'goods_image', width: '90' },
    { label: '商品描述', prop: 'goods_desc', minWidth: '160' },
    { label: '订单数量', prop: 'goods_qty', width: '110' },
    { label: '待拣货数量', prop: 'pick_qty', width: '115' },
    { label: '已拣货数量', prop: 'picked_qty', width: '115' },
    { label: '客户', prop: 'customer', minWidth: '140' },
    { label: '创建人', prop: 'creater', width: '100' },
    { label: '创建时间', prop: 'create_datetime', width: '170' },
    { label: '更新时间', prop: 'update_datetime', width: '170' },
]
</script>
