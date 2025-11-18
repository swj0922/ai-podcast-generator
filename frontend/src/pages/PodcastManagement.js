import React, { useState, useEffect } from 'react';
import { 
  Card, 
  Table, 
  Button, 
  Input, 
  Select, 
  Space, 
  Modal, 
  Form, 
  message, 
  Upload,
  Tag,
  Progress,
  Row,
  Col,
  Tabs,
  List,
  Avatar,
  Typography,
  Divider,
  Spin
} from 'antd';
import { 
  AudioOutlined, 
  PlusOutlined, 
  PlayCircleOutlined,
  PauseCircleOutlined,
  DeleteOutlined,
  DownloadOutlined,
  UploadOutlined,
  EditOutlined,
  EyeOutlined,
  SoundOutlined,
  FileTextOutlined,
  RobotOutlined
} from '@ant-design/icons';
import axios from 'axios';

const { Option } = Select;
const { TextArea } = Input;
const { TabPane } = Tabs;
const { Title, Paragraph, Text } = Typography;

const PodcastManagement = () => {
  const [loading, setLoading] = useState(false);
  const [podcasts, setPodcasts] = useState([]);
  const [audioFiles, setAudioFiles] = useState([]);
  const [selectedPodcast, setSelectedPodcast] = useState(null);
  const [modalVisible, setModalVisible] = useState(false);
  const [uploadModalVisible, setUploadModalVisible] = useState(false);
  const [previewModalVisible, setPreviewModalVisible] = useState(false);
  const [podcastContent, setPodcastContent] = useState('');
  const [form] = Form.useForm();
  const [uploadForm] = Form.useForm();
  const [activeTab, setActiveTab] = useState('1');
  const [generating, setGenerating] = useState(false);
  const [generationProgress, setGenerationProgress] = useState(0);
  const [chatMessages, setChatMessages] = useState([]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);

  // 获取播客列表
  const fetchPodcasts = async () => {
    setLoading(true);
    try {
      const response = await axios.get('/api/podcasts');
      setPodcasts(response.data.podcasts);
    } catch (error) {
      console.error('获取播客列表失败:', error);
      message.error('获取播客列表失败');
    } finally {
      setLoading(false);
    }
  };

  // 获取音频文件列表
  const fetchAudioFiles = async () => {
    setLoading(true);
    try {
      // 这里应该调用实际的API
      // const response = await axios.get('/api/audio-files');
      
      // 模拟数据
      setTimeout(() => {
        const mockAudioFiles = [
          {
            key: '1',
            id: 1,
            filename: 'podcast_001.mp3',
            size: '15.2 MB',
            duration: '15:30',
            created_at: '2023-11-15 14:30:00',
            podcast_id: 1,
            podcast_title: '科技前沿：AI的未来发展',
          },
          {
            key: '2',
            id: 2,
            filename: 'podcast_003.mp3',
            size: '8.7 MB',
            duration: '08:45',
            created_at: '2023-11-14 10:20:00',
            podcast_id: 3,
            podcast_title: '幽默一刻：程序员笑话集锦',
          },
        ];
        setAudioFiles(mockAudioFiles);
        setLoading(false);
      }, 800);
    } catch (error) {
      message.error('获取音频文件列表失败');
      setLoading(false);
    }
  };

  // 创建新播客
  const createPodcast = async (values) => {
    setLoading(true);
    try {
      // 这里应该调用实际的API
      // const response = await axios.post('/api/podcasts', values);
      
      // 模拟创建
      setTimeout(() => {
        message.success('播客创建成功');
        setModalVisible(false);
        form.resetFields();
        fetchPodcasts();
        setLoading(false);
      }, 1000);
    } catch (error) {
      message.error('播客创建失败');
      setLoading(false);
    }
  };

  // 删除播客
  const deletePodcast = async (id) => {
    setLoading(true);
    try {
      await axios.delete(`/api/podcasts/${id}`);
      message.success('播客删除成功');
      fetchPodcasts();
      setLoading(false);
    } catch (error) {
      message.error('播客删除失败');
      setLoading(false);
    }
  };

  // 生成播客
  const generatePodcast = async (values) => {
    setGenerating(true);
    setGenerationProgress(0);
    
    try {
      const response = await axios.post('/api/podcasts/generate', values);
      message.success('播客生成任务已提交，请稍后查看');
      setGenerating(false);
      setUploadModalVisible(false);
      uploadForm.resetFields();
      fetchPodcasts();
    } catch (error) {
      message.error('播客生成失败');
      setGenerating(false);
    }
  };

  // 发送聊天消息
  const sendMessage = async () => {
    if (!chatInput.trim()) return;
    
    const newMessage = {
      key: Date.now(),
      type: 'user',
      content: chatInput,
      timestamp: new Date().toLocaleTimeString(),
    };
    
    setChatMessages(prev => [...prev, newMessage]);
    const currentInput = chatInput;
    setChatInput('');
    setChatLoading(true);
    
    try {
      const response = await axios.post('/api/chat', { 
        message: currentInput,
        type: 'general'
      });
      
      const aiReply = {
        key: Date.now() + 1,
        type: 'ai',
        content: response.data.response,
        timestamp: new Date(response.data.timestamp).toLocaleTimeString(),
      };
      
      setChatMessages(prev => [...prev, aiReply]);
      setChatLoading(false);
    } catch (error) {
      console.error('发送消息到AI助手失败:', error);
      message.error('发送消息到AI助手失败');
      
      // 添加错误消息
      const errorMessage = {
        key: Date.now() + 1,
        type: 'ai',
        content: '抱歉，处理您的请求时出现了错误。请稍后再试。',
        timestamp: new Date().toLocaleTimeString(),
      };
      setChatMessages(prev => [...prev, errorMessage]);
      setChatLoading(false);
    }
  };

  // 查看播客内容
  const viewPodcastContent = async (id) => {
    setLoading(true);
    try {
      // 这里应该调用实际的API
      // const response = await axios.get(`/api/podcasts/${id}/content`);
      
      // 模拟内容
      setTimeout(() => {
        setPodcastContent(`
# 科技前沿：AI的未来发展

## 引言
人工智能（AI）是当今科技领域最热门的话题之一。从智能手机中的语音助手到自动驾驶汽车，AI技术正在改变我们的生活方式。

## AI的发展历程
1. **早期阶段（1950s-1970s）**：图灵测试的提出，早期AI研究的开始
2. **专家系统时代（1980s）**：基于规则的系统在特定领域表现出色
3. **机器学习兴起（1990s-2000s）**：统计学习方法开始广泛应用
4. **深度学习革命（2010s至今）**：神经网络技术的突破性进展

## AI的未来趋势
- **更强的通用智能**：从专用AI向通用AI发展
- **人机协作**：AI与人类专家的协同工作
- **伦理与治理**：建立AI发展的伦理框架和监管机制

## 结语
AI技术的发展前景广阔，但也需要我们审慎对待其潜在风险。只有在技术进步与伦理考量的平衡中，AI才能真正造福人类社会。
        `);
        setPreviewModalVisible(true);
        setLoading(false);
      }, 800);
    } catch (error) {
      message.error('获取播客内容失败');
      setLoading(false);
    }
  };

  // 播客表格列定义
  const podcastColumns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 60,
    },
    {
      title: '标题',
      dataIndex: 'title',
      key: 'title',
      ellipsis: true,
    },
    {
      title: '类型',
      dataIndex: 'type',
      key: 'type',
      render: (type) => {
        const color = type === '科普' ? 'blue' : type === '睡前故事' ? 'purple' : 'orange';
        return <Tag color={color}>{type}</Tag>;
      },
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status) => {
        const color = status === '已完成' ? 'green' : status === '处理中' ? 'blue' : 'default';
        return <Tag color={color}>{status}</Tag>;
      },
    },
    {
      title: '时长',
      dataIndex: 'duration',
      key: 'duration',
      width: 80,
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Space size="middle">
          <Button 
            type="link" 
            icon={<EyeOutlined />} 
            onClick={() => viewPodcastContent(record.id)}
          >
            查看
          </Button>
          <Button 
            type="link" 
            icon={<PlayCircleOutlined />} 
            disabled={!record.audio_file}
          >
            播放
          </Button>
          <Button 
            type="link" 
            icon={<DownloadOutlined />} 
            disabled={!record.audio_file}
          >
            下载
          </Button>
          <Button 
            type="link" 
            danger 
            icon={<DeleteOutlined />} 
            onClick={() => deletePodcast(record.id)}
          >
            删除
          </Button>
        </Space>
      ),
    },
  ];

  // 音频文件表格列定义
  const audioColumns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 60,
    },
    {
      title: '文件名',
      dataIndex: 'filename',
      key: 'filename',
      ellipsis: true,
    },
    {
      title: '大小',
      dataIndex: 'size',
      key: 'size',
      width: 100,
    },
    {
      title: '时长',
      dataIndex: 'duration',
      key: 'duration',
      width: 100,
    },
    {
      title: '播客标题',
      dataIndex: 'podcast_title',
      key: 'podcast_title',
      ellipsis: true,
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Space size="middle">
          <Button 
            type="link" 
            icon={<PlayCircleOutlined />}
          >
            播放
          </Button>
          <Button 
            type="link" 
            icon={<DownloadOutlined />}
          >
            下载
          </Button>
        </Space>
      ),
    },
  ];

  // 初始化数据
  useEffect(() => {
    fetchPodcasts();
    fetchAudioFiles();
  }, []);

  return (
    <div>
      <Tabs activeKey={activeTab} onChange={setActiveTab}>
        <TabPane tab="播客列表" key="1">
          <Card 
            title="播客管理" 
            extra={
              <Space>
                <Button 
                  type="primary" 
                  icon={<PlusOutlined />} 
                  onClick={() => setModalVisible(true)}
                >
                  创建播客
                </Button>
                <Button 
                  icon={<RobotOutlined />} 
                  onClick={() => setUploadModalVisible(true)}
                >
                  AI生成播客
                </Button>
              </Space>
            }
          >
            <Table
              columns={podcastColumns}
              dataSource={podcasts}
              loading={loading}
              pagination={{ pageSize: 10 }}
            />
          </Card>
        </TabPane>

        <TabPane tab="音频文件" key="2">
          <Card title="音频文件管理">
            <Table
              columns={audioColumns}
              dataSource={audioFiles}
              loading={loading}
              pagination={{ pageSize: 10 }}
            />
          </Card>
        </TabPane>

        <TabPane tab="AI助手" key="3">
          <Card title="AI播客助手">
            <div style={{ height: 500, display: 'flex', flexDirection: 'column' }}>
              <div style={{ flex: 1, overflowY: 'auto', padding: '16px', border: '1px solid #f0f0f0', borderRadius: '6px' }}>
                {chatMessages.length === 0 ? (
                  <div style={{ textAlign: 'center', color: '#999', marginTop: '100px' }}>
                    <RobotOutlined style={{ fontSize: '48px', marginBottom: '16px' }} />
                    <p>开始与AI助手对话，帮您生成播客内容</p>
                  </div>
                ) : (
                  <List
                    itemLayout="horizontal"
                    dataSource={chatMessages}
                    renderItem={item => (
                      <List.Item style={{ justifyContent: item.type === 'user' ? 'flex-end' : 'flex-start' }}>
                        <List.Item.Meta
                          avatar={
                            <Avatar 
                              icon={item.type === 'user' ? null : <RobotOutlined />} 
                              style={{ backgroundColor: item.type === 'user' ? '#1890ff' : '#52c41a' }}
                            >
                              {item.type === 'user' ? 'U' : 'AI'}
                            </Avatar>
                          }
                          content={
                            <div style={{ 
                              maxWidth: '70%', 
                              padding: '10px 15px', 
                              borderRadius: '18px',
                              backgroundColor: item.type === 'user' ? '#1890ff' : '#f0f0f0',
                              color: item.type === 'user' ? 'white' : 'black',
                            }}>
                              <div>{item.content}</div>
                              <div style={{ fontSize: '12px', marginTop: '5px', opacity: 0.7 }}>
                                {item.timestamp}
                              </div>
                            </div>
                          }
                        />
                      </List.Item>
                    )}
                  />
                )}
                {chatLoading && (
                  <div style={{ textAlign: 'center', padding: '10px' }}>
                    <Spin size="small" /> AI正在思考...
                  </div>
                )}
              </div>
              <div style={{ marginTop: '16px', display: 'flex' }}>
                <Input.TextArea
                  value={chatInput}
                  onChange={e => setChatInput(e.target.value)}
                  placeholder="输入您的问题或需求..."
                  autoSize={{ minRows: 2, maxRows: 6 }}
                  onPressEnter={(e) => {
                    if (!e.shiftKey) {
                      e.preventDefault();
                      sendMessage();
                    }
                  }}
                />
                <Button 
                  type="primary" 
                  style={{ marginLeft: '8px' }}
                  onClick={sendMessage}
                  loading={chatLoading}
                >
                  发送
                </Button>
              </div>
            </div>
          </Card>
        </TabPane>
      </Tabs>

      {/* 创建播客模态框 */}
      <Modal
        title="创建播客"
        visible={modalVisible}
        onCancel={() => setModalVisible(false)}
        footer={null}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={createPodcast}
        >
          <Form.Item
            name="title"
            label="播客标题"
            rules={[{ required: true, message: '请输入播客标题' }]}
          >
            <Input placeholder="输入播客标题" />
          </Form.Item>
          <Form.Item
            name="type"
            label="播客类型"
            rules={[{ required: true, message: '请选择播客类型' }]}
          >
            <Select placeholder="选择播客类型">
              <Option value="科普">科普</Option>
              <Option value="睡前故事">睡前故事</Option>
              <Option value="笑话">笑话</Option>
            </Select>
          </Form.Item>
          <Form.Item
            name="content"
            label="播客内容"
            rules={[{ required: true, message: '请输入播客内容' }]}
          >
            <TextArea rows={6} placeholder="输入播客内容" />
          </Form.Item>
          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>
                创建
              </Button>
              <Button onClick={() => setModalVisible(false)}>
                取消
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      {/* AI生成播客模态框 */}
      <Modal
        title="AI生成播客"
        visible={uploadModalVisible}
        onCancel={() => setUploadModalVisible(false)}
        footer={null}
        width={600}
      >
        <Form
          form={uploadForm}
          layout="vertical"
          onFinish={generatePodcast}
        >
          <Form.Item
            name="topic"
            label="播客主题"
            rules={[{ required: true, message: '请输入播客主题' }]}
          >
            <Input placeholder="例如：人工智能的发展历程" />
          </Form.Item>
          <Form.Item
            name="type"
            label="播客类型"
            rules={[{ required: true, message: '请选择播客类型' }]}
          >
            <Select placeholder="选择播客类型">
              <Option value="科普">科普</Option>
              <Option value="睡前故事">睡前故事</Option>
              <Option value="笑话">笑话</Option>
            </Select>
          </Form.Item>
          <Form.Item
            name="description"
            label="详细描述"
          >
            <TextArea rows={4} placeholder="描述您希望生成的播客内容和风格" />
          </Form.Item>
          
          {generating && (
            <div style={{ margin: '20px 0' }}>
              <div style={{ marginBottom: 8 }}>正在生成播客，请稍候...</div>
              <Progress percent={generationProgress} status="active" />
            </div>
          )}
          
          <Form.Item>
            <Space>
              <Button 
                type="primary" 
                htmlType="submit" 
                loading={loading || generating}
                disabled={generating}
              >
                生成播客
              </Button>
              <Button onClick={() => setUploadModalVisible(false)} disabled={generating}>
                取消
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      {/* 播客内容预览模态框 */}
      <Modal
        title="播客内容预览"
        visible={previewModalVisible}
        onCancel={() => setPreviewModalVisible(false)}
        footer={[
          <Button key="close" onClick={() => setPreviewModalVisible(false)}>
            关闭
          </Button>,
          <Button key="edit" type="primary" icon={<EditOutlined />}>
            编辑
          </Button>,
        ]}
        width={800}
      >
        <div style={{ maxHeight: '60vh', overflowY: 'auto' }}>
          <pre style={{ whiteSpace: 'pre-wrap', fontFamily: 'inherit' }}>
            {podcastContent}
          </pre>
        </div>
      </Modal>
    </div>
  );
};

export default PodcastManagement;

// 删除音频文件
const deleteAudioFile = async (id) => {
  try {
    await axios.delete(`/api/audio/${id}`);
    message.success('音频文件已删除');
    setAudioFiles(prev => prev.filter(item => item.id !== id));
  } catch (error) {
    console.error('删除音频文件失败:', error);
    message.error('删除音频文件失败');
  }
};