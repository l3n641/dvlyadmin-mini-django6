<template>
    <AsnDetailTable
        table-name="asnfinishTable"
        :columns="columns"
        :fixed-params="{ asn_status: 5 }"
    />
</template>

<script setup lang="ts" name="asnfinish">
import type { CrudColumn } from '@/types/crud'
import AsnDetailTable from './components/AsnDetailTable.vue'

const columns: CrudColumn[] = [
    { label: '到货通知书单号', prop: 'asn_code', minWidth: '165', fixed: 'left' },
    { label: '商品编码', prop: 'goods_code', minWidth: '140' },
    { label: '商品主图', prop: 'goods_image', width: '90' },
    { label: '商品描述', prop: 'goods_desc', minWidth: '160' },
    { label: '到货通知书数量', prop: 'goods_qty', width: '130' },
    { label: '实际到货数量', prop: 'goods_actual_qty', width: '120' },
    { label: '进货价格', prop: 'purchase_price', width: '105' },
    { label: '商品成本', prop: 'goods_cost', width: '105' },
    { label: '到货短少数量', prop: 'goods_shortage_qty', width: '120' },
    { label: '多到货数量', prop: 'goods_more_qty', width: '110' },
    { label: '到货破损数量', prop: 'goods_damage_qty', width: '120' },
    { label: '供应商', prop: 'supplier', minWidth: '140' },
    { label: '创建人', prop: 'creater', width: '100' },
    { label: '创建时间', prop: 'create_datetime', width: '170' },
    { label: '更新时间', prop: 'update_datetime', width: '170' },
]
</script>
