<template>
    <div class="lytabledialog">
        <LyDialog v-model="dialogVisible" :title="loadingTitle" :width="width" :before-close="handleClose"
            :fullscreen="fullscreen">
            <slot name="search"></slot>
            <el-table ref="table" border :data="tableData" :size="size" :height="height" v-loading="loadingSave">
                <el-table-column type="index" width="60" label="序号" v-if="tableIndex">
                    <template #default="scope">
                        <span v-text="getIndex(scope.$index)"></span>
                    </template>
                </el-table-column>
                <slot></slot>
            </el-table>
            <Pagination :small="true" v-bind:child-msg="pageparm" @callFather="callFather"></Pagination>
        </LyDialog>
    </div>
</template>

<script lang="ts">
import { defineComponent, type PropType } from "vue";
import type { ComponentSize } from "element-plus";
import type { ApiParams, ApiResponse, PageData } from "@/types/api";
import Pagination from "@/components/Pagination.vue";
import { dateFormats } from "@/utils/util";
import LyDialog from "@/components/dialog/dialog.vue";

type DialogTableApiFn = (params?: ApiParams) => Promise<ApiResponse<PageData<unknown>>>;

export default defineComponent({
    emits: ['refreshData', 'closed'],
    name: "dialogTableList",
    components: { LyDialog, Pagination },
    props: {
        apiObj: { type: Function as PropType<DialogTableApiFn | null>, default: null },
        params: { type: Object as PropType<ApiParams>, default: () => ({}) },//网络请求的额外参数
        successCode: { type: Number, default: 2000 },//网络请求完成代码
        size: { type: String as PropType<ComponentSize>, default: "default" },
        fullscreen: { type: Boolean, default: false },
        tableIndex: { type: Boolean, default: false },
        limit: { type: Number, default: 10 },//每页条数
        height: { type: [Number,String], default: 500 },//表格高度
        width: { type: String, default: '50%' },//dialog宽度
    },
    data() {
        return {
            dialogVisible: false,
            loadingSave: false,
            loadingTitle: '',
            tableData: [] as unknown[],
            formInline: {
                page: 1,
                limit: this.limit,
            },
            pageparm: {
                page: 1,
                limit: this.limit,
                total: 0
            },
            formData: {} as ApiParams,
        }
    },
    methods: {
        // 表格序列号
        getIndex($index: number) {
            // (当前页 - 1) * 当前显示数据条数 + 当前行数据的索引 + 1
            return (this.pageparm.page - 1) * this.pageparm.limit + $index + 1
        },
        callFather(parm: { page: number; limit: number }) {
            this.formInline.page = parm.page
            this.formInline.limit = parm.limit
            this.getData()
        },
        handleClose() {
            this.$emit('closed')
        },
        handleOpen(params: ApiParams, flag: string) {
            this.loadingTitle = flag
            this.dialogVisible = true
            this.formData = Object.assign(this.formData, params)
            this.getData()
        },
        //获取表格数据
        getData() {
            this.loadingSave = true;
            const reqData: ApiParams & {
                page: number
                limit: number
                timerange?: [Date | string, Date | string]
                beginAt?: string
                endAt?: string
            } = {
                page: this.formInline.page,
                limit: this.formInline.limit,
            }
            Object.assign(reqData, this.params, this.formData)
            //存在时间日期范围处理
            if (reqData.timerange && Array.isArray(reqData.timerange)) {
                reqData.beginAt = dateFormats(reqData.timerange[0], 'yyyy-MM-dd hh:mm:ss');
                reqData.endAt = dateFormats(reqData.timerange[1], 'yyyy-MM-dd hh:mm:ss');
                delete reqData.timerange
            }
            if (!!this.apiObj) {
                this.apiObj(reqData).then((res) => {
                    this.loadingSave = false;
                    if (res.code == this.successCode) {
                        this.tableData = res.data.data
                        this.pageparm.page = res.data.page;
                        this.pageparm.limit = res.data.limit;
                        this.pageparm.total = res.data.total;
                    } else {
                        this.$message.warning(res.msg)
                    }
                })
            }
        },
        refresh(params: ApiParams){
            this.formData = Object.assign(this.formData, params)
            this.getData()
        }
    }
})
</script>
<style scoped>
.lytabledialog:deep(.el-dialog) .el-dialog__body {
    padding: 10px 20px 20px 20px;
}
</style>
