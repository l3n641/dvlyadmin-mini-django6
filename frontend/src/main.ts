import { createApp } from 'vue'

// ElementPlus
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import 'element-plus/theme-chalk/display.css'
import 'element-plus/theme-chalk/dark/css-vars.css'
import lyIntall from './lycustom'
import store from './store'
import router from './router'
import i18n from './locales'
import registerSvgIcon from '@/components/icons'
// 引入注册脚本
import 'virtual:svg-icons-register';

import App from './App.vue'
const app = createApp(App);

import Particles from "@tsparticles/vue3";
import { loadSlim } from "@tsparticles/slim";
import type { Engine } from "@tsparticles/engine";

app.use(Particles, {
    init: async (engine: Engine) => {
        await loadSlim(engine);
    },
});

// 注册 SVG 图标组件
registerSvgIcon(app)

app.use(ElementPlus);
app.use(i18n)
app.use(lyIntall);
app.use(store)
app.use(router);

app.mount('#app')
