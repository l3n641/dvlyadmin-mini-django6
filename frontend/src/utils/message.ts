import { ElMessage, type MessageOptions, type MessageHandler } from 'element-plus';

let messageDom: MessageHandler | null = null;
const messageTypeList = ['success', 'error', 'warning', 'info'] as const;

type MessageType = typeof messageTypeList[number];

type MessageFn = {
    (options: MessageOptions | string): void;
} & {
    [key in MessageType]: (options: MessageOptions | string) => void;
};

const Message = ((options: MessageOptions | string) => {
    if (messageDom) messageDom.close();
    messageDom = ElMessage(options);
}) as MessageFn;

messageTypeList.forEach((type) => {
    Message[type] = (options: MessageOptions | string) => {
        const opts: MessageOptions = typeof options === 'string' ? { message: options } : options;
        opts.type = type;
        return Message(opts);
    };
});

export const MsgOk = (message: string) => {
    Message.success({
        message: message,
        type: 'success',
        showClose: true,
        duration: 3000,
    });
};

export const MsgWarn = (message: string) => {
    Message.warning({
        message: message,
        type: 'warning',
        showClose: true,
        duration: 3000,
    });
};

export const MsgError = (message: string) => {
    Message.error({
        message: message,
        type: 'error',
        showClose: true,
        duration: 3000,
    });
};

export default Message;
