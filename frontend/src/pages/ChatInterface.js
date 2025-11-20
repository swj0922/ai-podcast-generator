import React, { useState, useEffect, useRef } from 'react';
import { 
  Card, 
  Input, 
  Button, 
  List, 
  Avatar, 
  Typography, 
  Divider, 
  Space, 
  Select,
  Tag,
  message,
  Spin,
  Row,
  Col
} from 'antd';
import { 
  SendOutlined, 
  RobotOutlined, 
  UserOutlined,
  AudioOutlined,
  FileTextOutlined,
  HistoryOutlined,
  DownloadOutlined
} from '@ant-design/icons';
import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_BASE || (window.location.port === '3000' ? 'http://localhost:5000' : '');
const apiUrl = (path) => (API_BASE ? `${API_BASE}${path}` : path);

const { TextArea } = Input;
const { Option } = Select;
const { Text } = Typography;

const ChatInterface = () => {
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [loading, setLoading] = useState(false);
  const [chatType, setChatType] = useState('general');
  const [chatHistory, setChatHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const streamRef = useRef(null);

  // 滚动到消息底部
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  // 获取聊天历史
  const fetchChatHistory = async () => {
    setHistoryLoading(true);
    try {
      const response = await axios.get(apiUrl('/api/chat/history'));
      setChatHistory(response.data.history);
    } catch (error) {
      console.error('获取聊天历史失败:', error);
      message.error('获取聊天历史失败');
    } finally {
      setHistoryLoading(false);
    }
  };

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
      const url = apiUrl(`/api/chat/stream?message=${encodeURIComponent(currentInput)}&type=${encodeURIComponent(chatType)}`);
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
          } else if (data.type === 'done') {
            setLoading(false);
            es.close();
            streamRef.current = null;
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
      setMessages(response.data.messages);
      setLoading(false);
      message.success('已加载聊天历史');
    } catch (error) {
      console.error('加载聊天历史失败:', error);
      message.error('加载聊天历史失败');
      setLoading(false);
    }
  };

  



  // 初始化
  useEffect(() => {
    fetchChatHistory();
    
    // 添加欢迎消息
    const welcomeMessage = {
      key: 0,
      type: 'ai',
      content: '您好！我是播客制作系统的AI助手。我可以帮助您生成各种类型的播客内容，包括科普、睡前故事和笑话。请选择聊天类型，然后告诉我您的需求。',
      timestamp: new Date().toLocaleTimeString(),
    };
    setMessages([welcomeMessage]);
  }, []);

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
          <Card title="聊天历史" style={{ height: '100%' }}>
            <div style={{ marginBottom: 16 }}>
              <Select
                style={{ width: '100%' }}
                placeholder="选择聊天类型"
                value={chatType}
                onChange={setChatType}
              >
                <Option value="general">通用对话</Option>
                <Option value="science">科普内容</Option>
                <Option value="bedtime">睡前故事</Option>
                <Option value="jokes">笑话内容</Option>
              </Select>
            </div>
            <Divider />
            <Spin spinning={historyLoading}>
              <List
                size="small"
                dataSource={chatHistory}
                renderItem={item => (
                  <List.Item 
                    style={{ cursor: 'pointer' }}
                    onClick={() => loadChatHistory(item.id)}
                  >
                    <List.Item.Meta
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
                  </List.Item>
                )}
              />
            </Spin>
          </Card>
        </Col>
        
        <Col span={18}>
          <Card 
            title={
              <Space>
                <RobotOutlined />
                <span>AI助手</span>
                <Tag color={chatType === 'science' ? 'blue' : chatType === 'bedtime' ? 'purple' : chatType === 'jokes' ? 'orange' : 'default'}>
                  {chatType === 'science' ? '科普' : chatType === 'bedtime' ? '睡前故事' : chatType === 'jokes' ? '笑话' : '通用'}
                </Tag>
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