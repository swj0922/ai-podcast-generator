import React, { useState, useEffect, useCallback } from 'react';
import { 
  Card, 
  Table, 
  Button, 
  Space, 
  Modal, 
  message,
  Tabs,
  Tag,
  Popconfirm,
  Typography
} from 'antd';
import { 
  DeleteOutlined,
  EyeOutlined,
  FileTextOutlined
} from '@ant-design/icons';
import axios from 'axios';

const { Text, Paragraph } = Typography;

const API_BASE = process.env.REACT_APP_API_BASE || (window.location.port === '3000' ? 'http://localhost:5000' : '');
const apiUrl = (path) => (API_BASE ? `${API_BASE}${path}` : path);

// 脚本类型映射
const SCRIPT_TYPE_MAP = {
  'news': { label: '新闻', color: 'blue' },
  'jokes': { label: '笑话', color: 'orange' },
  'bedtime': { label: '睡前故事', color: 'purple' },
  'science': { label: '科普', color: 'green' }
};

const ScriptManagement = () => {
  const [loading, setLoading] = useState(false);
  const [scripts, setScripts] = useState({
    news: [],
    jokes: [],
    bedtime: [],
    science: []
  });
  const [activeTab, setActiveTab] = useState('news');
  const [pagination, setPagination] = useState({
    news: { current: 1, pageSize: 10, total: 0 },
    jokes: { current: 1, pageSize: 10, total: 0 },
    bedtime: { current: 1, pageSize: 10, total: 0 },
    science: { current: 1, pageSize: 10, total: 0 }
  });
  const [detailModalVisible, setDetailModalVisible] = useState(false);
  const [selectedScript, setSelectedScript] = useState(null);

  // 获取脚本列表
  const fetchScripts = useCallback(async (type, page = 1, pageSize = 10) => {
    try {
      setLoading(true);
      const response = await axios.get(apiUrl('/api/scripts'), {
        params: {
          script_type: type,
          page,
          page_size: pageSize
        }
      });
      
      if (response.data && response.data.data) {
        setScripts(prev => ({
          ...prev,
          [type]: response.data.data
        }));
        setPagination(prev => ({
          ...prev,
          [type]: {
            current: response.data.page,
            pageSize: response.data.page_size,
            total: response.data.total
          }
        }));
      }
    } catch (error) {
      console.error(`获取${SCRIPT_TYPE_MAP[type]?.label || type}脚本失败:`, error);
      message.error(`获取${SCRIPT_TYPE_MAP[type]?.label || type}脚本失败`);
    } finally {
      setLoading(false);
    }
  }, []);

  // 删除脚本
  const deleteScript = async (scriptId, type) => {
    try {
      await axios.delete(apiUrl(`/api/scripts/${scriptId}`));
      message.success('脚本已删除');
      // 重新获取当前类型的脚本列表
      fetchScripts(type, pagination[type].current, pagination[type].pageSize);
    } catch (error) {
      console.error('删除脚本失败:', error);
      message.error('删除脚本失败');
    }
  };

  // 查看脚本详情
  const viewScriptDetail = async (scriptId) => {
    try {
      const response = await axios.get(apiUrl(`/api/scripts/${scriptId}`));
      setSelectedScript(response.data);
      setDetailModalVisible(true);
    } catch (error) {
      console.error('获取脚本详情失败:', error);
      message.error('获取脚本详情失败');
    }
  };

  // 切换标签页
  const handleTabChange = (key) => {
    setActiveTab(key);
    if (scripts[key].length === 0) {
      fetchScripts(key, 1, 10);
    }
  };

  // 处理分页变化
  const handleTableChange = (pagination) => {
    fetchScripts(activeTab, pagination.current, pagination.pageSize);
  };

  // 初始化加载
  useEffect(() => {
    fetchScripts('news', 1, 10);
  }, [fetchScripts]);

  // 表格列定义
  const columns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 80,
    },
    {
      title: '主题',
      dataIndex: 'topic',
      key: 'topic',
      ellipsis: true,
      render: (text) => <Text ellipsis={{ tooltip: text }}>{text}</Text>
    },
    {
      title: '内容预览',
      dataIndex: 'content_preview',
      key: 'content_preview',
      ellipsis: true,
      width: 300,
      render: (text) => (
        <Paragraph 
          ellipsis={{ rows: 2, expandable: false, tooltip: text }}
          style={{ margin: 0 }}
        >
          {text}
        </Paragraph>
      )
    },
    {
      title: '语言',
      dataIndex: 'language',
      key: 'language',
      width: 100,
      render: (lang) => lang === 'chinese' ? '中文' : '英文'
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
      width: 150,
      fixed: 'right',
      render: (_, record) => (
        <Space size="small">
          <Button
            type="link"
            icon={<EyeOutlined />}
            onClick={() => viewScriptDetail(record.id)}
          >
            查看
          </Button>
          <Popconfirm
            title="确定要删除这个脚本吗？"
            onConfirm={() => deleteScript(record.id, activeTab)}
            okText="确定"
            cancelText="取消"
          >
            <Button
              type="link"
              danger
              icon={<DeleteOutlined />}
            >
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: '24px' }}>
      <Card>
        <div style={{ marginBottom: '16px' }}>
          <h2 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
            <FileTextOutlined />
            文案管理
          </h2>
          <p style={{ margin: '8px 0 0 0', color: '#666' }}>
            管理生成的播客脚本，按类型分类展示
          </p>
        </div>

        <Tabs activeKey={activeTab} onChange={handleTabChange}>
          {Object.entries(SCRIPT_TYPE_MAP).map(([key, { label, color }]) => (
            <Tabs.TabPane
              tab={
                <span>
                  <Tag color={color}>{label}</Tag>
                  {pagination[key].total > 0 && `(${pagination[key].total})`}
                </span>
              }
              key={key}
            >
              <Table
                columns={columns}
                dataSource={scripts[key]}
                rowKey="id"
                loading={loading}
                pagination={{
                  current: pagination[key].current,
                  pageSize: pagination[key].pageSize,
                  total: pagination[key].total,
                  showSizeChanger: true,
                  showTotal: (total) => `共 ${total} 条`,
                  pageSizeOptions: ['10', '20', '50', '100']
                }}
                onChange={handleTableChange}
                scroll={{ x: 1000 }}
              />
            </Tabs.TabPane>
          ))}
        </Tabs>
      </Card>

      {/* 脚本详情模态框 */}
      <Modal
        title="脚本详情"
        open={detailModalVisible}
        onCancel={() => {
          setDetailModalVisible(false);
          setSelectedScript(null);
        }}
        footer={[
          <Button key="close" onClick={() => {
            setDetailModalVisible(false);
            setSelectedScript(null);
          }}>
            关闭
          </Button>
        ]}
        width={800}
      >
        {selectedScript && (
          <div>
            <div style={{ marginBottom: '16px' }}>
              <Space>
                <Tag color={SCRIPT_TYPE_MAP[selectedScript.type]?.color}>
                  {SCRIPT_TYPE_MAP[selectedScript.type]?.label || selectedScript.type}
                </Tag>
                <Text type="secondary">ID: {selectedScript.id}</Text>
                <Text type="secondary">语言: {selectedScript.language === 'chinese' ? '中文' : '英文'}</Text>
              </Space>
            </div>
            <div style={{ marginBottom: '16px' }}>
              <Text strong>主题：</Text>
              <Text>{selectedScript.topic}</Text>
            </div>
            <div style={{ marginBottom: '16px' }}>
              <Text strong>创建时间：</Text>
              <Text>{selectedScript.created_at}</Text>
            </div>
            <div>
              <Text strong>脚本内容：</Text>
              <div
                style={{
                  marginTop: '8px',
                  padding: '12px',
                  background: '#f5f5f5',
                  borderRadius: '4px',
                  maxHeight: '400px',
                  overflow: 'auto',
                  whiteSpace: 'pre-wrap',
                  wordBreak: 'break-word'
                }}
              >
                {selectedScript.content}
              </div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default ScriptManagement;
