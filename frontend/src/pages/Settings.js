import React, { useState, useEffect } from 'react';
import { 
  Card, 
  Form, 
  Input, 
  Button, 
  Switch, 
  Select, 
  InputNumber, 
  message, 
  Tabs, 
  Divider,
  Space,
  Upload,
  Row,
  Col,
  Typography
} from 'antd';
import { 
  SaveOutlined, 
  DatabaseOutlined, 
  RobotOutlined,
  AudioOutlined,
  SettingOutlined,
  UploadOutlined,
  CloudUploadOutlined
} from '@ant-design/icons';
import axios from 'axios';

const { Option } = Select;
const { TextArea } = Input;
const { TabPane } = Tabs;
const { Title, Text } = Typography;

const Settings = () => {
  const [loading, setLoading] = useState(false);
  const [dbForm] = Form.useForm();
  const [aiForm] = Form.useForm();
  const [audioForm] = Form.useForm();
  const [systemForm] = Form.useForm();

  // 获取设置
  const fetchSettings = async () => {
    setLoading(true);
    try {
      // 这里应该调用实际的API
      // const response = await axios.get('/api/settings');
      
      // 模拟设置数据
      setTimeout(() => {
        const settings = {
          database: {
            host: 'localhost',
            port: 3306,
            username: 'root',
            password: '',
            database: 'podcast_db',
          },
          ai: {
            apiKey: 'sk-xxxxxxxxxxxxxxxxxxxx',
            model: 'gpt-3.5-turbo',
            temperature: 0.7,
            maxTokens: 1000,
            provider: 'openai',
          },
          audio: {
            voiceProvider: 'azure',
            voiceId: 'zh-CN-XiaoxiaoNeural',
            speed: 1.0,
            pitch: 0,
            volume: 1.0,
            outputFormat: 'mp3',
          },
          system: {
            autoSave: true,
            theme: 'light',
            language: 'zh-CN',
            logLevel: 'info',
            maxFileSize: 100,
          }
        };
        
        dbForm.setFieldsValue(settings.database);
        aiForm.setFieldsValue(settings.ai);
        audioForm.setFieldsValue(settings.audio);
        systemForm.setFieldsValue(settings.system);
        setLoading(false);
      }, 800);
    } catch (error) {
      message.error('获取设置失败');
      setLoading(false);
    }
  };

  // 保存数据库设置
  const saveDatabaseSettings = async (values) => {
    setLoading(true);
    try {
      // 这里应该调用实际的API
      // await axios.post('/api/settings/database', values);
      
      // 模拟保存
      setTimeout(() => {
        message.success('数据库设置保存成功');
        setLoading(false);
      }, 1000);
    } catch (error) {
      message.error('数据库设置保存失败');
      setLoading(false);
    }
  };

  // 保存AI设置
  const saveAISettings = async (values) => {
    setLoading(true);
    try {
      // 这里应该调用实际的API
      // await axios.post('/api/settings/ai', values);
      
      // 模拟保存
      setTimeout(() => {
        message.success('AI设置保存成功');
        setLoading(false);
      }, 1000);
    } catch (error) {
      message.error('AI设置保存失败');
      setLoading(false);
    }
  };

  // 保存音频设置
  const saveAudioSettings = async (values) => {
    setLoading(true);
    try {
      // 这里应该调用实际的API
      // await axios.post('/api/settings/audio', values);
      
      // 模拟保存
      setTimeout(() => {
        message.success('音频设置保存成功');
        setLoading(false);
      }, 1000);
    } catch (error) {
      message.error('音频设置保存失败');
      setLoading(false);
    }
  };

  // 保存系统设置
  const saveSystemSettings = async (values) => {
    setLoading(true);
    try {
      // 这里应该调用实际的API
      // await axios.post('/api/settings/system', values);
      
      // 模拟保存
      setTimeout(() => {
        message.success('系统设置保存成功');
        setLoading(false);
      }, 1000);
    } catch (error) {
      message.error('系统设置保存失败');
      setLoading(false);
    }
  };

  // 测试数据库连接
  const testDatabaseConnection = async () => {
    setLoading(true);
    try {
      // 这里应该调用实际的API
      // const response = await axios.post('/api/settings/test-database');
      
      // 模拟测试
      setTimeout(() => {
        message.success('数据库连接测试成功');
        setLoading(false);
      }, 1500);
    } catch (error) {
      message.error('数据库连接测试失败');
      setLoading(false);
    }
  };

  // 测试AI连接
  const testAIConnection = async () => {
    setLoading(true);
    try {
      // 这里应该调用实际的API
      // const response = await axios.post('/api/settings/test-ai');
      
      // 模拟测试
      setTimeout(() => {
        message.success('AI服务连接测试成功');
        setLoading(false);
      }, 1500);
    } catch (error) {
      message.error('AI服务连接测试失败');
      setLoading(false);
    }
  };

  // 导入设置
  const importSettings = (file) => {
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const settings = JSON.parse(e.target.result);
        
        if (settings.database) dbForm.setFieldsValue(settings.database);
        if (settings.ai) aiForm.setFieldsValue(settings.ai);
        if (settings.audio) audioForm.setFieldsValue(settings.audio);
        if (settings.system) systemForm.setFieldsValue(settings.system);
        
        message.success('设置导入成功');
      } catch (error) {
        message.error('设置文件格式错误');
      }
    };
    reader.readAsText(file);
    return false; // 阻止默认上传行为
  };

  // 导出设置
  const exportSettings = () => {
    const settings = {
      database: dbForm.getFieldsValue(),
      ai: aiForm.getFieldsValue(),
      audio: audioForm.getFieldsValue(),
      system: systemForm.getFieldsValue(),
    };
    
    const dataStr = JSON.stringify(settings, null, 2);
    const dataUri = 'data:application/json;charset=utf-8,'+ encodeURIComponent(dataStr);
    
    const exportFileDefaultName = 'podcast-settings.json';
    
    const linkElement = document.createElement('a');
    linkElement.setAttribute('href', dataUri);
    linkElement.setAttribute('download', exportFileDefaultName);
    linkElement.click();
    
    message.success('设置导出成功');
  };

  // 初始化
  useEffect(() => {
    fetchSettings();
  }, []);

  return (
    <div>
      <Card 
        title="系统设置" 
        extra={
          <Space>
            <Upload
              accept=".json"
              showUploadList={false}
              beforeUpload={importSettings}
            >
              <Button icon={<UploadOutlined />}>导入设置</Button>
            </Upload>
            <Button icon={<CloudUploadOutlined />} onClick={exportSettings}>
              导出设置
            </Button>
          </Space>
        }
      >
        <Tabs defaultActiveKey="1">
          <TabPane tab={<span><DatabaseOutlined />数据库设置</span>} key="1">
            <Form
              form={dbForm}
              layout="vertical"
              onFinish={saveDatabaseSettings}
            >
              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="host"
                    label="主机地址"
                    rules={[{ required: true, message: '请输入数据库主机地址' }]}
                  >
                    <Input placeholder="localhost" />
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="port"
                    label="端口"
                    rules={[{ required: true, message: '请输入数据库端口' }]}
                  >
                    <InputNumber min={1} max={65535} style={{ width: '100%' }} placeholder="3306" />
                  </Form.Item>
                </Col>
              </Row>
              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="username"
                    label="用户名"
                    rules={[{ required: true, message: '请输入数据库用户名' }]}
                  >
                    <Input placeholder="root" />
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="password"
                    label="密码"
                  >
                    <Input.Password placeholder="请输入密码" />
                  </Form.Item>
                </Col>
              </Row>
              <Row gutter={16}>
                <Col span={24}>
                  <Form.Item
                    name="database"
                    label="数据库名称"
                    rules={[{ required: true, message: '请输入数据库名称' }]}
                  >
                    <Input placeholder="podcast_db" />
                  </Form.Item>
                </Col>
              </Row>
              <Divider />
              <Row>
                <Col span={24}>
                  <Form.Item>
                    <Space>
                      <Button type="primary" htmlType="submit" icon={<SaveOutlined />} loading={loading}>
                        保存设置
                      </Button>
                      <Button onClick={testDatabaseConnection} loading={loading}>
                        测试连接
                      </Button>
                    </Space>
                  </Form.Item>
                </Col>
              </Row>
            </Form>
          </TabPane>
          <TabPane tab={<span><RobotOutlined />AI设置</span>} key="2">
            <Form
              form={aiForm}
              layout="vertical"
              onFinish={saveAISettings}
            >
              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="provider"
                    label="AI提供商"
                    rules={[{ required: true, message: '请选择AI提供商' }]}
                  >
                    <Select placeholder="请选择AI提供商">
                      <Option value="openai">OpenAI</Option>
                      <Option value="azure">Azure OpenAI</Option>
                      <Option value="baidu">百度文心</Option>
                      <Option value="ali">阿里通义千问</Option>
                    </Select>
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="model"
                    label="模型"
                    rules={[{ required: true, message: '请选择AI模型' }]}
                  >
                    <Select placeholder="请选择AI模型">
                      <Option value="gpt-3.5-turbo">GPT-3.5 Turbo</Option>
                      <Option value="gpt-4">GPT-4</Option>
                      <Option value="text-davinci-003">Text Davinci 003</Option>
                    </Select>
                  </Form.Item>
                </Col>
              </Row>
              <Row gutter={16}>
                <Col span={24}>
                  <Form.Item
                    name="apiKey"
                    label="API密钥"
                    rules={[{ required: true, message: '请输入API密钥' }]}
                  >
                    <TextArea rows={2} placeholder="请输入API密钥" />
                  </Form.Item>
                </Col>
              </Row>
              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="temperature"
                    label="创造性"
                    rules={[{ type: 'number', min: 0, max: 1, message: '创造性值应在0-1之间' }]}
                  >
                    <InputNumber min={0} max={1} step={0.1} style={{ width: '100%' }} placeholder="0.7" />
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="maxTokens"
                    label="最大令牌数"
                    rules={[{ type: 'number', min: 100, max: 4000, message: '最大令牌数应在100-4000之间' }]}
                  >
                    <InputNumber min={100} max={4000} style={{ width: '100%' }} placeholder="1000" />
                  </Form.Item>
                </Col>
              </Row>
              <Divider />
              <Row>
                <Col span={24}>
                  <Form.Item>
                    <Space>
                      <Button type="primary" htmlType="submit" icon={<SaveOutlined />} loading={loading}>
                        保存设置
                      </Button>
                      <Button onClick={testAIConnection} loading={loading}>
                        测试连接
                      </Button>
                    </Space>
                  </Form.Item>
                </Col>
              </Row>
            </Form>
          </TabPane>
          <TabPane tab={<span><AudioOutlined />音频设置</span>} key="3">
            <Form
              form={audioForm}
              layout="vertical"
              onFinish={saveAudioSettings}
            >
              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="voiceProvider"
                    label="语音提供商"
                    rules={[{ required: true, message: '请选择语音提供商' }]}
                  >
                    <Select placeholder="请选择语音提供商">
                      <Option value="azure">Azure Speech</Option>
                      <Option value="baidu">百度语音</Option>
                      <Option value="ali">阿里语音</Option>
                      <Option value="tencent">腾讯语音</Option>
                    </Select>
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="voiceId"
                    label="语音ID"
                    rules={[{ required: true, message: '请选择语音' }]}
                  >
                    <Select placeholder="请选择语音">
                      <Option value="zh-CN-XiaoxiaoNeural">晓晓(女)</Option>
                      <Option value="zh-CN-YunxiNeural">云希(男)</Option>
                      <Option value="zh-CN-YunyangNeural">云扬(男)</Option>
                      <Option value="zh-CN-XiaoyiNeural">晓伊(女)</Option>
                    </Select>
                  </Form.Item>
                </Col>
              </Row>
              <Row gutter={16}>
                <Col span={8}>
                  <Form.Item
                    name="speed"
                    label="语速"
                    rules={[{ type: 'number', min: 0.5, max: 2, message: '语速应在0.5-2之间' }]}
                  >
                    <InputNumber min={0.5} max={2} step={0.1} style={{ width: '100%' }} placeholder="1.0" />
                  </Form.Item>
                </Col>
                <Col span={8}>
                  <Form.Item
                    name="pitch"
                    label="音调"
                    rules={[{ type: 'number', min: -10, max: 10, message: '音调应在-10到10之间' }]}
                  >
                    <InputNumber min={-10} max={10} style={{ width: '100%' }} placeholder="0" />
                  </Form.Item>
                </Col>
                <Col span={8}>
                  <Form.Item
                    name="volume"
                    label="音量"
                    rules={[{ type: 'number', min: 0.1, max: 1, message: '音量应在0.1-1之间' }]}
                  >
                    <InputNumber min={0.1} max={1} step={0.1} style={{ width: '100%' }} placeholder="1.0" />
                  </Form.Item>
                </Col>
              </Row>
              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="outputFormat"
                    label="输出格式"
                    rules={[{ required: true, message: '请选择输出格式' }]}
                  >
                    <Select placeholder="请选择输出格式">
                      <Option value="mp3">MP3</Option>
                      <Option value="wav">WAV</Option>
                      <Option value="ogg">OGG</Option>
                    </Select>
                  </Form.Item>
                </Col>
              </Row>
              <Divider />
              <Row>
                <Col span={24}>
                  <Form.Item>
                    <Button type="primary" htmlType="submit" icon={<SaveOutlined />} loading={loading}>
                      保存设置
                    </Button>
                  </Form.Item>
                </Col>
              </Row>
            </Form>
          </TabPane>
          <TabPane tab={<span><SettingOutlined />系统设置</span>} key="4">
            <Form
              form={systemForm}
              layout="vertical"
              onFinish={saveSystemSettings}
            >
              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="autoSave"
                    label="自动保存"
                    valuePropName="checked"
                  >
                    <Switch />
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="theme"
                    label="主题"
                    rules={[{ required: true, message: '请选择主题' }]}
                  >
                    <Select placeholder="请选择主题">
                      <Option value="light">浅色</Option>
                      <Option value="dark">深色</Option>
                    </Select>
                  </Form.Item>
                </Col>
              </Row>
              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="language"
                    label="语言"
                    rules={[{ required: true, message: '请选择语言' }]}
                  >
                    <Select placeholder="请选择语言">
                      <Option value="zh-CN">简体中文</Option>
                      <Option value="en-US">English</Option>
                    </Select>
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="logLevel"
                    label="日志级别"
                    rules={[{ required: true, message: '请选择日志级别' }]}
                  >
                    <Select placeholder="请选择日志级别">
                      <Option value="debug">调试</Option>
                      <Option value="info">信息</Option>
                      <Option value="warning">警告</Option>
                      <Option value="error">错误</Option>
                    </Select>
                  </Form.Item>
                </Col>
              </Row>
              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="maxFileSize"
                    label="最大文件大小(MB)"
                    rules={[{ type: 'number', min: 1, max: 1000, message: '文件大小应在1-1000MB之间' }]}
                  >
                    <InputNumber min={1} max={1000} style={{ width: '100%' }} placeholder="100" />
                  </Form.Item>
                </Col>
              </Row>
              <Divider />
              <Row>
                <Col span={24}>
                  <Form.Item>
                    <Button type="primary" htmlType="submit" icon={<SaveOutlined />} loading={loading}>
                      保存设置
                    </Button>
                  </Form.Item>
                </Col>
              </Row>
            </Form>
          </TabPane>
        </Tabs>
      </Card>
    </div>
  );
};

export default Settings;