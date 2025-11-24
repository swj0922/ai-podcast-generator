import React, { useState, useEffect, useCallback } from 'react';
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
  Upload,
  Row,
  Col,
  
} from 'antd';
import { 
  SaveOutlined, 
  DatabaseOutlined, 
  RobotOutlined,
  AudioOutlined,
  UploadOutlined,
  CloudUploadOutlined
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
        temperature: values.temperature || 0.7,
        max_tokens: values.maxTokens || 1000,
        base_url: values.baseUrl || ''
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
        speed: values.speed || 1.0,
        pitch: values.pitch || 0,
        volume: values.volume || 1.0,
        output_format: values.outputFormat || 'mp3'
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

  // 导入设置
  const importSettings = (file) => {
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const settings = JSON.parse(e.target.result);
        
        if (settings.database) dbForm.setFieldsValue(settings.database);
        if (settings.ai) aiForm.setFieldsValue(settings.ai);
        if (settings.audio) audioForm.setFieldsValue(settings.audio);
        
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
          max_tokens: 1000,
          base_url: ''
        };
        setSelectedProvider(ai.provider); // 更新选中的提供商状态
        aiForm.setFieldsValue({
          provider: ai.provider,
          model: ai.model,
          apiKey: ai.api_key,
          temperature: ai.temperature,
          maxTokens: ai.max_tokens,
          baseUrl: ai.base_url
        });
        
        // 设置音频配置
        const audio = settings.audio || {
          tts_model: 'qwen-tts-flash',
          male_voice: 'Ethan',
          female_voice: 'Cherry',
          default_voice: 'Cherry',
          speed: 1.0,
          pitch: 0,
          volume: 1.0,
          output_format: 'mp3'
        };
        audioForm.setFieldsValue({
          ttsModel: audio.tts_model,
          maleVoice: audio.male_voice,
          femaleVoice: audio.female_voice,
          defaultVoice: audio.default_voice,
          speed: audio.speed,
          pitch: audio.pitch,
          volume: audio.volume,
          outputFormat: audio.output_format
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
                <Col span={12}>
                  <Form.Item
                    name="baseUrl"
                    label="API基础URL（可选）"
                  >
                    <Input placeholder="例如: https://api.openai.com/v1" />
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
                    <Select placeholder="请选择默认音色">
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
                <Col span={12}>
                  <Form.Item
                    name="femaleVoice"
                    label="女生音色"
                    rules={[{ required: true, message: '请选择女生音色' }]}
                    tooltip="对话式播客中女生角色使用的音色"
                  >
                    <Select placeholder="请选择女生音色">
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
                    <Select placeholder="请选择男生音色">
                      <Option value="Ethan">Ethan</Option>
                      <Option value="Ryan">Ryan</Option>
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
        </Tabs>
      </Card>
    </div>
  );
};

export default Settings;