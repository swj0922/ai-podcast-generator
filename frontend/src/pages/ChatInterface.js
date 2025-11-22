import React, { useState, useEffect, useRef, useCallback } from 'react';
import { 
  Card, 
  Input, 
  Button, 
  List, 
  Avatar, 
  Typography, 
  Space, 
  Tag,
  message,
  Spin,
  Row,
  Col,
  Pagination,
  Popconfirm,
  Checkbox
} from 'antd';
import { 
  SendOutlined, 
  RobotOutlined, 
  UserOutlined,
  AudioOutlined,
  FileTextOutlined,
  HistoryOutlined,
  DownloadOutlined,
  DeleteOutlined,
  ReloadOutlined
} from '@ant-design/icons';
import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_BASE || (window.location.port === '3000' ? 'http://localhost:5000' : '');
const apiUrl = (path) => (API_BASE ? `${API_BASE}${path}` : path);

const { TextArea } = Input;
const { Text } = Typography;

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

  // 滚动到消息底部
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  // 获取聊天历史（添加防抖保护）
  const fetchChatHistoryRef = useRef(false);
  const fetchChatHistory = useCallback(async (page, pageSize) => {
    // 防止并发调用
    if (fetchChatHistoryRef.current) {
      console.log('获取聊天历史请求正在进行中，跳过重复调用');
      return;
    }
    
    fetchChatHistoryRef.current = true;
    setHistoryLoading(true);
    try {
      // 如果没有提供参数，使用当前状态值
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
      // 从音频路径中提取文件名
      const filename = audioPath.split('\\').pop().split('/').pop();
      
      // 创建下载链接
      const response = await axios.get(apiUrl(`/api/download-audio`), {
        params: { path: audioPath },
        responseType: 'blob'
      });
      
      // 创建下载链接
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
    try { if (streamRef.current && streamRef.current.close) { streamRef.current.close(); } } catch (_) {}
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
      setMessages(prev => [...prev, { key: aiKey, type: 'ai', content: '', timestamp: new Date().toLocaleTimeString() }]);
      
      // 构建URL，包含chat_id（如果存在）
      let url = apiUrl(`/api/chat/stream?message=${encodeURIComponent(currentInput)}`);
      if (currentChatId) {
        url += `&chat_id=${currentChatId}`;
      }
      console.log('Connecting to EventSource:', url);

      let accumulatedContent = '';
      let receivedFirstToken = false;
      const es = new EventSource(url);
      streamRef.current = es;

      es.onopen = () => {
        console.log('SSE connection opened');
      };

      es.onmessage = (e) => {
        try {
          const data = JSON.parse(e.data);
          if (data.type === 'token') {
            if (!receivedFirstToken) {
              receivedFirstToken = true;
              setLoading(false);
            }
            accumulatedContent += data.text;
            setMessages(prev => prev.map(m => m.key === aiKey ? { ...m, content: accumulatedContent } : m));
            setTimeout(scrollToBottom, 0);
          } else if (data.type === 'status') {
            if (!receivedFirstToken && data.text === '连接已建立，正在处理您的请求...') {
              return;
            }
            accumulatedContent += '\n[' + data.text + ']';
            setMessages(prev => prev.map(m => m.key === aiKey ? { ...m, content: accumulatedContent } : m));
            setTimeout(scrollToBottom, 0);
          } else if (data.type === 'result') {
            setMessages(prev => prev.map(m => m.key === aiKey ? { ...m, audioInfo: { audio: data.audio, script: data.script } } : m));
            setLoading(false);
          } else if (data.type === 'tool_done') {
            console.log('工具调用完成');
          } else if (data.type === 'chat_id') {
            // 收到chat_id，更新当前对话ID
            if (data.chat_id) {
              setCurrentChatId(data.chat_id);
              // 不在这里刷新，等done事件时再刷新
            }
          } else if (data.type === 'done') {
            setLoading(false);
            es.close();
            streamRef.current = null;
            // 只在done事件时刷新一次历史记录列表（添加延迟和防抖）
            setTimeout(() => {
              if (!fetchChatHistoryRef.current) {
                fetchChatHistory();
              }
            }, 500);
          } else if (data.type === 'error') {
            setLoading(false);
            message.error('发送消息失败: ' + (data.error || '未知错误'));
            es.close();
            streamRef.current = null;
          }
        } catch (err) {
          console.error('解析SSE数据失败:', err, 'raw data:', e.data);
        }
      };

      es.onerror = (err) => {
        console.error('SSE connection error:', err);
        setLoading(false);
        try { es.close(); } catch (_) {}
        streamRef.current = null;
        message.error('流连接错误');
      };
    } catch (error) {
      setLoading(false);
      console.error('发送消息失败:', error);
      message.error('发送消息失败: ' + (error.message || '未知错误'));
      streamRef.current = null;
    }
  };

  // 加载聊天历史
  const loadChatHistory = async (historyId) => {
    setLoading(true);
    try {
      const response = await axios.get(apiUrl(`/api/chat/history/${historyId}`));
      // 格式化消息，添加key字段
      const formattedMessages = response.data.messages.map((msg, idx) => ({
        ...msg,
        key: idx
      }));
      setMessages(formattedMessages);
      setCurrentChatId(parseInt(historyId));
      setLoading(false);
      message.success('已加载聊天历史');
    } catch (error) {
      console.error('加载聊天历史失败:', error);
      message.error('加载聊天历史失败');
      setLoading(false);
    }
  };

  // 删除聊天记录
  const deleteChatHistory = async (chatId, e) => {
    e.stopPropagation(); // 阻止触发列表项的点击事件
    try {
      await axios.delete(apiUrl(`/api/chat/history/${chatId}`));
      message.success('删除成功');
      // 如果删除的是当前对话，清空消息
      if (currentChatId === parseInt(chatId)) {
        setMessages([]);
        setCurrentChatId(null);
      }
      // 刷新历史记录列表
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
      // 如果删除的包含当前对话，清空消息
      if (currentChatId && selectedChatIds.includes(currentChatId.toString())) {
        setMessages([]);
        setCurrentChatId(null);
      }
      // 刷新历史记录列表
      fetchChatHistory();
    } catch (error) {
      console.error('批量删除失败:', error);
      message.error('批量删除失败');
    }
  };

  // 开始新对话
  const startNewChat = () => {
    setMessages([]);
    setCurrentChatId(null);
    const welcomeMessage = {
      key: 0,
      type: 'ai',
      content: '您好！我是播客制作系统的AI助手。聊天界面已使用通用对话，直接输入您的问题或需求即可。',
      timestamp: new Date().toLocaleTimeString(),
    };
    setMessages([welcomeMessage]);
  };

  



  // 初始化
  useEffect(() => {
    fetchChatHistory();
    
    // 添加欢迎消息
    const welcomeMessage = {
      key: 0,
      type: 'ai',
      content: '您好！我是播客制作系统的AI助手。聊天界面已使用通用对话，直接输入您的问题或需求即可。',
      timestamp: new Date().toLocaleTimeString(),
    };
    setMessages([welcomeMessage]);
  }, [fetchChatHistory]);

  // 滚动到底部
  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        if (streamRef.current.close) {
          // EventSource实例
          streamRef.current.close();
        } else if (streamRef.current.abort) {
          // AbortController实例
          try { streamRef.current.abort(); } catch (_) {}
        }
        streamRef.current = null;
      }
    };
  }, []);

  return (
    <div style={{ height: 'calc(100vh - 112px)' }}>
      <Row gutter={16} style={{ height: '100%' }}>
        <Col span={6}>
          <Card 
            title={
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span>聊天历史</span>
                <Space>
                  <Button 
                    type="text" 
                    size="small" 
                    icon={<ReloadOutlined />}
                    onClick={() => fetchChatHistory()}
                    title="刷新"
                  />
                  {selectedChatIds.length > 0 && (
                    <Popconfirm
                      title={`确定要删除选中的 ${selectedChatIds.length} 条记录吗？`}
                      onConfirm={deleteSelectedChats}
                      okText="确定"
                      cancelText="取消"
                    >
                      <Button 
                        type="text" 
                        size="small" 
                        danger
                        icon={<DeleteOutlined />}
                        title="删除选中"
                      />
                    </Popconfirm>
                  )}
                </Space>
              </div>
            }
            style={{ height: '100%', display: 'flex', flexDirection: 'column' }}
            bodyStyle={{ flex: 1, display: 'flex', flexDirection: 'column', padding: 0 }}
          >
            <div style={{ padding: '8px', borderBottom: '1px solid #f0f0f0' }}>
              <Button 
                type="primary" 
                block 
                onClick={startNewChat}
                style={{ marginBottom: '8px' }}
              >
                新建对话
              </Button>
            </div>
            <div style={{ flex: 1, overflowY: 'auto' }}>
              <Spin spinning={historyLoading}>
                <List
                  size="small"
                  dataSource={chatHistory}
                  renderItem={item => (
                    <List.Item 
                      style={{ 
                        cursor: 'pointer',
                        backgroundColor: currentChatId === parseInt(item.id) ? '#e6f7ff' : 'transparent'
                      }}
                      onClick={() => loadChatHistory(item.id)}
                      actions={[
                        <Popconfirm
                          title="确定要删除这条记录吗？"
                          onConfirm={(e) => deleteChatHistory(item.id, e)}
                          onClick={(e) => e.stopPropagation()}
                          okText="确定"
                          cancelText="取消"
                        >
                          <Button 
                            type="text" 
                            size="small" 
                            danger
                            icon={<DeleteOutlined />}
                            onClick={(e) => e.stopPropagation()}
                          />
                        </Popconfirm>
                      ]}
                    >
                      <div style={{ width: '100%', display: 'flex', alignItems: 'center' }}>
                        <Checkbox
                          checked={selectedChatIds.includes(item.id)}
                          onChange={(e) => {
                            e.stopPropagation();
                            if (e.target.checked) {
                              setSelectedChatIds([...selectedChatIds, item.id]);
                            } else {
                              setSelectedChatIds(selectedChatIds.filter(id => id !== item.id));
                            }
                          }}
                          onClick={(e) => e.stopPropagation()}
                        />
                        <List.Item.Meta
                          style={{ marginLeft: '8px', flex: 1 }}
                          avatar={<Avatar icon={<HistoryOutlined />} size="small" />}
                          title={<Text ellipsis>{item.title}</Text>}
                          description={
                            <div>
                              <div>{item.date}</div>
                              <Tag color={item.type === 'science' ? 'blue' : item.type === 'bedtime' ? 'purple' : item.type === 'jokes' ? 'orange' : 'default'}>
                                {item.type === 'science' ? '科普' : item.type === 'bedtime' ? '睡前故事' : item.type === 'jokes' ? '笑话' : '通用'}
                              </Tag>
                            </div>
                          }
                        />
                      </div>
                    </List.Item>
                  )}
                />
              </Spin>
            </div>
            {historyTotal > 0 && (
              <div style={{ padding: '8px', borderTop: '1px solid #f0f0f0' }}>
                <Pagination
                  size="small"
                  current={historyPage}
                  total={historyTotal}
                  pageSize={historyPageSize}
                  showSizeChanger
                  showQuickJumper
                  showTotal={(total) => `共 ${total} 条`}
                  onChange={(page, pageSize) => {
                    setHistoryPage(page);
                    setHistoryPageSize(pageSize);
                    fetchChatHistory(page, pageSize);
                  }}
                  onShowSizeChange={(current, size) => {
                    setHistoryPage(1);
                    setHistoryPageSize(size);
                    fetchChatHistory(1, size);
                  }}
                />
              </div>
            )}
          </Card>
        </Col>
        
        <Col span={18}>
          <Card 
            title={
              <Space>
                <RobotOutlined />
                <span>AI助手</span>
                <Tag>通用</Tag>
              </Space>
            }
            style={{ height: '100%', display: 'flex', flexDirection: 'column' }}
            bodyStyle={{ flex: 1, display: 'flex', flexDirection: 'column', padding: 0 }}
          >
            <div style={{ flex: 1, overflowY: 'auto', padding: '16px' }}>
              <List
                itemLayout="horizontal"
                dataSource={messages}
                renderItem={item => (
                  <List.Item style={{ justifyContent: item.type === 'user' ? 'flex-end' : 'flex-start', padding: '8px 0' }}>
                    <List.Item.Meta
                      avatar={
                        <Avatar 
                          icon={item.type === 'user' ? <UserOutlined /> : <RobotOutlined />} 
                          style={{ backgroundColor: item.type === 'user' ? '#1890ff' : '#52c41a' }}
                        />
                      }
                      description={
                        <div style={{ 
                          maxWidth: '70%', 
                          padding: '10px 15px', 
                          borderRadius: '18px',
                          backgroundColor: item.type === 'user' ? '#1890ff' : '#f0f0f0',
                          color: item.type === 'user' ? 'white' : 'black',
                        }}>
                          <div style={{ whiteSpace: 'pre-wrap' }}>{item.content}</div>
                          {item.audioInfo && item.audioInfo.audio && (
                            <div style={{ marginTop: '10px', padding: '10px', backgroundColor: 'rgba(0,0,0,0.05)', borderRadius: '8px' }}>
                              <div style={{ marginBottom: '8px', fontSize: '14px', fontWeight: 'bold' }}>
                                <AudioOutlined /> 已生成播客音频
                              </div>
                              <audio 
                                controls 
                                style={{ width: '100%', marginBottom: '8px' }}
                                src={apiUrl(`/api/stream-audio?path=${encodeURIComponent(item.audioInfo.audio)}`)}
                              >
                                您的浏览器不支持音频播放
                              </audio>
                              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                                <Button 
                                  type="primary" 
                                  size="small" 
                                  icon={<DownloadOutlined />}
                                  onClick={() => downloadAudio(item.audioInfo.audio)}
                                >
                                  下载音频
                                </Button>
                                <Button 
                                  size="small" 
                                  icon={<FileTextOutlined />}
                                  onClick={() => {
                                    window.open(`/api/view-script?path=${encodeURIComponent(item.audioInfo.script)}`, '_blank');
                                  }}
                                >
                                  查看脚本
                                </Button>
                              </div>
                            </div>
                          )}
                          <div style={{ fontSize: '12px', marginTop: '5px', opacity: 0.7 }}>
                            {item.timestamp}
                          </div>
                        </div>
                      }
                    />
                  </List.Item>
                )}
              />
              <div ref={messagesEndRef} />
              {loading && (
                <div style={{ textAlign: 'center', padding: '10px' }}>
                  <Spin size="small" /> AI正在思考...
                </div>
              )}
            </div>
            <div style={{ padding: '16px', borderTop: '1px solid #f0f0f0' }}>
              <div style={{ display: 'flex', gap: '8px' }}>
                <TextArea
                  value={inputValue}
                  onChange={e => setInputValue(e.target.value)}
                  placeholder="输入您的问题或需求..."
                  autoSize={{ minRows: 2, maxRows: 6 }}
                  onPressEnter={(e) => {
                    if (!e.shiftKey) {
                      e.preventDefault();
                      sendMessage();
                    }
                  }}
                  disabled={loading}
                />
                <Button 
                  type="primary" 
                  icon={<SendOutlined />}
                  onClick={sendMessage}
                  loading={loading}
                  style={{ alignSelf: 'flex-end' }}
                >
                  发送
                </Button>
              </div>
              <div style={{ marginTop: '8px', fontSize: '12px', color: '#999' }}>
                按 Enter 发送，Shift + Enter 换行
              </div>
            </div>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default ChatInterface;