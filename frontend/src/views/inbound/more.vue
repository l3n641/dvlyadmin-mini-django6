<template>
    <AsnDetailTable
        table-name="moreTable"
        :columns="columns"
        :fixed-params="{ more_only: true }"
    />
</template>

<script setup lang="ts" name="more">
import type { CrudColumn } from '@/types/crud'
import AsnDetailTable from './components/AsnDetailTable.vue'

const columns: CrudColumn[] = [
    { label: '到货通知书单号', prop: 'asn_code', minWidth: '165', fixed: 'left' },
    { label: '商品编码', prop: 'goods_code', minWidth: '140' },
    { label: '商品主图', prop: 'goods_image', width: '90' },
    { label: '商品描述', prop: 'goods_desc', minWidth: '160' },
    { label: '到货通知书数量', prop: 'goods_qty', width: '130' },
    { label: '实际到货数量', prop: 'goods_actual_qty', width: '120' },
    { label: '多到货数量', prop: 'goods_more_qty', width: '110' },
    { label: '供应商', prop: 'supplier', minWidth: '140' },
    { label: '创建人', prop: 'creater', width: '100' },
    { label: '创建时间', prop: 'create_datetime', width: '170' },
    { label: '更新时间', prop: 'update_datetime', width: '170' },
]
</script>
