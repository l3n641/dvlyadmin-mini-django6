# 内部商品采集 Chrome 插件 (v2.0.0 重构版)

基于 **Manifest V3 + Vite 6 + Vue 3 + TypeScript** 架构对原 `origin_code` (Manifest V2 + jQuery) 扩展进行的现代化全量重构。

---

## 🌟 重构亮点与对比

| 模块 / 维度 | 原始版本 (`origin_code`) | 重构版本 (`v2.0.0`) |
| :--- | :--- | :--- |
| **扩展规范** | Manifest V2 (旧规范，无法在现代 Chrome 应用商店与新内核运行) | **Manifest V3** (遵循 Chrome 最新安全规范与 Service Worker 架构) |
| **技术栈** | 原生 JS + jQuery 3.5.1 + 杂乱 DOM 操作 | **Vue 3 Composition API + TypeScript 5.8+ + Vite + CRXJS** |
| **脚本注入模式** | 动态向 `<head>` 插入 `<script>` 标签并 postMessage 跨世界通信 | **双层 Content Script** (`MAIN` world 原生注入 + `ISOLATED` world 消息 Bridge) |
| **模块化与类型** | 全局变量与裸脚本依赖，无类型检查 | **全量 TypeScript** 强类型约束，接口与数据载荷类型完全收敛 |
| **弹出页 (Popup)** | 手写 HTML + jQuery + jQuery 级联插件 | **Vue 3 单文件组件**，原生响应式状态，现代化纯 CSS 级联选择器 |
| **尺码表系统** | 繁琐的字符串拼接与 DOM 操作 | **响应式数据流**，支持多行规格值动态编辑与实时表格网格预览 |
| **系统配置页** | 简易表单，无状态反馈 | 现代化配置面板，带登录校验、加载指示、错误提示与登录状态管理 |
| **网络请求与通知** | Popup 前台 AJAX 请求，关闭即中断 | **Service Worker Background 代理**，后台异步提交，桌面原生通知反馈 |

---

## 📁 目录结构

```text
├── manifest.config.ts        # Manifest V3 配置文件 (@crxjs/vite-plugin)
├── vite.config.ts            # Vite 构建配置
├── package.json              # 依赖管理与构建脚本
├── public/                   # 静态资源 (插件图标等)
│   └── img/icon.png
├── src/
│   ├── background/           # Service Worker 后台服务
│   │   └── index.ts          # 请求代理提交、桌面通知、拼多多请求头拦截
│   ├── collectors/           # 各电商平台页面数据采集器
│   │   ├── dom.ts            # 现代 DOM 提取工具函数 (无 jQuery 依赖)
│   │   ├── globals.d.ts      # 采集站点页面 window 全局变量类型声明
│   │   ├── alibaba.ts        # 1688 (支持新版 __INIT_DATA 与旧版 iDetailData)
│   │   ├── aliexpress.ts     # 速卖通 (AliExpress)
│   │   ├── pinduoduo.ts      # 拼多多批发
│   │   ├── vova.ts           # VOVA 平台
│   │   ├── vvic.ts           # 搜款网 (VVIC)
│   │   ├── yiwugo-cn.ts      # 义乌购中文站 (规格/属性/单品三模式解析)
│   │   ├── yiwugo-en.ts      # 义乌购英文站
│   │   └── index.ts          # 采集器统一调度与自适应域名执行入口
│   ├── content/              # 页面注入脚本
│   │   ├── main.ts           # 运行在页面 MAIN world 的采集器入口
│   │   └── bridge.ts         # 运行在 ISOLATED world 的通信桥梁
│   ├── options/              # 选项配置页 (Vue 3)
│   │   ├── App.vue           # 服务器地址、账号密码登录验证与状态管理
│   │   ├── index.html
│   │   └── main.ts
│   ├── popup/                # 点击插件图标弹出的主界面 (Vue 3)
│   │   ├── components/
│   │   │   ├── CategoryCascader.vue # 多级分类级联选择器组件
│   │   │   └── SizeChartEditor.vue  # 尺码表编辑与实时预览组件
│   │   ├── App.vue           # 采集控制面板、表单联动与提交
│   │   ├── index.html
│   │   └── main.ts
│   └── shared/               # 共享类型与工具库
│       ├── api.ts            # Fetch 封装与全部后端接口调用
│       ├── messages.ts       # Extension 内部通信消息定义与 helper
│       ├── platforms.ts      # 7 大平台域名映射与接口路由配置
│       ├── storage.ts        # chrome.storage 强类型存取封装
│       └── types.ts          # 核心业务与接口类型定义
└── origin_code/              # 原始遗留代码 (参考与备份)
```

---

## 🛒 支持采集的电商平台

| 平台名称 | 域名 | 采集策略 | 后端接口 |
| :--- | :--- | :--- | :--- |
| **1688 (阿里巴巴)** | `detail.1688.com` | 新版自动解析 `__INIT_DATA`，旧版解析 DOM & `iDetailData` | `api/collection_product_alibaba` (旧) / `api/collection_product_alibaba_new` (新) |
| **速卖通** | `www.aliexpress.com` | 解析页面全局 `runParams.data` | `api/collection_product_aliexpress` |
| **拼多多批发** | `pifa.pinduoduo.com` | 解析商品信息，Background 自动截取请求头 | `api/collection_product_pingduoduo` |
| **VOVA** | `www.vova.com` | 抓取完整页面结构与文档信息 | `api/collection_product_vova` |
| **搜款网 (VVIC)** | `www.vvic.com` | 解析页面全局 `_SKUMAP`, `_MARKETNAME` 等 | `api/collection_product_vvic` |
| **义乌购 (中文站)** | `www.yiwugo.com` | 支持规格表、属性笛卡尔积与单品抓取 | `api/yiwugo_cn_collection` |
| **义乌购 (英文站)** | `en.yiwugo.com` | 解析主图、详情图、价格与描述 | `api/yiwugo_en_collection` |

---

## 🛠️ 开发与调试

### 1. 安装依赖
```bash
npm install
```

### 2. 启动开发模式 (热重载 HMR)
```bash
npm run dev
```

### 3. 构建发布包
```bash
npm run build
```
执行完毕后，生成的产物将输出在 `dist/` 目录中。

### 4. 在 Chrome 浏览器中加载
1. 打开 Chrome 浏览器，访问 `chrome://extensions/`
2. 开启右上角的 **“开发者模式” (Developer mode)**
3. 点击 **“加载已解压的扩展程序” (Load unpacked)**
4. 选择本项目中的 `dist` 目录即可开始使用
