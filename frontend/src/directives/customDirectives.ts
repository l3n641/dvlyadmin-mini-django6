import type { App, DirectiveBinding } from 'vue';

/**
 * 自定义拖动指令
 */
export function dragDirective(app: App) {
	app.directive('drag', {
		mounted(el: HTMLElement, _binding: DirectiveBinding) {
			const oDiv = el; // 当前元素
            let firstTime = 0;
            let lastTime = 0;
            // 禁止选择网页上的文字
            document.onselectstart = function() {
            	return false;
            };
            oDiv.onmousedown = function(e: MouseEvent){
                // 鼠标按下，计算当前元素距离可视区的距离
                const disX = e.clientX - oDiv.offsetLeft;
                const disY = e.clientY - oDiv.offsetTop;
                document.onmousemove = function(e: MouseEvent){
                    oDiv.setAttribute('drag-flag', 'true');
                    firstTime = new Date().getTime();
                    // 计算移动的距离
                    const l = e.clientX - disX;
                    const t = e.clientY - disY;

                    // 移动当前元素
                    if (t > 0 && t < document.body.clientHeight - 50) {
                        oDiv.style.top = t + "px";
                    }
                    if (l > 0 && l < document.body.clientWidth - 50) {
                        oDiv.style.left = l + "px";
                    }
                }
                document.onmouseup = function(){
                    lastTime = new Date().getTime();
                    if ((lastTime - firstTime) > 200) {
                        oDiv.setAttribute('drag-flag', 'false');
                    }
                    document.onmousemove = null;
                    document.onmouseup = null;
                };
                return false;
            };
		},
	});
}
