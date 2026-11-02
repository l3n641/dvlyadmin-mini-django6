/// <reference types="vite/client" />

declare module '*.vue' {
  import type { DefineComponent } from 'vue'
  const component: DefineComponent
  export default component
}

declare module 'virtual:svg-icons-register';
declare module 'cropper';
declare module 'element-plus/dist/locale/*.mjs';
