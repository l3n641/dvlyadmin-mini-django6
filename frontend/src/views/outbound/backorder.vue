<template>
    <DnDetailTable
        table-name="backorderTable"
        :columns="columns"
        :fixed-params="{ dn_status: 2, back_order_label: true }"
        :show-delete-back-order="true"
    />
</template>

<script setup lang="ts" name="backorder">
import type { CrudColumn } from '@/types/crud'
import DnDetailTable from './components/DnDetailTable.vue'

const columns: CrudColumn[] = [
    { label: '发货单号', prop: 'dn_code', minWidth: '165', fixed: 'left' },
    { label: '商品编码', prop: 'goods_code', minWidth: '140' },
    { label: '商品主图', prop: 'goods_image', width: '90' },
    { label: '商品描述', prop: 'goods_desc', minWidth: '160' },
    { label: '欠货数量', prop: 'goods_qty', width: '110' },
    { label: '商品重量(kg)', prop: 'goods_weight', width: '120' },
    { label: '商品体积(m³)', prop: 'goods_volume', width: '120' },
    { label: '客户', prop: 'customer', minWidth: '140' },
    { label: '创建人', prop: 'creater', width: '100' },
    { label: '创建时间', prop: 'create_datetime', width: '170' },
    { label: '更新时间', prop: 'update_datetime', width: '170' },
]
</script>
