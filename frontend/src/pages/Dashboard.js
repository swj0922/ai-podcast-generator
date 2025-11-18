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
    // 模拟从后端获取数据
    const fetchData = async () => {
      setLoading(true);
      try {
        // 这里应该调用实际的API
        // const response = await axios.get('/api/dashboard/stats');
        
        // 模拟数据
        setTimeout(() => {
          setStats({
            totalPodcasts: 25,
            totalAudioFiles: 120,
            totalChats: 350,
            totalModels: 5,
            storageUsed: 65,
            storageTotal: 100,
            recentActivities: [
              { key: '1', type: '播客生成', description: '创建了新的科普播客', time: '10分钟前', status: 'success' },
              { key: '2', type: '音频转换', description: 'PCM转MP3完成', time: '25分钟前', status: 'success' },
              { key: '3', type: '聊天', description: '与AI助手对话', time: '1小时前', status: 'info' },
              { key: '4', type: '模型使用', description: '使用了文本生成模型', time: '2小时前', status: 'warning' },
              { key: '5', type: '数据库查询', description: '查询了播客数据', time: '3小时前', status: 'default' },
            ],
            modelUsage: [
              { name: '文本生成', value: 35 },
              { name: '语音合成', value: 25 },
              { name: '聊天对话', value: 20 },
              { name: '数据分析', value: 15 },
              { name: '其他', value: 5 },
            ]
          });
          setLoading(false);
        }, 1000);
      } catch (error) {
        console.error('获取仪表盘数据失败:', error);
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