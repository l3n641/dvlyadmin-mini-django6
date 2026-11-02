import { createI18n, type LocaleMessageValue, type VueMessageType } from 'vue-i18n'
import el_zh_cn from 'element-plus/dist/locale/zh-cn.mjs'
import el_en from 'element-plus/dist/locale/en.mjs'
import zh_cn from './lang/zh_cn'
import en from './lang/en'

type LocaleDict = Record<string, LocaleMessageValue<VueMessageType>>

const messages: Record<string, LocaleDict> = {
  'zh-cn': {
		el: el_zh_cn as LocaleDict,
		...zh_cn
	},
	'en': {
		el: el_en as LocaleDict,
		...en
	}
}

const i18n = createI18n({
  legacy: false,
  locale: localStorage.getItem('language') || 'zh-cn',
  fallbackLocale: 'zh-cn',
  globalInjection: true,
  messages
})

export const t = i18n.global.t
export default i18n
