import { ElNotification as message } from 'element-plus';
import { getToken } from "@/utils/util";
import sysConfig from "@/config";
import { useLywebsocket } from "@/store/websocket";

function getJWTAuthorization(): string {
    const token = getToken();
    const jwt = 'JWTlybbn' + token;
    return jwt;
}

export interface LyWebSocketType {
    websocket: WebSocket | null
    socketOpen: boolean
    hearbeatTimer: ReturnType<typeof setInterval> | null
    hearbeatInterval: number
    isReconnect: boolean
    reconnectCount: number
    reconnectCurrent: number
    reconnectTimer: ReturnType<typeof setTimeout> | null
    reconnectInterval: number
    initWebSocket(revMessage?: ((e: MessageEvent) => void) | null): void | null
    startHeartbeat(): void
    sendWebSocketMessage(data: unknown, callback?: (() => void) | null): void
    closeWebSocket(): void
    reconnectWebSocket(revMessage?: ((e: MessageEvent) => void) | null): void
}

const lyWebSocket: LyWebSocketType = {
    websocket: null,
    socketOpen: false,
    hearbeatTimer: null,
    hearbeatInterval: 10 * 1000,
    isReconnect: true,
    reconnectCount: 3,
    reconnectCurrent: 1,
    reconnectTimer: null,
    reconnectInterval: 5 * 1000,

    initWebSocket(revMessage?: ((e: MessageEvent) => void) | null) {
        const domain = sysConfig.API_HOST
        if (!('WebSocket' in window)) {
            message.warning('该浏览器不支持WebSocket');
            return null;
        }
    
        const token = getToken();
        if (!token) {
            return null;
        }
    
        const wsUrl = (window.location.protocol === 'http:' ? 'ws://' : 'wss://') + `${domain}/ws/msg/`;
        lyWebSocket.websocket = new WebSocket(wsUrl, ['JWTLYADMIN', getJWTAuthorization()]);
    
        lyWebSocket.websocket.onmessage = (e: MessageEvent) => {
            if (revMessage) {
                revMessage(e);
            }
        };
    
        lyWebSocket.websocket.onclose = (_e: CloseEvent) => {
            lyWebSocket.socketOpen = false;
            useLywebsocket().setWebSocketState(lyWebSocket.socketOpen);
    
            if (lyWebSocket.isReconnect) {
                lyWebSocket.reconnectTimer = setTimeout(() => {
                    if (lyWebSocket.reconnectCurrent > lyWebSocket.reconnectCount) {
                        if (lyWebSocket.reconnectTimer) {
                            clearTimeout(lyWebSocket.reconnectTimer);
                        }
                        lyWebSocket.isReconnect = false;
                        lyWebSocket.socketOpen = false;
                        useLywebsocket().setWebSocketState(lyWebSocket.socketOpen);
                        return;
                    }
    
                    lyWebSocket.reconnectCurrent++;
                    lyWebSocket.reconnectWebSocket(revMessage);
                }, lyWebSocket.reconnectInterval);
            }
        };
    
        lyWebSocket.websocket.onopen = () => {
            lyWebSocket.socketOpen = true;
            useLywebsocket().setWebSocketState(lyWebSocket.socketOpen);
            lyWebSocket.isReconnect = true;
            lyWebSocket.startHeartbeat();
        };
    
        lyWebSocket.websocket.onerror = (_e: Event) => {
        };
    },
    startHeartbeat() {
        if (lyWebSocket.hearbeatTimer) {
            clearInterval(lyWebSocket.hearbeatTimer);
        }
    
        lyWebSocket.hearbeatTimer = setInterval(() => {
            const data = {
                time: new Date().getTime()
            };
            lyWebSocket.sendWebSocketMessage(data);
        }, lyWebSocket.hearbeatInterval);
    },
    sendWebSocketMessage(data: unknown, callback: (() => void) | null = null) {
        if (lyWebSocket.websocket && lyWebSocket.websocket.readyState === WebSocket.OPEN) {
            lyWebSocket.websocket.send(JSON.stringify(data));
            callback && callback();
        } else {
            if (lyWebSocket.hearbeatTimer) {
                clearInterval(lyWebSocket.hearbeatTimer);
            }
            lyWebSocket.socketOpen = false;
            useLywebsocket().setWebSocketState(lyWebSocket.socketOpen);
        }
    },
    closeWebSocket() {
        lyWebSocket.isReconnect = false;
        lyWebSocket.websocket && lyWebSocket.websocket.close();
        lyWebSocket.websocket = null;
        lyWebSocket.socketOpen = false;
        useLywebsocket().setWebSocketState(lyWebSocket.socketOpen);
    },
    reconnectWebSocket(revMessage?: ((e: MessageEvent) => void) | null) {
        if (lyWebSocket.websocket && !lyWebSocket.isReconnect) {
            lyWebSocket.closeWebSocket();
        }
        lyWebSocket.initWebSocket(revMessage || null);
    }
};

export default lyWebSocket;
