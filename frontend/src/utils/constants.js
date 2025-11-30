export const API_BASE = process.env.REACT_APP_API_BASE || (window.location.port === '3000' ? 'http://localhost:5000' : '');

export const PODCAST_TYPES = [
    { value: 'news', label: '新闻' },
    { value: 'jokes', label: '笑话' },
    { value: 'bedtime', label: '睡前故事' },
    { value: 'science', label: '科普' }
];

export const STATUS_TYPES = {
    IDLE: 'idle',
    PROCESSING: 'processing',
    WARNING: 'warning',
    SUCCESS: 'success',
    ERROR: 'error'
};

export const UI_TEXT = {
    APP_TITLE: '播客工坊',
    ASSISTANT_NAME: '智能创作助手',
    NEW_CHAT: '新建对话',
    HISTORY: '历史记录',
    NO_HISTORY: '暂无历史记录',
    REFRESH: '刷新',
    DELETE_CONFIRM: '删除此记录？',
    DELETE_BATCH_CONFIRM: (count) => `确定删除 ${count} 条记录？`,
    INPUT_PLACEHOLDER: '输入想要制作的播客主题、风格或内容...',
    SEND: '发送',
    DISCLAIMER: 'AI 可能会产生不准确的信息，请核对重要事实。',
    PODCAST_TYPE: '播客类型',
    USER: 'You',
    AI: 'AI Assistant',
    PODCAST_READY: '播客生成完成',
    DOWNLOAD: '下载',
    SCRIPT: '脚本',
    WELCOME_MESSAGE: '您好！我是播客制作系统的AI助手。请直接输入您的问题或需求。',
    SIMILARITY_DETECTED: '检测到相似内容',
    SIMILARITY_FOUND: (count) => `发现 ${count} 篇与当前内容相似的播客`,
    MOST_SIMILAR: '最相似的内容：',
    TOPIC: '主题：',
    SIMILARITY: '相似度：',
    PREVIEW: '预览：',
    USE_CURRENT: '使用当前内容',
    REGENERATE: '重新生成',
    STATUS: {
        PROCESSING_REQUEST: '正在处理您的请求...',
        GENERATING_SCRIPT: '正在生成播客脚本...',
        DETECTED_SIMILARITY: '检测到相似内容',
        WAITING_CONFIRMATION: '等待用户确认',
        COMPLETED: '生成完成',
        FAILED: '处理失败',
        CONNECTION_ESTABLISHED: '连接已建立，正在处理您的请求...',
        AUDIO_GENERATED: '音频生成完毕',
        CONFIRMED_TEXT_DONE: '已确认，生成文本完成',
        REGENERATED_AND_AUDIO: '已重新生成并生成音频',
        USED_EXISTING_AND_AUDIO: '已使用现有脚本并生成音频',
        CONFIRM_FAILED: '确认处理失败',
        FETCH_HISTORY_FAILED: '获取聊天历史失败',
        DELETE_SUCCESS: '删除成功',
        DELETE_FAILED: '删除失败',
        BATCH_DELETE_FAILED: '批量删除失败',
        DOWNLOAD_SUCCESS: '音频文件下载成功',
        DOWNLOAD_FAILED: '下载音频失败',
        SEND_FAILED: '发送消息失败',
        LOAD_HISTORY_FAILED: '加载聊天历史失败'
    },
    ERROR: {
        REQUEST_FAILED: '请求失败',
        UNAUTHORIZED: '未授权，请重新登录',
        SERVER_ERROR: '服务器错误: ',
        NETWORK_ERROR: '网络错误或请求超时'
    }
};

export const COLORS = {
    USER_AVATAR: '#722ed1',
    AI_AVATAR: '#1890ff',
    PRIMARY: '#1890ff',
    SUCCESS: '#52c41a'
};
