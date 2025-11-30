import request, { apiUrl } from './request';

export const chatApi = {
    // Get chat history list
    getHistory: (page = 1, pageSize = 20) => {
        return request.get('/api/chat/history', {
            params: { page, page_size: pageSize }
        });
    },

    // Get specific chat details
    getChatDetails: (historyId) => {
        return request.get(`/api/chat/history/${historyId}`);
    },

    // Delete specific chat
    deleteChat: (historyId) => {
        return request.delete(`/api/chat/history/${historyId}`);
    },

    // Batch delete chats
    deleteChats: (chatIds) => {
        return request.delete('/api/chat/history', {
            data: { chat_ids: chatIds }
        });
    },

    // Confirm generation
    confirmGeneration: (data) => {
        return request.post('/api/podcasts/confirm-generation', data);
    },

    // Download audio (returns blob)
    downloadAudio: (path) => {
        return request.get('/api/download-audio', {
            params: { path },
            responseType: 'blob'
        });
    },

    // Helper to get stream URL
    getStreamUrl: (message, type, chatId) => {
        let url = apiUrl(`/api/chat/stream?message=${encodeURIComponent(message)}&type=${encodeURIComponent(type)}`);
        if (chatId) {
            url += `&chat_id=${chatId}`;
        }
        return url;
    }
};
