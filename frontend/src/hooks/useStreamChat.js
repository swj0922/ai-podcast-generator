import { useState, useRef, useEffect, useCallback } from 'react';
import { message } from 'antd';
import { chatApi } from '../api/chat';
import { UI_TEXT } from '../utils/constants';

const useStreamChat = (fetchChatHistory) => {
    const [messages, setMessages] = useState([]);
    const [inputValue, setInputValue] = useState('');
    const [loading, setLoading] = useState(false);
    const [currentChatId, setCurrentChatId] = useState(null);
    const [selectedType, setSelectedType] = useState('science');

    // Status states
    const [statusText, setStatusText] = useState(null);
    const [statusType, setStatusType] = useState('idle');

    // Confirmation states
    const [similarityInfo, setSimilarityInfo] = useState(null);
    const [confirmationVisible, setConfirmationVisible] = useState(false);
    const [confirmationData, setConfirmationData] = useState(null);
    const [confirmationLoading, setConfirmationLoading] = useState(false);

    const streamRef = useRef(null);
    const aiMsgKeyRef = useRef(null);

    const appendAiStatus = (text) => {
        setStatusText(text);
        const t = (text || '').toLowerCase();
        if (t.includes('失败') || t.includes('错误')) setStatusType('error');
        else if (t.includes('完成') || t.includes('完毕')) setStatusType('success');
        else if (t.includes('等待') || t.includes('确认') || t.includes('相似')) setStatusType('warning');
        else setStatusType('processing');
    };

    const startNewChat = useCallback(() => {
        setMessages([]);
        setCurrentChatId(null);
        const welcomeMessage = {
            key: 0,
            type: 'ai',
            content: UI_TEXT.WELCOME_MESSAGE,
            timestamp: new Date().toLocaleTimeString(),
        };
        setMessages([welcomeMessage]);
    }, []);

    const loadChatHistory = async (historyId) => {
        setLoading(true);
        try {
            const response = await chatApi.getChatDetails(historyId);
            const formattedMessages = response.data.messages.map((msg, idx) => ({
                ...msg,
                key: idx
            }));
            setMessages(formattedMessages);
            setCurrentChatId(parseInt(historyId));
            setLoading(false);
        } catch (error) {
            console.error(UI_TEXT.STATUS.LOAD_HISTORY_FAILED, error);
            message.error(UI_TEXT.STATUS.LOAD_HISTORY_FAILED);
            setLoading(false);
        }
    };

    const sendMessage = async () => {
        if (!inputValue.trim()) return;
        try { if (streamRef.current && streamRef.current.close) { streamRef.current.close(); } } catch (_) { }
        streamRef.current = null;

        const userMessage = {
            key: Date.now(),
            type: 'user',
            content: inputValue,
            timestamp: new Date().toLocaleTimeString(),
        };

        setMessages(prev => [...prev, userMessage]);
        const currentInput = inputValue;
        setInputValue('');
        setLoading(true);

        try {
            const aiKey = Date.now() + 1;
            aiMsgKeyRef.current = aiKey;
            setMessages(prev => [...prev, { key: aiKey, type: 'ai', content: '', timestamp: new Date().toLocaleTimeString() }]);
            setStatusText(UI_TEXT.STATUS.PROCESSING_REQUEST);
            setStatusType('processing');

            const url = chatApi.getStreamUrl(currentInput, selectedType, currentChatId);

            let accumulatedContent = '';
            let receivedFirstToken = false;
            const es = new EventSource(url);
            streamRef.current = es;

            es.onmessage = (e) => {
                try {
                    const data = JSON.parse(e.data);
                    if (data.type === 'token') {
                        if (!receivedFirstToken) {
                            receivedFirstToken = true;
                            setLoading(false);
                            if (!statusText) { setStatusText(UI_TEXT.STATUS.GENERATING_SCRIPT); setStatusType('processing'); }
                        }
                        accumulatedContent += data.text;
                        setMessages(prev => prev.map(m => m.key === aiKey ? { ...m, content: accumulatedContent } : m));
                    } else if (data.type === 'status') {
                        if (!receivedFirstToken && data.text === UI_TEXT.STATUS.CONNECTION_ESTABLISHED) return;
                        setStatusText(data.text);
                        setStatusType('processing');
                    } else if (data.type === 'references') {
                        setMessages(prev => prev.map(m => m.key === aiKey ? { ...m, references: data.data } : m));
                    } else if (data.type === 'similarity_warning') {
                        setSimilarityInfo(data);
                        setStatusText(UI_TEXT.STATUS.DETECTED_SIMILARITY);
                        setStatusType('warning');
                        setLoading(false);
                    } else if (data.type === 'awaiting_confirmation') {
                        setConfirmationData(data);
                        setConfirmationVisible(true);
                        setStatusText(UI_TEXT.STATUS.WAITING_CONFIRMATION);
                        setStatusType('warning');
                        setLoading(false);
                    } else if (data.type === 'result') {
                        if (data.needs_confirmation) {
                            setLoading(false);
                            setStatusText(UI_TEXT.STATUS.WAITING_CONFIRMATION);
                            setStatusType('warning');
                        } else {
                            setMessages(prev => prev.map(m => m.key === aiKey ? { ...m, audioInfo: { audio: data.audio, script: data.script } } : m));
                            setLoading(false);
                            setStatusText(UI_TEXT.STATUS.COMPLETED);
                            setStatusType('success');
                        }
                    } else if (data.type === 'chat_id') {
                        if (data.chat_id) setCurrentChatId(data.chat_id);
                    } else if (data.type === 'done') {
                        setLoading(false);
                        es.close();
                        streamRef.current = null;
                        setTimeout(() => { setStatusText(null); setStatusType('idle'); }, 1200);
                        setTimeout(() => {
                            if (fetchChatHistory) fetchChatHistory();
                        }, 500);
                    } else if (data.type === 'error') {
                        setLoading(false);
                        message.error(UI_TEXT.STATUS.SEND_FAILED + ': ' + (data.error || '未知错误'));
                        es.close();
                        streamRef.current = null;
                        setStatusText(UI_TEXT.STATUS.FAILED);
                        setStatusType('error');
                    }
                } catch (err) {
                    console.error('解析SSE数据失败:', err);
                }
            };

            es.onerror = (err) => {
                setLoading(false);
                try { es.close(); } catch (_) { }
                streamRef.current = null;
            };
        } catch (error) {
            setLoading(false);
            message.error(UI_TEXT.STATUS.SEND_FAILED + ': ' + (error.message || '未知错误'));
            streamRef.current = null;
        }
    };

    const handleUserConfirmation = async (regenerate) => {
        if (!confirmationData) return;
        try {
            setConfirmationVisible(false);
            setSimilarityInfo(null);
            setConfirmationLoading(true);
            appendAiStatus(regenerate ? '正在重新生成内容...' : '正在生成音频...');

            const response = await chatApi.confirmGeneration({
                script_path: confirmationData.script_path,
                regenerate: regenerate,
                topic: confirmationData.topic,
                podcast_type: confirmationData.podcast_type,
                language: confirmationData.language,
                similar_scripts: confirmationData.similar_scripts
            });

            const result = response.data;
            if (result && result.success) {
                setMessages(prev => prev.map(m => m.key === aiMsgKeyRef.current ? { ...m, audioInfo: { audio: result.audio_path, script: result.script_path } } : m));
                setConfirmationData(null);
                setSimilarityInfo(null);
                setConfirmationLoading(false);
                appendAiStatus(result.audio_path ? UI_TEXT.STATUS.AUDIO_GENERATED : UI_TEXT.STATUS.CONFIRMED_TEXT_DONE);
                if (regenerate) message.success(UI_TEXT.STATUS.REGENERATED_AND_AUDIO);
                else message.success(UI_TEXT.STATUS.USED_EXISTING_AND_AUDIO);
            } else {
                setConfirmationLoading(false);
                appendAiStatus(UI_TEXT.STATUS.CONFIRM_FAILED);
                message.error(UI_TEXT.STATUS.CONFIRM_FAILED);
            }
        } catch (error) {
            setConfirmationLoading(false);
            appendAiStatus(UI_TEXT.STATUS.CONFIRM_FAILED);
            message.error(UI_TEXT.STATUS.CONFIRM_FAILED + ': ' + (error.response?.data?.detail || error.message));
        }
    };

    const downloadAudio = async (audioPath) => {
        try {
            const filename = audioPath.split('\\').pop().split('/').pop();
            const response = await chatApi.downloadAudio(audioPath);

            const url = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', filename);
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            window.URL.revokeObjectURL(url);

            message.success(UI_TEXT.STATUS.DOWNLOAD_SUCCESS);
        } catch (error) {
            console.error(UI_TEXT.STATUS.DOWNLOAD_FAILED, error);
            message.error(UI_TEXT.STATUS.DOWNLOAD_FAILED);
        }
    };

    useEffect(() => {
        return () => {
            if (streamRef.current) {
                try { streamRef.current.close(); } catch (_) { }
                streamRef.current = null;
            }
        };
    }, []);

    return {
        messages,
        setMessages,
        inputValue,
        setInputValue,
        loading,
        currentChatId,
        setCurrentChatId,
        selectedType,
        setSelectedType,
        statusText,
        statusType,
        similarityInfo,
        confirmationVisible,
        setConfirmationVisible,
        confirmationLoading,
        startNewChat,
        loadChatHistory,
        sendMessage,
        handleUserConfirmation,
        downloadAudio
    };
};

export default useStreamChat;
