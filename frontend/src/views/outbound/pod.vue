<template>
    <DnDetailTable
        table-name="podTable"
        :columns="columns"
        :fixed-params="{ dn_status: 6 }"
    />
</template>

<script setup lang="ts" name="pod">
import type { CrudColumn } from '@/types/crud'
import DnDetailTable from './components/DnDetailTable.vue'

const columns: CrudColumn[] = [
    { label: '发货单号', prop: 'dn_code', minWidth: '165', fixed: 'left' },
    { label: '商品编码', prop: 'goods_code', minWidth: '140' },
    { label: '商品主图', prop: 'goods_image', width: '90' },
    { label: '商品描述', prop: 'goods_desc', minWidth: '160' },
    { label: '订单数量', prop: 'goods_qty', width: '105' },
    { label: '实际到货数量', prop: 'delivery_actual_qty', width: '120' },
    { label: '到货短少', prop: 'delivery_shortage_qty', width: '105' },
    { label: '多到货', prop: 'delivery_more_qty', width: '100' },
    { label: '到货破损', prop: 'delivery_damage_qty', width: '105' },
    { label: '客户', prop: 'customer', minWidth: '140' },
    { label: '创建人', prop: 'creater', width: '100' },
    { label: '创建时间', prop: 'create_datetime', width: '170' },
    { label: '更新时间', prop: 'update_datetime', width: '170' },
]
</script>
