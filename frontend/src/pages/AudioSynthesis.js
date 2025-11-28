import React, { useState } from 'react';
import { Card, Form, Input, Select, Button, Space, Typography, message } from 'antd';
import { SoundOutlined, DownloadOutlined } from '@ant-design/icons';
import axios from 'axios';

const { TextArea } = Input;
const { Title } = Typography;
const { Option } = Select;

const API_BASE = process.env.REACT_APP_API_BASE || (window.location.port === '3000' ? 'http://localhost:5000' : '');
const apiUrl = (path) => (API_BASE ? `${API_BASE}${path}` : path);

const AudioSynthesis = () => {
  const [loading, setLoading] = useState(false);
  const [audioPath, setAudioPath] = useState(null);
  const [voiceName, setVoiceName] = useState(null);

  const onFinish = async (values) => {
    const payload = {
      text: values.text || '',
      type: values.type || 'general',
      voice_name: values.voice_name || undefined,
    };
    if (!payload.text.trim()) {
      message.warning('请输入要合成的文本');
      return;
    }
    setLoading(true);
    setAudioPath(null);
    try {
      const res = await axios.post('/api/audio/synthesize', payload);
      if (res.data && res.data.success) {
        setAudioPath(res.data.audio_path);
        setVoiceName(res.data.voice_name || payload.voice_name || null);
        message.success('音频合成成功');
      } else {
        message.error('音频合成失败');
      }
    } catch (e) {
      message.error(e.response?.data?.detail || e.message || '音频合成失败');
    } finally {
      setLoading(false);
    }
  };

  const downloadAudio = () => {
    if (!audioPath) return;
    const link = document.createElement('a');
    link.href = apiUrl(`/api/download-audio?path=${encodeURIComponent(audioPath)}`);
    link.download = '';
    link.click();
  };

  return (
    <div style={{ padding: 24 }}>
      <Card
        title={(
          <Space>
            <SoundOutlined style={{ color: '#722ed1' }} />
            <Title level={4} style={{ margin: 0 }}>音频合成</Title>
          </Space>
        )}
      >
        <Form layout="vertical" onFinish={onFinish}>
          <Form.Item name="text" label="合成内容" rules={[{ required: true, message: '请输入要合成的文本' }]}> 
            <TextArea rows={8} placeholder="在此输入要转换为语音的文本" allowClear />
          </Form.Item>
          <Space size="large" style={{ width: '100%' }}>
            <Form.Item name="type" label="播客类型" initialValue="general" style={{ flex: 1 }}>
              <Select>
                <Option value="general">新闻</Option>
                <Option value="science">科普</Option>
                <Option value="jokes">笑话</Option>
                <Option value="bedtime">故事</Option>
              </Select>
            </Form.Item>
            <Form.Item name="voice_name" label="音色" style={{ flex: 1 }}>
              <Select allowClear placeholder="自动选择">
                <Option value="Cherry">Cherry</Option>
                <Option value="Ethan">Ethan</Option>
                <Option value="Nofish">Nofish</Option>
                <Option value="Jennifer">Jennifer</Option>
                <Option value="Ryan">Ryan</Option>
              </Select>
            </Form.Item>
          </Space>
          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>开始合成</Button>
              <Button htmlType="reset" disabled={loading}>清空</Button>
            </Space>
          </Form.Item>
        </Form>

        {audioPath && (
          <div style={{ marginTop: 16 }}>
            <audio
              controls
              style={{ width: '100%', height: 36 }}
              src={apiUrl(`/api/stream-audio?path=${encodeURIComponent(audioPath)}`)}
            />
            <Space style={{ marginTop: 8 }}>
              <Button type="primary" ghost icon={<DownloadOutlined />} onClick={downloadAudio}>下载音频</Button>
              {voiceName && <span>音色：{voiceName}</span>}
            </Space>
          </div>
        )}
      </Card>
    </div>
  );
};

export default AudioSynthesis;
