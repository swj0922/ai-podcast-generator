import React, { useState, useEffect } from 'react';
import { 
  Card, 
  Form, 
  Input, 
  Button, 
  Select, 
  InputNumber, 
  message, 
  Tabs, 
  Divider,
  Space,
  Row,
  Col,
  
} from 'antd';
import { 
  SaveOutlined, 
  DatabaseOutlined, 
  RobotOutlined,
  AudioOutlined,
  
} from '@ant-design/icons';
import axios from 'axios';

const { Option } = Select;
const { TextArea } = Input;
const { TabPane } = Tabs;


const Settings = () => {
  const [loading, setLoading] = useState(false);
  const [dbForm] = Form.useForm();
  const [aiForm] = Form.useForm();
  const [audioForm] = Form.useForm();
  const [selectedProvider, setSelectedProvider] = useState('qwen');

  // 保存数据库设置
  const saveDatabaseSettings = async (values) => {
    setLoading(true);
    try {
      await axios.post('/api/settings/database', values);
      message.success('数据库设置保存成功');
      setLoading(false);
    } catch (error) {
      message.error('数据库设置保存失败');
      setLoading(false);
    }
  };

  // 保存AI设置
  const saveAISettings = async (values) => {
    setLoading(true);
    try {
      // 转换字段名以匹配后端API
      const payload = {
        provider: values.provider,
        model: values.model,
        api_key: values.apiKey || '',
        tavily_api_key: values.tavilyApiKey || '',
        temperature: values.temperature || 0.7,
        max_tokens: values.maxTokens || 10000,
        top_p: values.topP !== undefined ? values.topP : 1,
        frequency_penalty: values.frequencyPenalty !== undefined ? values.frequencyPenalty : 0
      };
      await axios.post('/api/settings/ai', payload);
      message.success('AI设置保存成功');
      setLoading(false);
    } catch (error) {
      message.error('AI设置保存失败: ' + (error.response?.data?.detail || error.message));
      setLoading(false);
    }
  };

  // 保存音频设置
  const saveAudioSettings = async (values) => {
    setLoading(true);
    try {
      // 转换字段名以匹配后端API
      const payload = {
        tts_model: values.ttsModel || 'qwen-tts-flash',
        male_voice: values.maleVoice || 'Ethan',
        female_voice: values.femaleVoice || 'Cherry',
        default_voice: values.defaultVoice || 'Cherry',
        dashscope_api_key: values.dashscopeApiKey || ''
      };
      await axios.post('/api/settings/audio', payload);
      message.success('音频设置保存成功');
      setLoading(false);
    } catch (error) {
      message.error('音频设置保存失败: ' + (error.response?.data?.detail || error.message));
      setLoading(false);
    }
  };

  // 测试数据库连接
  const testDatabaseConnection = async () => {
    setLoading(true);
    try {
      const values = dbForm.getFieldsValue();
      const payload = {
        host: values.host,
        port: values.port,
        user: values.username,
        password: values.password,
        database: values.database,
      };
      const response = await axios.post('/api/database/connect', payload);
      if (response.data?.connected) {
        message.success('数据库连接测试成功');
      } else {
        message.warning('数据库连接测试未确认');
      }
      setLoading(false);
    } catch (error) {
      message.error('数据库连接测试失败');
      setLoading(false);
    }
  };

  // 测试AI连接
  const testAIConnection = async () => {
    setLoading(true);
    try {
      const response = await axios.post('/api/settings/test-ai');
      if (response.data?.success) {
        message.success(response.data.message || 'AI服务连接测试成功');
      } else {
        message.warning(response.data.message || 'AI服务连接测试未通过');
      }
      setLoading(false);
    } catch (error) {
      message.error('AI服务连接测试失败: ' + (error.response?.data?.detail || error.message));
      setLoading(false);
    }
  };

  

  // 初始化
  useEffect(() => {
    const fetchSettings = async () => {
      setLoading(true);
      try {
        const response = await axios.get('/api/settings');
        const settings = response.data || {};
        
        // 设置数据库配置
        const db = settings.database || {
          host: 'localhost',
          port: 3306,
          username: 'root',
          password: '',
          database: '',
        };
        dbForm.setFieldsValue(db);
        
        // 设置AI配置
        const ai = settings.ai || {
          provider: 'qwen',
          model: 'qwen3-max',
          api_key: '',
          temperature: 0.7,
          max_tokens: 30000,
          base_url: ''
        };
        setSelectedProvider(ai.provider); // 更新选中的提供商状态
        aiForm.setFieldsValue({
          provider: ai.provider,
          model: ai.model,
          apiKey: ai.api_key,
          tavilyApiKey: ai.tavily_api_key,
          temperature: ai.temperature,
          maxTokens: ai.max_tokens,
          topP: ai.top_p !== undefined ? ai.top_p : 1,
          frequencyPenalty: ai.frequency_penalty !== undefined ? ai.frequency_penalty : 0
        });
        
        // 设置音频配置
        const audio = settings.audio || {
          tts_model: 'qwen-tts-flash',
          male_voice: 'Ethan',
          female_voice: 'Cherry',
          default_voice: 'Cherry',
          dashscope_api_key: ''
        };
        audioForm.setFieldsValue({
          ttsModel: audio.tts_model,
          maleVoice: audio.male_voice,
          femaleVoice: audio.female_voice,
          defaultVoice: audio.default_voice,
          dashscopeApiKey: audio.dashscope_api_key
        });
        
        setLoading(false);
      } catch (error) {
        message.error('获取设置失败: ' + (error.response?.data?.detail || error.message));
        setLoading(false);
      }
    };

    fetchSettings();
  }, [dbForm, aiForm, audioForm]);

  return (
    <div>
      <Card 
        title="系统设置" 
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
                    <Select 
                      placeholder="请选择AI提供商"
                      onChange={(value) => {
                        // 当提供商改变时，清空模型选择并更新状态
                        setSelectedProvider(value);
                        aiForm.setFieldsValue({ model: undefined });
                      }}
                    >
                      <Option value="gemini">Gemini</Option>
                      <Option value="qwen">Qwen</Option>
                      <Option value="doubao">Doubao</Option>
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
                      {selectedProvider === 'gemini' ? (
                        <>
                          <Option value="gemini-2.5-flash">Gemini 2.5 Flash</Option>
                          <Option value="gemini-2.5-pro">Gemini 2.5 Pro</Option>
                        </>
                      ) : selectedProvider === 'qwen' ? (
                        <>
                          <Option value="qwen3-max">Qwen3 Max</Option>
                          <Option value="qwen3-max-preview">Qwen3 Max Preview</Option>
                          <Option value="qwen-plus">Qwen Plus</Option>
                          <Option value="qwen-flash">Qwen Flash</Option>
                        </>
                      ) : selectedProvider === 'doubao' ? (
                        <>
                          <Option value="doubao-seed-1-6-251015">Doubao Seed 1.6 (251015)</Option>
                          <Option value="doubao-seed-1-6-flash-250828">Doubao Seed 1.6 Flash (250828)</Option>
                          <Option value="doubao-seed-1-6-thinking-250715">Doubao Seed 1.6 Thinking (250715)</Option>
                        </>
                      ) : (
                        <Option value="" disabled>请先选择AI提供商</Option>
                      )}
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
                <Col span={24}>
                  <Form.Item
                    name="tavilyApiKey"
                    label="Tavily API密钥（用于新闻搜索）"
                  >
                    <TextArea rows={2} placeholder="用于新闻搜索，请填写 Tavily API Key" />
                  </Form.Item>
                </Col>
              </Row>
              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="temperature"
                    label="创造性（Temperature）"
                    rules={[{ type: 'number', min: 0, max: 1, message: '创造性值应在0-1之间' }]}
                  >
                    <InputNumber min={0} max={1} step={0.1} style={{ width: '100%' }} placeholder="0.7" />
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="maxTokens"
                    label="最大令牌数"
                    rules={[{ type: 'number', min: 100, max: 8000, message: '最大令牌数应在100-8000之间' }]}
                  >
                    <InputNumber min={100} max={8000} style={{ width: '100%' }} placeholder="1000" />
                  </Form.Item>
                </Col>
              </Row>
              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="topP"
                    label="采样（Top P）"
                    rules={[{ type: 'number', min: 0, max: 1, message: 'Top P应在0-1之间' }]}
                  >
                    <InputNumber min={0} max={1} step={0.1} style={{ width: '100%' }} placeholder="1.0" />
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="frequencyPenalty"
                    label="重复惩罚（Frequency Penalty）"
                    rules={[{ type: 'number', min: -2, max: 2, message: '应在-2到2之间' }]}
                  >
                    <InputNumber min={-2} max={2} step={0.1} style={{ width: '100%' }} placeholder="0" />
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
                    name="ttsModel"
                    label="TTS模型"
                    rules={[{ required: true, message: '请选择TTS模型' }]}
                  >
                    <Select placeholder="请选择TTS模型">
                      <Option value="qwen3-tts">Qwen3 TTS（标准版）</Option>
                      <Option value="qwen3-tts-flash">Qwen3 TTS Flash（快速版）</Option>
                    </Select>
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="defaultVoice"
                    label="默认音色"
                    rules={[{ required: true, message: '请选择默认音色' }]}
                    tooltip="单一音色播客使用的默认音色"
                  >
                    <Select placeholder="请选择默认音色" disabled>
                      <Option value="Cherry">Cherry（女声）</Option>
                      <Option value="Ethan">Ethan（男声）</Option>
                      <Option value="Nofish">Nofish（女声）</Option>
                      <Option value="Jennifer">Jennifer（女声）</Option>
                      <Option value="Ryan">Ryan（男声）</Option>
                    </Select>
                  </Form.Item>
                </Col>
              </Row>
              <Row gutter={16}>
                <Col span={24}>
                  <Form.Item
                    name="dashscopeApiKey"
                    label="DashScope API密钥（用于语音合成）"
                  >
                    <TextArea rows={2} placeholder="如使用Qwen TTS合成语音，请在此填写DashScope密钥" />
                  </Form.Item>
                </Col>
              </Row>
              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item
                    name="femaleVoice"
                    label="女生音色"
                    rules={[{ required: true, message: '请选择女生音色' }]}
                    tooltip="对话式播客中女生角色使用的音色"
                  >
                    <Select placeholder="请选择女生音色" disabled>
                      <Option value="Cherry">Cherry</Option>
                      <Option value="Nofish">Nofish</Option>
                      <Option value="Jennifer">Jennifer</Option>
                    </Select>
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item
                    name="maleVoice"
                    label="男生音色"
                    rules={[{ required: true, message: '请选择男生音色' }]}
                    tooltip="对话式播客中男生角色使用的音色"
                  >
                    <Select placeholder="请选择男生音色" disabled>
                      <Option value="Ethan">Ethan</Option>
                      <Option value="Ryan">Ryan</Option>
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
        </Tabs>
      </Card>
    </div>
  );
};

export default Settings;
