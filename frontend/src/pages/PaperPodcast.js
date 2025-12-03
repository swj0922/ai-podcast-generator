import React, { useState, useRef } from 'react';
import { Card, Upload, Button, Steps, Collapse, Typography, message, Progress } from 'antd';
import { InboxOutlined, DownloadOutlined } from '@ant-design/icons';
import axios from 'axios';

const { Dragger } = Upload;
const { Title } = Typography;
const { Panel } = Collapse;

const PaperPodcast = () => {
    const [currentStep, setCurrentStep] = useState(0);
    const [uploading, setUploading] = useState(false);
    const [generating, setGenerating] = useState(false);
    const [plan, setPlan] = useState([]);
    const [logs, setLogs] = useState([]);
    const [audioUrl, setAudioUrl] = useState(null);
    const [script, setScript] = useState('');

    const eventSourceRef = useRef(null);

    const handleUpload = async (file) => {
        const formData = new FormData();
        formData.append('file', file);
        setUploading(true);

        try {
            const response = await axios.post('http://localhost:5000/api/upload/pdf', formData);
            message.success('上传成功');
            setCurrentStep(1);
            startGeneration(response.data.file_path);
        } catch (error) {
            message.error('上传失败');
            console.error(error);
        } finally {
            setUploading(false);
        }
        return false; // Prevent default upload behavior
    };

    const startGeneration = (pdfPath) => {
        setGenerating(true);
        setLogs([]);
        setPlan([]);
        setScript('');
        setAudioUrl(null);

        const url = `http://localhost:5000/api/podcasts/stream/paper?pdf_path=${encodeURIComponent(pdfPath)}`;
        const eventSource = new EventSource(url);
        eventSourceRef.current = eventSource;

        eventSource.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                if (data.type === 'status') {
                    setLogs(prev => [...prev, data.text]);
                } else if (data.type === 'plan') {
                    setPlan(data.data);
                    setCurrentStep(2);
                } else if (data.type === 'token') {
                    setScript(prev => prev + data.text);
                } else if (data.type === 'audio') {
                    // Construct full URL if it's a path
                    let url = data.url;
                    if (!url.startsWith('http')) {
                        // Assuming backend returns absolute path, we need to convert to download url
                        // Actually backend returns path, we can use /api/stream-audio?path=...
                        url = `http://localhost:5000/api/stream-audio?path=${encodeURIComponent(data.url)}`;
                    }
                    setAudioUrl(url);
                    setCurrentStep(3);
                    setGenerating(false);
                    eventSource.close();
                } else if (data.type === 'error') {
                    message.error(data.text);
                    setGenerating(false);
                    eventSource.close();
                }
            } catch (e) {
                console.error('Parse error', e);
            }
        };

        eventSource.onerror = (err) => {
            console.error('EventSource failed:', err);
            eventSource.close();
            setGenerating(false);
        };
    };

    return (
        <div style={{ padding: 24, maxWidth: 1200, margin: '0 auto' }}>
            <Title level={2}>论文生成播客</Title>

            <Steps current={currentStep} style={{ marginBottom: 40 }}>
                <Steps.Step title="上传论文" description="上传PDF文件" />
                <Steps.Step title="生成大纲" description="AI分析论文结构" />
                <Steps.Step title="生成脚本" description="生成对话脚本" />
                <Steps.Step title="生成音频" description="TTS语音合成" />
            </Steps>

            {currentStep === 0 && (
                <Card title="上传论文">
                    <Dragger
                        accept=".pdf"
                        beforeUpload={handleUpload}
                        showUploadList={false}
                        disabled={uploading}
                    >
                        <p className="ant-upload-drag-icon">
                            <InboxOutlined />
                        </p>
                        <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
                        <p className="ant-upload-hint">支持 PDF 格式</p>
                    </Dragger>
                </Card>
            )}

            {(currentStep >= 1) && (
                <div style={{ display: 'flex', gap: 24 }}>
                    <div style={{ flex: 1 }}>
                        <Card title="生成进度" style={{ marginBottom: 24 }}>
                            {generating && <Progress percent={currentStep * 25} status="active" />}
                            <div style={{ maxHeight: 200, overflowY: 'auto', marginTop: 16, background: '#f5f5f5', padding: 12, borderRadius: 4 }}>
                                {logs.map((log, index) => (
                                    <div key={index} style={{ marginBottom: 4 }}>{log}</div>
                                ))}
                            </div>
                        </Card>

                        {plan.length > 0 && (
                            <Card title="播客大纲" style={{ marginBottom: 24 }}>
                                <Collapse defaultActiveKey={['0']}>
                                    {plan.map((section, index) => (
                                        <Panel header={section.title || 'Untitled'} key={index}>
                                            <ul>
                                                {section.points && section.points.map((point, idx) => (
                                                    <li key={idx}>{point}</li>
                                                ))}
                                            </ul>
                                        </Panel>
                                    ))}
                                </Collapse>
                            </Card>
                        )}
                    </div>

                    <div style={{ flex: 1 }}>
                        {script && (
                            <Card title="生成脚本" style={{ marginBottom: 24, maxHeight: 600, overflowY: 'auto' }}>
                                <div style={{ whiteSpace: 'pre-wrap' }}>{script}</div>
                            </Card>
                        )}

                        {audioUrl && (
                            <Card title="最终音频">
                                <audio controls src={audioUrl} style={{ width: '100%' }} />
                                <div style={{ marginTop: 16 }}>
                                    <Button type="primary" icon={<DownloadOutlined />} href={audioUrl} download="podcast.wav">
                                        下载音频
                                    </Button>
                                </div>
                            </Card>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
};

export default PaperPodcast;
