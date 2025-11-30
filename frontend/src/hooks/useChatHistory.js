import { useState, useCallback, useRef } from 'react';
import { message } from 'antd';
import { chatApi } from '../api/chat';
import { UI_TEXT } from '../utils/constants';

const useChatHistory = (currentChatId, setCurrentChatId, setMessages) => {
    const [chatHistory, setChatHistory] = useState([]);
    const [historyLoading, setHistoryLoading] = useState(false);
    const [historyPage, setHistoryPage] = useState(1);
    const [historyTotal, setHistoryTotal] = useState(0);
    const [historyPageSize, setHistoryPageSize] = useState(20);
    const [selectedChatIds, setSelectedChatIds] = useState([]);

    const fetchChatHistoryRef = useRef(false);

    const fetchChatHistory = useCallback(async (page, pageSize) => {
        if (fetchChatHistoryRef.current) return;

        fetchChatHistoryRef.current = true;
        setHistoryLoading(true);
        try {
            const currentPage = page !== undefined ? page : historyPage;
            const currentPageSize = pageSize !== undefined ? pageSize : historyPageSize;

            const response = await chatApi.getHistory(currentPage, currentPageSize);
            setChatHistory(response.data.history || []);
            setHistoryTotal(response.data.total || 0);
            setHistoryPage(currentPage);
            setHistoryPageSize(currentPageSize);
        } catch (error) {
            console.error(UI_TEXT.STATUS.FETCH_HISTORY_FAILED, error);
            message.error(UI_TEXT.STATUS.FETCH_HISTORY_FAILED);
        } finally {
            setHistoryLoading(false);
            fetchChatHistoryRef.current = false;
        }
    }, [historyPage, historyPageSize]);

    const deleteChatHistory = async (chatId) => {
        try {
            await chatApi.deleteChat(chatId);
            message.success(UI_TEXT.STATUS.DELETE_SUCCESS);
            if (currentChatId === parseInt(chatId)) {
                setMessages([]);
                setCurrentChatId(null);
            }
            fetchChatHistory();
        } catch (error) {
            console.error(UI_TEXT.STATUS.DELETE_FAILED, error);
            message.error(UI_TEXT.STATUS.DELETE_FAILED);
        }
    };

    const deleteSelectedChats = async () => {
        if (selectedChatIds.length === 0) {
            message.warning('请选择要删除的记录');
            return;
        }
        try {
            await chatApi.deleteChats(selectedChatIds);
            message.success(`成功删除 ${selectedChatIds.length} 条记录`);
            setSelectedChatIds([]);
            if (currentChatId && selectedChatIds.includes(currentChatId.toString())) {
                setMessages([]);
                setCurrentChatId(null);
            }
            fetchChatHistory();
        } catch (error) {
            console.error(UI_TEXT.STATUS.BATCH_DELETE_FAILED, error);
            message.error(UI_TEXT.STATUS.BATCH_DELETE_FAILED);
        }
    };

    return {
        chatHistory,
        historyLoading,
        historyPage,
        historyTotal,
        historyPageSize,
        selectedChatIds,
        setSelectedChatIds,
        fetchChatHistory,
        deleteChatHistory,
        deleteSelectedChats,
        setHistoryPage,
        setHistoryPageSize
    };
};

export default useChatHistory;
