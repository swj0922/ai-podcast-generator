import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, Progress, Table, Tag, Space } from 'antd';
import { 
  DatabaseOutlined, 
  AudioOutlined, 
  MessageOutlined,
  CloudServerOutlined,
  UserOutlined,
  ClockCircleOutlined
} from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import axios from 'axios';

const Dashboard = () => {
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({
    totalPodcasts: 0,
    totalAudioFiles: 0,
    totalChats: 0,
    totalModels: 0,
    storageUsed: 0,
    storageTotal: 100,
    recentActivities: [],
    modelUsage: []
  });

  useEffect(() => {
    const formatTime = (iso) => {
      if (!iso) return '';
      const d = new Date(iso);
      const diff = Math.floor((Date.now() - d.getTime()) / 60000);
      if (diff < 1) return '刚刚';
      if (diff < 60) return `${diff}分钟前`;
      const h = Math.floor(diff / 60);
      if (h < 24) return `${h}小时前`;
      const day = Math.floor(h / 24);
      return `${day}天前`;
    };
    const fetchData = async () => {
      setLoading(true);
      try {
        const [podsRes, audsRes] = await Promise.all([
          axios.get('/api/podcasts'),
          axios.get('/api/audio-files')
        ]);
        const pods = podsRes.data || [];
        const auds = audsRes.data || [];
        const totalPodcasts = pods.length;
        const totalAudioFiles = auds.length;
        let totalChats = 0;
        try {
          const chatRes = await axios.get('/api/chat/history');
          totalChats = (chatRes.data?.history || []).length;
        } catch {}
        const typeMap = { science: '科普', bedtime: '睡前故事', jokes: '笑话', news: '新闻' };
        const modelUsage = Object.entries(pods.reduce((acc, p) => { const k = typeMap[p.type] || p.type; acc[k] = (acc[k] || 0) + 1; return acc; }, {})).map(([name, value]) => ({ name, value }));
        const storageMB = auds.reduce((sum, a) => {
          const s = parseFloat(String(a.size).replace(/[^\d.]/g, '')) || 0;
          return sum + s;
        }, 0);
        const storageTotal = 100;
        const storageUsed = Math.min(100, Math.round((storageMB / storageTotal) * 100));
        const recentPodActs = pods.slice(0, 3).map((p, idx) => ({ key: `p-${idx}`, type: '播客生成', description: `生成 ${p.title}`, time: formatTime(p.created_at), status: p.status === '已完成' ? 'success' : 'info' }));
        const recentAudActs = auds.slice(0, 2).map((a, idx) => ({ key: `a-${idx}`, type: '音频文件', description: `保存 ${a.filename}`, time: formatTime(a.created_at), status: 'success' }));
        setStats({
          totalPodcasts,
          totalAudioFiles,
          totalChats,
          totalModels: modelUsage.length,
          storageUsed,
          storageTotal,
          recentActivities: [...recentPodActs, ...recentAudActs],
          modelUsage
        });
        setLoading(false);
      } catch (error) {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  // 模型使用饼图配置
  const modelUsageOption = {
    title: {
      text: '模型使用分布',
      left: 'center'
    },
    tooltip: {
      trigger: 'item',
      formatter: '{a} <br/>{b}: {c} ({d}%)'
    },
    legend: {
      orient: 'vertical',
      left: 'left'
    },
    series: [
      {
        name: '模型使用',
        type: 'pie',
        radius: '50%',
        data: stats.modelUsage,
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0, 0, 0, 0.5)'
          }
        }
      }
    ]
  };

  // 活动时间线配置
  const activityOption = {
    title: {
      text: '最近活动',
      left: 'center'
    },
    tooltip: {
      trigger: 'axis'
    },
    xAxis: {
      type: 'category',
      data: ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
    },
    yAxis: {
      type: 'value'
    },
    series: [
      {
        name: '播客生成',
        type: 'line',
        stack: 'Total',
        data: [120, 132, 101, 134, 90, 230, 210]
      },
      {
        name: '音频转换',
        type: 'line',
        stack: 'Total',
        data: [220, 182, 191, 234, 290, 330, 310]
      },
      {
        name: '聊天对话',
        type: 'line',
        stack: 'Total',
        data: [150, 232, 201, 154, 190, 330, 410]
      }
    ]
  };

  // 活动表格列定义
  const activityColumns = [
    {
      title: '类型',
      dataIndex: 'type',
      key: 'type',
      render: (text) => (
        <Tag color={text === '播客生成' ? 'green' : text === '音频转换' ? 'blue' : 'default'}>
          {text}
        </Tag>
      ),
    },
    {
      title: '描述',
      dataIndex: 'description',
      key: 'description',
    },
    {
      title: '时间',
      dataIndex: 'time',
      key: 'time',
      render: (text) => (
        <span><ClockCircleOutlined /> {text}</span>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status) => {
        const color = status === 'success' ? 'green' : status === 'warning' ? 'orange' : status === 'info' ? 'blue' : 'default';
        return <Tag color={color}>{status === 'success' ? '成功' : status === 'warning' ? '警告' : status === 'info' ? '信息' : '默认'}</Tag>;
      },
    },
  ];

  return (
    <div>
      <Row gutter={16}>
        <Col span={6}>
          <Card loading={loading}>
            <Statistic
              title="总播客数"
              value={stats.totalPodcasts}
              prefix={<AudioOutlined />}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card loading={loading}>
            <Statistic
              title="音频文件"
              value={stats.totalAudioFiles}
              prefix={<DatabaseOutlined />}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card loading={loading}>
            <Statistic
              title="聊天对话"
              value={stats.totalChats}
              prefix={<MessageOutlined />}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card loading={loading}>
            <Statistic
              title="模型数量"
              value={stats.totalModels}
              prefix={<CloudServerOutlined />}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={16} style={{ marginTop: 16 }}>
        <Col span={12}>
          <Card title="存储使用情况" loading={loading}>
            <Progress 
              percent={stats.storageUsed} 
              status={stats.storageUsed > 80 ? 'exception' : 'normal'}
              format={() => `${stats.storageUsed}%`}
            />
            <div style={{ marginTop: 8 }}>
              <span>已使用: {stats.storageUsed}%</span>
              <span style={{ float: 'right' }}>总计: {stats.storageTotal}%</span>
            </div>
          </Card>
        </Col>
        <Col span={12}>
          <Card title="模型使用分布" loading={loading}>
            <ReactECharts option={modelUsageOption} style={{ height: 200 }} />
          </Card>
        </Col>
      </Row>

      <Row gutter={16} style={{ marginTop: 16 }}>
        <Col span={12}>
          <Card title="最近活动" loading={loading}>
            <ReactECharts option={activityOption} style={{ height: 300 }} />
          </Card>
        </Col>
        <Col span={12}>
          <Card title="活动记录" loading={loading}>
            <Table 
              columns={activityColumns} 
              dataSource={stats.recentActivities} 
              pagination={false}
              size="small"
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default Dashboard;