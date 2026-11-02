import { defineComponent, h, resolveComponent, type ComponentPublicInstance } from 'vue'

interface GrandParentInstance extends ComponentPublicInstance {
	currentPage?: number
	pageSize?: number
}

export default defineComponent({
	name: 'LyTableColumn',
	render() {
		return h(
			resolveComponent("el-table-column"),
			{
				index: this.index,
				...this.$attrs
			},
			this.$slots
		)
	},
	methods: {
		index(index: number) {
			if (this.$attrs.type === "index") {
				const parent = this.$parent
				const grandParent = parent?.$parent as GrandParentInstance | null | undefined
				const page = grandParent?.currentPage || 1
				const pageSize = grandParent?.pageSize || 10
				return (page - 1) * pageSize + index + 1
			}
		}
	}
})

