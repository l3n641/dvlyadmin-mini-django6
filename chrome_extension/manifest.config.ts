import { defineManifest } from '@crxjs/vite-plugin'
import pkg from './package.json' with { type: 'json' }

const targetMatches = [
  '*://detail.1688.com/*',
  '*://www.yiwugo.com/*',
  '*://detail.yiwugo.com/*',
]

export default defineManifest({
  manifest_version: 3,
  name: '内部采集插件',
  version: pkg.version,
  description: '公司内部 1688 与义乌购商品采集',
  icons: {
    16: 'img/icon.png',
    48: 'img/icon.png',
    128: 'img/icon.png',
  },
  action: {
    default_icon: 'img/icon.png',
    default_title: 'Chrome 采集插件',
  },
  side_panel: {
    default_path: 'src/popup/index.html',
  },
  options_ui: {
    page: 'src/options/index.html',
    open_in_tab: true,
  },
  background: {
    service_worker: 'src/background/index.ts',
    type: 'module',
  },
  content_scripts: [
    {
      matches: targetMatches,
      js: ['src/content/bridge.ts'],
      run_at: 'document_idle',
    },
  ],
  permissions: ['tabs', 'activeTab', 'scripting', 'storage', 'notifications', 'sidePanel'],
  // 后端地址可在配置页修改，采集站点也需要脚本注入权限
  host_permissions: ['http://*/*', 'https://*/*'],
})
