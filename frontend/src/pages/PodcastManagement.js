import React, { useState, useEffect, useRef, useCallback } from 'react';
import { 
  Card, 
  Table, 
  Button, 
  Space, 
  Modal, 
  message
} from 'antd';
import { 
  PlayCircleOutlined,
  DeleteOutlined,
  DownloadOutlined
} from '@ant-design/icons';
import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_BASE || (window.location.port === '3000' ? 'http://localhost:5000' : '');
const apiUrl = (path) => (API_BASE ? `${API_BASE}${path}` : path);

 

const PodcastManagement = () => {
  
  const [loading, setLoading] = useState(false);
  const [audioFiles, setAudioFiles] = useState([]);

  // 删除音频文件
  const deleteAudioFile = async (id) => {
    try {
      await axios.delete(apiUrl(`/api/audio-files/${id}`));
      message.success('音频文件已删除');
      setAudioFiles(prev => prev.filter(item => item.id !== id));
    } catch (error) {
      console.error('删除音频文件失败:', error);
      message.error('删除音频文件失败');
    }
  };

  // 播放音频文件
  const playAudioFile = async (record) => {
    try {
      // 创建一个模态框来播放音频
      Modal.info({
        title: `播放音频: ${record.filename}`,
        width: 600,
        content: (
          <div style={{ padding: '20px 0' }}>
            <audio 
              controls 
              style={{ width: '100%' }}
              src={apiUrl(`/api/audio-files/${record.id}`)}
            >
              您的浏览器不支持音频播放
            </audio>
            <div style={{ marginTop: '16px' }}>
              <p><strong>文件名:</strong> {record.filename}</p>
              <p><strong>大小:</strong> {record.size}</p>
              <p><strong>时长:</strong> {record.duration}</p>
              <p><strong>播客标题:</strong> {record.podcast_title}</p>
              <p><strong>创建时间:</strong> {record.created_at}</p>
            </div>
          </div>
        ),
      });
    } catch (error) {
      console.error('播放音频失败:', error);
      message.error('播放音频失败');
    }
  };

  // 下载音频文件
  const downloadAudioFile = async (record) => {
    try {
      // 使用实际的API端点下载音频
      const response = await axios.get(apiUrl(`/api/audio-files/${record.id}`), {
        responseType: 'blob'
      });
      
      // 创建下载链接
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', record.filename);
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

  

  // 获取音频文件列表（添加防抖保护）
  const fetchAudioFilesRef = useRef(false);
  const fetchAudioFiles = useCallback(async () => {
    // 防止并发调用
    if (fetchAudioFilesRef.current) {
      console.log('获取音频文件列表请求正在进行中，跳过重复调用');
      return;
    }
    
    fetchAudioFilesRef.current = true;
    setLoading(true);
    try {
      const response = await axios.get(apiUrl('/api/audio-files'));
      setAudioFiles(response.data || []);
    } catch (error) {
      console.error('获取音频文件列表失败:', error);
      message.error('获取音频文件列表失败');
    } finally {
      setLoading(false);
      fetchAudioFilesRef.current = false;
    }
  }, []);

  

  

  

  

  

  

  

  

  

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
            onClick={() => playAudioFile(record)}
          >
            播放
          </Button>
          <Button 
            type="link" 
            icon={<DownloadOutlined />}
            onClick={() => downloadAudioFile(record)}
          >
            下载
          </Button>
          <Button 
            type="link" 
            danger 
            icon={<DeleteOutlined />} 
            onClick={() => deleteAudioFile(record.id)}
          >
            删除
          </Button>
        </Space>
      ),
    },
  ];

  // 初始化数据
  useEffect(() => {
    fetchAudioFiles();
  }, [fetchAudioFiles]);

  return (
    <div>
      <Card title="播客音频下载">
        <Table
          columns={audioColumns}
          dataSource={audioFiles}
          loading={loading}
          rowKey="id"
          pagination={{ pageSize: 10 }}
        />
      </Card>
    </div>
  );
};

export default PodcastManagement;
