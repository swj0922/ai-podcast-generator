import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Input,
  Button,
  List,
  Avatar,
  Typography,
  Space,
  Tag,
  message,
  Spin,
  Pagination,
  Popconfirm,
  Checkbox,
  Tooltip,
  Empty,
  Modal,
  Select
} from 'antd';
import {
  SendOutlined,
  MessageOutlined,
  UserOutlined,
  FileTextOutlined,
  DownloadOutlined,
  DeleteOutlined,
  ReloadOutlined,
  PlusOutlined,
  SoundOutlined,
  DownOutlined,
  RightOutlined
} from '@ant-design/icons';
import axios from 'axios';

const { TextArea } = Input;
const { Text, Title } = Typography;

const API_BASE = process.env.REACT_APP_API_BASE || (window.location.port === '3000' ? 'http://localhost:5000' : '');
const apiUrl = (path) => (API_BASE ? `${API_BASE}${path}` : path);

const ChatInterface = () => {
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [loading, setLoading] = useState(false);
  const [chatHistory, setChatHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [currentChatId, setCurrentChatId] = useState(null);
  const [selectedChatIds, setSelectedChatIds] = useState([]);
  const [historyPage, setHistoryPage] = useState(1);
  const [historyTotal, setHistoryTotal] = useState(0);
  const [historyPageSize, setHistoryPageSize] = useState(20);
  const messagesEndRef = useRef(null);
  const streamRef = useRef(null);
  const [similarityInfo, setSimilarityInfo] = useState(null);
  const [confirmationVisible, setConfirmationVisible] = useState(false);
  const [confirmationData, setConfirmationData] = useState(null);
  const [confirmationLoading, setConfirmationLoading] = useState(false);
  const aiMsgKeyRef = useRef(null);
  const [selectedType, setSelectedType] = useState('science');
  const [statusText, setStatusText] = useState(null);
  const [statusType, setStatusType] = useState('idle');
  const [expandedEpisodes, setExpandedEpisodes] = useState({});

  useEffect(() => {
    const style = document.createElement('style');
    style.innerHTML = `@keyframes statusBlink { 0% { opacity: 1; } 50% { opacity: 0.2; } 100% { opacity: 1; } }`;
    document.head.appendChild(style);
    return () => { try { document.head.removeChild(style); } catch (_) { } };
  }, []);

  const appendAiStatus = (text) => {
    setStatusText(text);
    const t = (text || '').toLowerCase();
    if (t.includes('失败') || t.includes('错误')) setStatusType('error');
    else if (t.includes('完成') || t.includes('完毕')) setStatusType('success');
    else if (t.includes('等待') || t.includes('确认') || t.includes('相似')) setStatusType('warning');
    else setStatusType('processing');
    setTimeout(scrollToBottom, 0);
  };

  // 滚动到消息底部
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  // Parse episodes from bedtime story content
  const parseEpisodes = (content) => {
    const episodes = [];
    // Match <details> tags with episode content
    const detailsRegex = /<details>\s*<summary>(.*?)<\/summary>\s*([\s\S]*?)<\/details>/g;
    let match;
    let episodeNum = 1;

    while ((match = detailsRegex.exec(content)) !== null) {
      episodes.push({
        number: episodeNum,
        title: match[1].trim(),
        content: match[2].trim()
      });
      episodeNum++;
    }

    return episodes;
  };

  // Toggle episode expansion
  const toggleEpisode = (messageKey, episodeNum) => {
    const key = `${messageKey}-${episodeNum}`;
    setExpandedEpisodes(prev => ({
      ...prev,
      [key]: !prev[key]
    }));
  };

  const handleUserConfirmation = async (regenerate) => {
    if (!confirmationData) return;
    try {
      setConfirmationVisible(false);
      setSimilarityInfo(null);
      setConfirmationLoading(true);
      appendAiStatus(regenerate ? '正在重新生成内容...' : '正在生成音频...');
      const response = await axios.post(apiUrl('/api/podcasts/confirm-generation'), {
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
        appendAiStatus(result.audio_path ? '音频生成完毕' : '已确认，生成文本完成');
        if (regenerate) message.success('已重新生成并生成音频');
        else message.success('已使用现有脚本并生成音频');
      } else {
        setConfirmationLoading(false);
        appendAiStatus('确认处理失败');
        message.error('确认处理失败');
      }
    } catch (error) {
      setConfirmationLoading(false);
      appendAiStatus('确认处理失败');
      message.error('确认处理失败: ' + (error.response?.data?.detail || error.message));
    }
  };

  // 获取聊天历史（添加防抖保护）
  const fetchChatHistoryRef = useRef(false);
  const fetchChatHistory = useCallback(async (page, pageSize) => {
    if (fetchChatHistoryRef.current) return;

    fetchChatHistoryRef.current = true;
    setHistoryLoading(true);
    try {
      const currentPage = page !== undefined ? page : historyPage;
      const currentPageSize = pageSize !== undefined ? pageSize : historyPageSize;

      const response = await axios.get(apiUrl('/api/chat/history'), {
        params: { page: currentPage, page_size: currentPageSize }
      });
      setChatHistory(response.data.history || []);
      setHistoryTotal(response.data.total || 0);
      setHistoryPage(currentPage);
      setHistoryPageSize(currentPageSize);
    } catch (error) {
      console.error('获取聊天历史失败:', error);
      message.error('获取聊天历史失败');
    } finally {
      setHistoryLoading(false);
      fetchChatHistoryRef.current = false;
    }
  }, [historyPage, historyPageSize]);

  // 下载音频文件
  const downloadAudio = async (audioPath) => {
    try {
      const filename = audioPath.split('\\').pop().split('/').pop();
      const response = await axios.get(apiUrl(`/api/download-audio`), {
        params: { path: audioPath },
        responseType: 'blob'
      });

      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', filename);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      message.success('音频文件下载成功');
    } catch (error) {
      console.error('下载音频失败:', error);
      message.error('下载音频失败');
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
      setStatusText('正在处理您的请求...');
      setStatusType('processing');

      let url = apiUrl(`/api/chat/stream?message=${encodeURIComponent(currentInput)}&type=${encodeURIComponent(selectedType)}`);
      // 如果存在当前聊天ID (currentChatId)，将其作为参数添加到URL
      // 这样后端可以将消息关联到特定的聊天会话
      if (currentChatId) {
        url += `&chat_id=${currentChatId}`;
      }

      let accumulatedContent = '';
      let receivedFirstToken = false;
      // 创建一个与服务器的持久连接，可以接收实时数据流
      const es = new EventSource(url);
      streamRef.current = es;

      es.onmessage = (e) => {
        try {
          const data = JSON.parse(e.data);
          if (data.type === 'token') {
            if (!receivedFirstToken) {
              receivedFirstToken = true;
              setLoading(false);
              if (!statusText) { setStatusText('正在生成播客脚本...'); setStatusType('processing'); }
            }
            accumulatedContent += data.text;
            /*  prev 参数代表当前最新的消息列表状态
                对消息列表中的每个消息项执行映射操作
                m 代表当前遍历到的消息对象
                检查当前消息的key是否等于AI消息的key(aiKey)
                确保只有AI消息被更新，其他消息（如用户消息）保持原样  */
            setMessages(prev => prev.map(m => m.key === aiKey ? { ...m, content: accumulatedContent } : m));
            setTimeout(scrollToBottom, 0);  // 将聊天区域滚动到最新消息位置
          } else if (data.type === 'status') {
            if (!receivedFirstToken && data.text === '连接已建立，正在处理您的请求...') return;
            setStatusText(data.text);
            setStatusType('processing');
            setTimeout(scrollToBottom, 0);
          } else if (data.type === 'similarity_warning') {
            setSimilarityInfo(data);
            setStatusText('检测到相似内容');
            setStatusType('warning');
            setLoading(false);
          } else if (data.type === 'awaiting_confirmation') {
            setConfirmationData(data);
            setConfirmationVisible(true);
            setStatusText('等待用户确认');
            setStatusType('warning');
            setLoading(false);
          } else if (data.type === 'result') {
            if (data.needs_confirmation) {
              setLoading(false);
              setStatusText('等待用户确认');
              setStatusType('warning');
            } else {
              setMessages(prev => prev.map(m => m.key === aiKey ? { ...m, audioInfo: { audio: data.audio, script: data.script } } : m));
              setLoading(false);
              setStatusText('生成完成');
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
              if (!fetchChatHistoryRef.current) fetchChatHistory();
            }, 500);
          } else if (data.type === 'error') {
            setLoading(false);
            message.error('发送消息失败: ' + (data.error || '未知错误'));
            es.close();
            streamRef.current = null;
            setStatusText('处理失败');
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
      message.error('发送消息失败: ' + (error.message || '未知错误'));
      streamRef.current = null;
    }
  };

  // 加载聊天历史
  const loadChatHistory = async (historyId) => {
    setLoading(true);
    try {
      const response = await axios.get(apiUrl(`/api/chat/history/${historyId}`));
      const formattedMessages = response.data.messages.map((msg, idx) => ({
        ...msg,
        key: idx
      }));
      setMessages(formattedMessages);
      setCurrentChatId(parseInt(historyId));
      setLoading(false);
    } catch (error) {
      console.error('加载聊天历史失败:', error);
      message.error('加载聊天历史失败');
      setLoading(false);
    }
  };

  // 删除聊天记录
  const deleteChatHistory = async (chatId, e) => {
    e.stopPropagation();
    try {
      await axios.delete(apiUrl(`/api/chat/history/${chatId}`));
      message.success('删除成功');
      if (currentChatId === parseInt(chatId)) {
        setMessages([]);
        setCurrentChatId(null);
      }
      fetchChatHistory();
    } catch (error) {
      console.error('删除聊天历史失败:', error);
      message.error('删除失败');
    }
  };

  // 批量删除聊天记录
  const deleteSelectedChats = async () => {
    if (selectedChatIds.length === 0) {
      message.warning('请选择要删除的记录');
      return;
    }
    try {
      await axios.delete(apiUrl('/api/chat/history'), {
        data: { chat_ids: selectedChatIds }
      });
      message.success(`成功删除 ${selectedChatIds.length} 条记录`);
      setSelectedChatIds([]);
      if (currentChatId && selectedChatIds.includes(currentChatId.toString())) {
        setMessages([]);
        setCurrentChatId(null);
      }
      fetchChatHistory();
    } catch (error) {
      console.error('批量删除失败:', error);
      message.error('批量删除失败');
    }
  };

  const startNewChat = () => {
    setMessages([]);
    setCurrentChatId(null);
    const welcomeMessage = {
      key: 0,
      type: 'ai',
      content: '您好！我是播客制作系统的AI助手。请直接输入您的问题或需求。',
      timestamp: new Date().toLocaleTimeString(),
    };
    setMessages([welcomeMessage]);
  };

  useEffect(() => {
    fetchChatHistory();
    startNewChat();
  }, [fetchChatHistory]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        try { streamRef.current.close(); } catch (_) { }
        streamRef.current = null;
      }
    };
  }, []);

  return (
    <div style={{
      height: 'calc(100vh - 112px)',
      display: 'flex',
      background: '#fff',
      borderRadius: 8,
      overflow: 'hidden',
      boxShadow: '0 1px 2px rgba(0,0,0,0.05)'
    }}>
      {/* 左侧历史记录栏 */}
      <div style={{
        width: 280,
        borderRight: '1px solid #f0f0f0',
        display: 'flex',
        flexDirection: 'column',
        background: '#fafafa'
      }}>
        <div style={{ padding: '16px', borderBottom: '1px solid #f0f0f0' }}>
          <Button
            type="primary"
            block
            icon={<PlusOutlined />}
            onClick={startNewChat}
            style={{ borderRadius: 6, height: 40 }}
          >
            新建对话
          </Button>
        </div>

        <div style={{
          padding: '12px 16px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          fontSize: 12,
          color: '#888'
        }}>
          <span>历史记录</span>
          <Space>
            <Tooltip title="刷新">
              <Button type="text" size="small" icon={<ReloadOutlined />} onClick={() => fetchChatHistory()} />
            </Tooltip>
            {selectedChatIds.length > 0 && (
              <Popconfirm
                title={`确定删除 ${selectedChatIds.length} 条记录？`}
                onConfirm={deleteSelectedChats}
              >
                <Button type="text" danger size="small" icon={<DeleteOutlined />} />
              </Popconfirm>
            )}
          </Space>
        </div>

        <div style={{ flex: 1, overflowY: 'auto' }}>
          <Spin spinning={historyLoading}>
            {chatHistory.length === 0 ? (
              <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="暂无历史记录" />
            ) : (
              <List
                itemLayout="horizontal"
                dataSource={chatHistory}
                split={false}
                renderItem={item => (
                  <div
                    className={`history-item ${currentChatId === parseInt(item.id) ? 'active' : ''}`}
                    onClick={() => loadChatHistory(item.id)}
                    style={{
                      padding: '12px 16px',
                      cursor: 'pointer',
                      background: currentChatId === parseInt(item.id) ? '#e6f7ff' : 'transparent',
                      borderLeft: currentChatId === parseInt(item.id) ? '3px solid #1890ff' : '3px solid transparent',
                      transition: 'all 0.2s',
                      position: 'relative'
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'flex-start' }}>
                      <Checkbox
                        checked={selectedChatIds.includes(item.id)}
                        onChange={(e) => {
                          e.stopPropagation();
                          if (e.target.checked) setSelectedChatIds([...selectedChatIds, item.id]);
                          else setSelectedChatIds(selectedChatIds.filter(id => id !== item.id));
                        }}
                        onClick={e => e.stopPropagation()}
                        style={{ marginTop: 4, marginRight: 8 }}
                      />
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <Text ellipsis strong style={{ display: 'block', marginBottom: 4, fontSize: 14 }}>
                          {item.title || '无标题对话'}
                        </Text>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <Text type="secondary" style={{ fontSize: 12 }}>{item.date}</Text>
                          <Tag bordered={false} style={{ marginRight: 0, fontSize: 10 }}>
                            {item.type === 'science' ? '科普' : item.type === 'bedtime' ? '故事' : item.type === 'jokes' ? '笑话' : '新闻'}
                          </Tag>
                        </div>
                      </div>
                      <div className="delete-btn" style={{ position: 'absolute', right: 8, top: 12, display: 'none' }}>
                        <Popconfirm
                          title="删除此记录？"
                          onConfirm={(e) => deleteChatHistory(item.id, e)}
                        >
                          <Button type="text" size="small" danger icon={<DeleteOutlined />} onClick={e => e.stopPropagation()} />
                        </Popconfirm>
                      </div>
                    </div>
                  </div>
                )}
              />
            )}
          </Spin>
        </div>

        {historyTotal > 0 && (
          <div style={{ padding: '12px', borderTop: '1px solid #f0f0f0', textAlign: 'center' }}>
            <Pagination
              simple
              current={historyPage}
              total={historyTotal}
              pageSize={historyPageSize}
              onChange={(page, size) => {
                setHistoryPage(page);
                setHistoryPageSize(size);
                fetchChatHistory(page, size);
              }}
              size="small"
            />
          </div>
        )}
      </div>

      {/* 右侧聊天区域 */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', position: 'relative', background: '#fff' }}>
        {/* 顶部标题栏 */}
        <div style={{
          height: 60,
          borderBottom: '1px solid #f0f0f0',
          display: 'flex',
          alignItems: 'center',
          padding: '0 24px',
          background: '#fff'
        }}>
          <Title level={5} style={{ margin: 0 }}>
            <Space>
              <MessageOutlined style={{ color: '#1890ff' }} />
              智能创作助手
              <Tag color="blue">beta</Tag>
            </Space>
          </Title>
        </div>

        {/* 消息列表区 */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '24px 24px 0' }}>
          <List
            itemLayout="horizontal"
            dataSource={messages}
            split={false}
            renderItem={item => (
              <List.Item style={{ padding: '8px 0', border: 'none' }}>
                <div style={{
                  width: '100%',
                  display: 'flex',
                  flexDirection: item.type === 'user' ? 'row-reverse' : 'row',
                  gap: 12
                }}>
                  <Avatar
                    icon={item.type === 'user' ? <UserOutlined /> : <MessageOutlined />}
                    style={{
                      backgroundColor: item.type === 'user' ? '#722ed1' : '#1890ff',
                      flexShrink: 0
                    }}
                  />
                  <div style={{ maxWidth: '75%' }}>
                    {/* 昵称 */}
                    <div style={{
                      fontSize: 12,
                      color: '#999',
                      marginBottom: 4,
                      textAlign: item.type === 'user' ? 'right' : 'left'
                    }}>
                      {item.type === 'user' ? 'You' : 'AI Assistant'} <span style={{ margin: '0 4px' }}>•</span> {item.timestamp}
                    </div>
                    {item.type === 'ai' && item.key === aiMsgKeyRef.current && statusText && (
                      (() => {
                        const bg = statusType === 'processing' ? '#e6f4ff' : statusType === 'warning' ? '#fffbe6' : statusType === 'success' ? '#f6ffed' : statusType === 'error' ? '#fff1f0' : '#f5f5f5';
                        const bd = statusType === 'processing' ? '#91caff' : statusType === 'warning' ? '#ffe58f' : statusType === 'success' ? '#b7eb8f' : statusType === 'error' ? '#ffa39e' : '#d9d9d9';
                        const dot = statusType === 'processing' ? '#1890ff' : statusType === 'warning' ? '#faad14' : statusType === 'success' ? '#52c41a' : statusType === 'error' ? '#ff4d4f' : '#8c8c8c';
                        const tx = statusType === 'processing' ? '#0958d9' : statusType === 'warning' ? '#ad6800' : statusType === 'success' ? '#135200' : statusType === 'error' ? '#a8071a' : '#595959';
                        return (
                          <div style={{ display: 'flex', alignItems: 'center', padding: '6px 10px', borderRadius: 6, border: `1px solid ${bd}`, background: bg, marginBottom: 8 }}>
                            <span style={{ width: 8, height: 8, borderRadius: 8, background: dot, marginRight: 8, animation: 'statusBlink 1s linear infinite' }} />
                            <span style={{ fontSize: 12, color: tx }}>{statusText}</span>
                          </div>
                        );
                      })()
                    )}
                    {/* 气泡 */}
                    <div style={{
                      padding: '12px 16px',
                      borderRadius: item.type === 'user' ? '16px 16px 4px 16px' : '16px 16px 16px 4px',
                      backgroundColor: item.type === 'user' ? '#722ed1' : '#f5f5f5',
                      color: item.type === 'user' ? '#fff' : '#333',
                      boxShadow: '0 1px 2px rgba(0,0,0,0.05)',
                      fontSize: 14,
                      lineHeight: 1.6
                    }}>
                      {(() => {
                        // Check if this is a bedtime story with episodes
                        const episodes = parseEpisodes(item.content);
                        if (episodes.length > 0) {
                          // Render collapsible episodes
                          return (
                            <div>
                              {episodes.map((episode) => {
                                const episodeKey = `${item.key}-${episode.number}`;
                                const isExpanded = expandedEpisodes[episodeKey] || false;
                                return (
                                  <div
                                    key={episodeKey}
                                    style={{
                                      marginBottom: 12,
                                      border: '1px solid #e0e0e0',
                                      borderRadius: 8,
                                      overflow: 'hidden',
                                      backgroundColor: '#fff'
                                    }}
                                  >
                                    {/* Episode Header */}
                                    <div
                                      onClick={() => toggleEpisode(item.key, episode.number)}
                                      style={{
                                        padding: '10px 12px',
                                        cursor: 'pointer',
                                        display: 'flex',
                                        alignItems: 'center',
                                        gap: 8,
                                        backgroundColor: '#fafafa',
                                        transition: 'background-color 0.2s',
                                        userSelect: 'none'
                                      }}
                                      onMouseEnter={(e) => e.currentTarget.style.backgroundColor = '#f0f0f0'}
                                      onMouseLeave={(e) => e.currentTarget.style.backgroundColor = '#fafafa'}
                                    >
                                      {isExpanded ? (
                                        <DownOutlined style={{ fontSize: 12, color: '#1890ff' }} />
                                      ) : (
                                        <RightOutlined style={{ fontSize: 12, color: '#666' }} />
                                      )}
                                      <span style={{ fontWeight: 500, color: '#333' }}>
                                        {episode.title}
                                      </span>
                                    </div>
                                    {/* Episode Content */}
                                    {isExpanded && (
                                      <div
                                        style={{
                                          padding: '12px',
                                          whiteSpace: 'pre-wrap',
                                          color: '#333',
                                          lineHeight: 1.8,
                                          borderTop: '1px solid #e0e0e0'
                                        }}
                                      >
                                        {episode.content}
                                      </div>
                                    )}
                                  </div>
                                );
                              })}
                            </div>
                          );
                        } else {
                          // Regular message content
                          return <div style={{ whiteSpace: 'pre-wrap' }}>{item.content}</div>;
                        }
                      })()}
                    </div>

                    {/* 音频附件卡片 */}
                    {item.audioInfo && item.audioInfo.audio && (
                      <div style={{
                        marginTop: 12,
                        padding: 12,
                        background: 'rgba(255,255,255,0.9)',
                        borderRadius: 8,
                        border: '1px solid rgba(0,0,0,0.1)'
                      }}>
                        <div style={{ marginBottom: 8, color: '#333', fontWeight: 500, display: 'flex', alignItems: 'center' }}>
                          <SoundOutlined style={{ marginRight: 6, color: '#52c41a' }} />
                          播客生成完成
                        </div>
                        <audio
                          controls
                          style={{ width: '100%', height: 32, marginBottom: 8 }}
                          src={apiUrl(`/api/stream-audio?path=${encodeURIComponent(item.audioInfo.audio)}`)}
                        />
                        <Space size="small">
                          <Button
                            type="primary"
                            ghost={item.type === 'user'}
                            size="small"
                            icon={<DownloadOutlined />}
                            onClick={() => downloadAudio(item.audioInfo.audio)}
                          >
                            下载
                          </Button>
                          <Button
                            size="small"
                            icon={<FileTextOutlined />}
                            onClick={() => window.open(`/api/view-script?path=${encodeURIComponent(item.audioInfo.script)}`, '_blank')}
                          >
                            脚本
                          </Button>
                        </Space>
                      </div>
                    )}
                  </div>
                </div>
              </List.Item>
            )}
          />
          <div ref={messagesEndRef} />
          {loading && (
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#999', padding: '8px 52px' }}>
              <Spin size="small" />
              <span>AI 正在思考...</span>
            </div>
          )}
        </div>

        <Modal
          open={confirmationVisible}
          onCancel={() => { if (!confirmationLoading) { setConfirmationVisible(false); } }}
          title="检测到相似内容"
          footer={[
            <Button key="use-current" onClick={() => handleUserConfirmation(false)} loading={confirmationLoading}>使用当前内容</Button>,
            <Button key="regenerate" type="primary" onClick={() => handleUserConfirmation(true)} loading={confirmationLoading}>重新生成</Button>
          ]}
        >
          {similarityInfo && (
            <div>
              <div style={{ marginBottom: 8 }}>发现 {similarityInfo.similar_count || 0} 篇与当前内容相似的播客</div>
              {similarityInfo.most_similar && (
                <div style={{ padding: 12, background: '#fafafa', border: '1px solid #eee', borderRadius: 6 }}>
                  <div style={{ marginBottom: 6 }}>最相似的内容：</div>
                  <div>主题：{similarityInfo.most_similar.topic}</div>
                  <div>相似度：{(similarityInfo.most_similar.similarity * 100).toFixed(0)}%</div>
                  <div style={{ marginTop: 6, color: '#666', whiteSpace: 'pre-wrap' }}>预览：{similarityInfo.most_similar.text_preview}</div>
                </div>
              )}
            </div>
          )}
        </Modal>

        {/* 底部输入框 */}
        <div style={{ padding: '24px', background: '#fff', borderTop: '1px solid #f0f0f0' }}>
          <div style={{
            border: '1px solid #d9d9d9',
            borderRadius: 8,
            padding: '4px 4px 4px 12px',
            background: '#fff',
            boxShadow: '0 2px 6px rgba(0,0,0,0.02)',
            transition: 'all 0.3s'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '8px 8px 0 0' }}>
              <Text type="secondary" style={{ fontSize: 12 }}>播客类型</Text>
              <Select
                size="small"
                value={selectedType}
                onChange={setSelectedType}
                options={[
                  { value: 'news', label: '新闻' },
                  { value: 'jokes', label: '笑话' },
                  { value: 'bedtime', label: '睡前故事' },
                  { value: 'science', label: '科普' }
                ]}
                style={{ width: 140 }}
              />
            </div>
            <TextArea
              value={inputValue}  // 将文本区域的值绑定到 inputValue 状态变量
              onChange={e => setInputValue(e.target.value)}  // 当用户输入内容时，更新 inputValue 状态
              placeholder="输入想要制作的播客主题、风格或内容..."
              autoSize={{ minRows: 1, maxRows: 6 }}
              bordered={false}
              onPressEnter={(e) => {
                if (!e.shiftKey) {
                  e.preventDefault();
                  sendMessage();
                }
              }}
              disabled={loading}
              style={{ resize: 'none', marginBottom: 4 }}
            />
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingRight: 4 }}>
              <Text type="secondary" style={{ fontSize: 12 }}>Enter 发送，Shift + Enter 换行</Text>
              <Button
                type="primary"
                icon={<SendOutlined />}
                onClick={sendMessage}
                loading={loading}
                style={{ borderRadius: 6 }}
              >
                发送
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div >
  );
};

export default ChatInterface;
