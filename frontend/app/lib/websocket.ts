export function createWebSocket(
    url: string,
    onMessage: (data: any) => void,
    onStatus?: (connected: boolean) => void
) {
    let socket: WebSocket | null = null;
    let reconnectTimeout: NodeJS.Timeout | null = null;
    let manuallyClosed = false;
    const queuedMessages: string[] = [];

    const flushQueue = () => {
        if (!socket || socket.readyState !== WebSocket.OPEN) return;

        while (queuedMessages.length > 0) {
            const message = queuedMessages.shift();
            if (message) {
                socket.send(message);
            }
        }
    };

    const connect = () => {
        socket = new WebSocket(url);

        socket.onopen = () => {
            console.log('WebSocket connected');
            onStatus?.(true);
            flushQueue();
        };

        socket.onmessage = (event) => {
            const data = JSON.parse(event.data);
            onMessage(data);
        };

        socket.onclose = () => {
            onStatus?.(false);
            if (manuallyClosed) return;

            console.warn('WebSocket disconnected. Retrying in 3 seconds.');
            reconnectTimeout = setTimeout(connect, 3000);
        };

        socket.onerror = (err) => {
            console.error('WebSocket error:', err);
            socket?.close();
        };
    };

    connect();

    return {
        send: (msg: any) => {
            const payload = JSON.stringify(msg);
            if (socket?.readyState === WebSocket.OPEN) {
                socket.send(payload);
                return true;
            }

            queuedMessages.push(payload);
            return false;
        },
        close: () => {
            manuallyClosed = true;
            if (reconnectTimeout) {
                clearTimeout(reconnectTimeout);
            }
            socket?.close();
        },
        isConnected: () => socket?.readyState === WebSocket.OPEN,
    };
}
