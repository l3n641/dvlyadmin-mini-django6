<template>
    <ly-dialog
        title="浏览器采集插件对接指南"
        v-model="visible"
        width="680px"
        append-to-body
        destroy-on-close
        @closed="emits('closed')"
    >
        <div class="guide-body">
            <el-alert
                title="支持义乌购（中文站/英文站）、1688、速卖通、拼多多批发、搜款网等商品一键采集入库"
                type="success"
                :closable="false"
                show-icon
                style="margin-bottom: 16px;"
            />

            <el-steps direction="vertical" :active="4" finish-status="success">
                <el-step title="第一步：加载 Chrome 采集插件">
                    <template #description>
                        <div class="step-desc">
                            打开 Chrome 浏览器访问 <code>chrome://extensions/</code>，开启右上角<strong>「开发者模式」</strong>，点击<strong>「加载已解压的扩展程序」</strong>，选择项目根目录下的：
                            <div class="code-line">
                                <code>chrome_extension/dist</code>
                            </div>
                        </div>
                    </template>
                </el-step>
                <el-step title="第二步：配置后端服务器与登录凭据">
                    <template #description>
                        <div class="step-desc">
                            点击浏览器右上角插件图标 → 点击右上角齿轮 <strong>⚙ 系统配置</strong>，填入当前后端服务地址与后台登录账号密码：
                            <div class="code-line">
                                <span>推荐服务器地址：</span>
                                <code>{{ currentOrigin }}/</code>
                                <el-button type="primary" link size="small" @click="copyOrigin">复制地址</el-button>
                            </div>
                        </div>
                    </template>
                </el-step>
                <el-step title="第三步：在义乌购商品详情页一键采集">
                    <template #description>
                        <div class="step-desc">
                            打开任意义乌购商品页（如 <code>https://www.yiwugo.com/product/detail/xxx.html</code>），点击插件图标，插件会自动抓取标题、档口、轮播图、多颜色规格表及详情图，选择<strong>商品分类</strong>并设置<strong>溢价</strong>后点击<strong>「立即采集商品」</strong>。
                        </div>
                    </template>
                </el-step>
                <el-step title="第四步：编辑与认领到商品管理">
                    <template #description>
                        <div class="step-desc">
                            采集成功后在此列表刷新即可查看。点击<strong>「编辑」</strong>可调整变体规格矩阵、批量填充价格尺寸、配置按颜色分组的规格附图；确认无误后点击<strong>「认领入库」</strong>即可自动同步到「商品管理 -> 商品列表」并自动补齐供应商与字典项。
                        </div>
                    </template>
                </el-step>
            </el-steps>
        </div>
        <template #footer>
            <el-button type="primary" @click="visible = false">我知道了</el-button>
        </template>
    </ly-dialog>
</template>

<script setup lang="ts">
    import { ref, computed } from 'vue'
    import { ElMessage } from 'element-plus'
    import lyDialog from '@/components/dialog/dialog.vue'

    const emits = defineEmits<{
        closed: []
    }>()

    const visible = ref(false)
    const currentOrigin = computed(() => window.location.origin)

    const copyOrigin = async () => {
        try {
            await navigator.clipboard.writeText(`${currentOrigin.value}/`)
            ElMessage.success('已复制服务器地址')
        } catch {
            ElMessage.info(`请手动复制: ${currentOrigin.value}/`)
        }
    }

    const handleOpen = () => {
        visible.value = true
    }

    defineExpose({
        handleOpen,
    })
</script>

<style scoped lang="scss">
    .guide-body {
        padding: 4px 8px;
    }
    .step-desc {
        font-size: 13px;
        line-height: 1.6;
        color: var(--el-text-color-regular);
        margin-bottom: 12px;

        code {
            padding: 2px 6px;
            background: var(--el-fill-color-light);
            border: 1px solid var(--el-border-color-lighter);
            border-radius: 4px;
            color: var(--el-color-primary);
            font-family: monospace;
        }
    }
    .code-line {
        margin-top: 6px;
        display: flex;
        align-items: center;
        gap: 8px;
    }
</style>
