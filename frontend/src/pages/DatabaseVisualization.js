import React, { useState, useEffect, useCallback } from 'react';
import { 
  Card, 
  Button, 
  message,
  Row,
  Col,
  Statistic,
  Alert
} from 'antd';
import { 
  DatabaseOutlined,
  ThunderboltOutlined,
  ClockCircleOutlined,
  ApiOutlined,
  SettingOutlined
} from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import axios from 'axios';
import { useNavigate } from 'react-router-dom';

 

const DatabaseVisualization = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [connected, setConnected] = useState(false);
  const [selectedTable, setSelectedTable] = useState('');
  const [tableData, setTableData] = useState([]);
  const [dbConfigured, setDbConfigured] = useState(false);
  
  // 检查数据库是否已配置
  useEffect(() => {
    const checkDbConfig = async () => {
      try {
        const response = await axios.get('/api/settings');
        const db = response.data?.database || {};
        const configured = db.database && db.database.trim() !== '';
        setDbConfigured(configured);
      } catch (error) {
        console.error('检查数据库配置失败:', error);
      }
    };
    checkDbConfig();
  }, []);
  
  // 连接数据库
  const connectDatabase = async () => {
    setLoading(true);
    try {
      const response = await axios.post('/api/database/connect');
      const tables = response.data?.tables || [];
      setConnected(true);
      const preferred = tables.includes('model_usage_logs') ? 'model_usage_logs' : (tables[0] || '');
      setSelectedTable(preferred);
      message.success('数据库连接成功');
      setLoading(false);
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || '数据库连接失败';
      if (errorMsg.includes('1045') || errorMsg.includes('Access denied')) {
        message.error('数据库连接失败：用户名或密码错误，请先在系统设置中配置数据库');
      } else if (errorMsg.includes('2003') || errorMsg.includes('Can\'t connect')) {
        message.error('数据库连接失败：无法连接到数据库服务器，请检查数据库是否运行');
      } else if (errorMsg.includes('1049') || errorMsg.includes('Unknown database')) {
        message.error('数据库连接失败：数据库不存在，请先在系统设置中配置正确的数据库名称');
      } else if (errorMsg.includes('DB_NAME') || errorMsg.includes('not configured')) {
        message.warning('数据库未配置，请先在系统设置中配置数据库连接信息', 5);
      } else {
        message.error('数据库连接失败：' + errorMsg);
      }
      setLoading(false);
    }
  };

  const fetchTableData = useCallback(async (tableName) => {
    if (!tableName) return;
    setLoading(true);
    try {
      const response = await axios.get(`/api/database/tables/${tableName}`, { params: { limit: 100 } });
      const rows = response.data?.data || [];
      const data = rows.map((row, idx) => ({ key: idx + 1, ...row }));
      setTableData(data);
      setLoading(false);
    } catch (error) {
      message.error('获取表数据失败');
      setLoading(false);
    }
  }, []);

  const buildOption = () => {
    if (!selectedTable || tableData.length === 0) {
      return {
        title: { text: '暂无数据' },
        xAxis: { type: 'category', data: [] },
        yAxis: { type: 'value' },
        series: []
      };
    }
    const data = tableData;
    const models = {};
    data.forEach(r => {
      const m = r.model_name || '未知模型';
      models[m] = models[m] || { count: 0, durationSum: 0, prompt: 0, completion: 0, total: 0 };
      models[m].count += 1;
      const d = Number(r.duration_s) || 0;
      models[m].durationSum += d;
      models[m].prompt += Number(r.prompt_tokens || 0);
      models[m].completion += Number(r.completion_tokens || 0);
      models[m].total += Number(r.total_tokens || 0);
    });
    const modelNamesAll = Object.keys(models);
    const topModelNames = modelNamesAll
      .sort((a, b) => models[b].count - models[a].count)
      .slice(0, 10);
    const usageCounts = topModelNames.map(m => models[m].count);
    const avgDurations = topModelNames.map(m => {
      const info = models[m];
      return info.count > 0 ? +(info.durationSum / info.count).toFixed(2) : 0;
    });
    const promptTotals = topModelNames.map(m => models[m].prompt);
    const completionTotals = topModelNames.map(m => models[m].completion);
    const totalTotals = topModelNames.map(m => models[m].total);

    // 计算汇总数据
    const totalRequests = data.length;
    const totalTokens = Object.values(models).reduce((sum, m) => sum + m.total, 0);
    const avgResponseTime = data.length > 0 
      ? (data.reduce((sum, r) => sum + (Number(r.duration_s) || 0), 0) / data.length).toFixed(2)
      : 0;

    // 饼图数据 - 模型使用占比
    const pieData = topModelNames.map(m => ({
      value: models[m].count,
      name: m
    }));

    return {
      stats: {
        totalRequests,
        totalTokens,
        avgResponseTime,
        modelCount: modelNamesAll.length
      },
      charts: {
        usage: {
          title: { 
            text: '模型调用次数分布', 
            left: 'center',
            textStyle: { fontSize: 16, fontWeight: 'bold', color: '#333' }
          },
          tooltip: { 
            trigger: 'axis',
            axisPointer: { type: 'shadow' },
            backgroundColor: 'rgba(50,50,50,0.9)',
            borderColor: '#333',
            borderWidth: 0,
            textStyle: { color: '#fff' }
          },
          grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
          xAxis: { 
            type: 'category', 
            data: topModelNames,
            axisLabel: { 
              rotate: 30,
              interval: 0,
              fontSize: 11
            },
            axisLine: { lineStyle: { color: '#ddd' } }
          },
          yAxis: { 
            type: 'value',
            name: '调用次数',
            axisLine: { lineStyle: { color: '#ddd' } },
            splitLine: { lineStyle: { type: 'dashed', color: '#eee' } }
          },
          series: [{ 
            name: '请求次数', 
            type: 'bar',
            data: usageCounts,
            itemStyle: {
              borderRadius: [8, 8, 0, 0],
              color: {
                type: 'linear',
                x: 0, y: 0, x2: 0, y2: 1,
                colorStops: [
                  { offset: 0, color: '#667eea' },
                  { offset: 1, color: '#764ba2' }
                ]
              }
            },
            emphasis: { 
              itemStyle: { 
                shadowBlur: 10,
                shadowOffsetX: 0,
                shadowColor: 'rgba(102, 126, 234, 0.5)'
              } 
            },
            label: {
              show: true,
              position: 'top',
              fontSize: 12,
              fontWeight: 'bold'
            }
          }],
          animationDuration: 1500,
          animationEasing: 'cubicOut'
        },
        pie: {
          title: { 
            text: '模型使用占比', 
            left: 'center',
            textStyle: { fontSize: 16, fontWeight: 'bold', color: '#333' }
          },
          tooltip: { 
            trigger: 'item',
            formatter: '{a} <br/>{b}: {c} ({d}%)',
            backgroundColor: 'rgba(50,50,50,0.9)',
            borderColor: '#333',
            borderWidth: 0,
            textStyle: { color: '#fff' }
          },
          legend: { 
            orient: 'vertical',
            left: 'left',
            top: 'middle',
            textStyle: { fontSize: 12 }
          },
          series: [{
            name: '模型使用',
            type: 'pie',
            radius: ['40%', '70%'],
            center: ['60%', '50%'],
            avoidLabelOverlap: true,
            itemStyle: {
              borderRadius: 10,
              borderColor: '#fff',
              borderWidth: 2
            },
            label: {
              show: true,
              formatter: '{b}: {d}%',
              fontSize: 12
            },
            emphasis: {
              label: {
                show: true,
                fontSize: 14,
                fontWeight: 'bold'
              },
              itemStyle: {
                shadowBlur: 10,
                shadowOffsetX: 0,
                shadowColor: 'rgba(0, 0, 0, 0.5)'
              }
            },
            data: pieData,
            animationType: 'scale',
            animationEasing: 'elasticOut',
            animationDuration: 2000
          }]
        },
        duration: {
          title: { 
            text: '模型响应时间对比', 
            left: 'center',
            textStyle: { fontSize: 16, fontWeight: 'bold', color: '#333' }
          },
          tooltip: { 
            trigger: 'axis',
            axisPointer: { type: 'shadow' },
            backgroundColor: 'rgba(50,50,50,0.9)',
            borderColor: '#333',
            borderWidth: 0,
            textStyle: { color: '#fff' },
            formatter: '{b}<br/>{a}: {c} 秒'
          },
          grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
          xAxis: { 
            type: 'category', 
            data: topModelNames,
            axisLabel: { 
              rotate: 30,
              interval: 0,
              fontSize: 11
            },
            axisLine: { lineStyle: { color: '#ddd' } }
          },
          yAxis: { 
            type: 'value',
            name: '响应时间(秒)',
            axisLine: { lineStyle: { color: '#ddd' } },
            splitLine: { lineStyle: { type: 'dashed', color: '#eee' } }
          },
          series: [{ 
            name: '平均响应时间', 
            type: 'bar',
            data: avgDurations,
            itemStyle: {
              borderRadius: [8, 8, 0, 0],
              color: {
                type: 'linear',
                x: 0, y: 0, x2: 0, y2: 1,
                colorStops: [
                  { offset: 0, color: '#f093fb' },
                  { offset: 1, color: '#f5576c' }
                ]
              }
            },
            emphasis: { 
              itemStyle: { 
                shadowBlur: 10,
                shadowOffsetX: 0,
                shadowColor: 'rgba(245, 87, 108, 0.5)'
              } 
            },
            label: {
              show: true,
              position: 'top',
              fontSize: 12,
              fontWeight: 'bold',
              formatter: '{c}s'
            }
          }],
          animationDuration: 1500,
          animationEasing: 'cubicOut'
        },
        tokens: {
          title: { 
            text: 'Token 使用量分析', 
            left: 'center',
            textStyle: { fontSize: 16, fontWeight: 'bold', color: '#333' }
          },
          tooltip: { 
            trigger: 'axis',
            backgroundColor: 'rgba(50,50,50,0.9)',
            borderColor: '#333',
            borderWidth: 0,
            textStyle: { color: '#fff' },
            axisPointer: { type: 'shadow' }
          },
          legend: { 
            data: ['Prompt Tokens', 'Completion Tokens', 'Total Tokens'],
            bottom: 10,
            textStyle: { fontSize: 12 }
          },
          grid: { left: '3%', right: '4%', bottom: '12%', top: '15%', containLabel: true },
          xAxis: { 
            type: 'category', 
            data: topModelNames,
            axisLabel: { 
              rotate: 30,
              interval: 0,
              fontSize: 11
            },
            axisLine: { lineStyle: { color: '#ddd' } }
          },
          yAxis: { 
            type: 'value',
            name: 'Tokens',
            axisLine: { lineStyle: { color: '#ddd' } },
            splitLine: { lineStyle: { type: 'dashed', color: '#eee' } }
          },
          series: [
            { 
              name: 'Prompt Tokens', 
              type: 'bar',
              stack: 'tokens',
              data: promptTotals,
              itemStyle: { 
                color: '#4facfe',
                borderRadius: [0, 0, 0, 0]
              },
              emphasis: { focus: 'series' }
            },
            { 
              name: 'Completion Tokens', 
              type: 'bar',
              stack: 'tokens',
              data: completionTotals,
              itemStyle: { 
                color: '#00f2fe',
                borderRadius: [0, 0, 0, 0]
              },
              emphasis: { focus: 'series' }
            },
            { 
              name: 'Total Tokens', 
              type: 'line',
              data: totalTotals,
              smooth: true,
              lineStyle: { 
                width: 3,
                color: '#fa709a'
              },
              itemStyle: { 
                color: '#fa709a',
                borderWidth: 3
              },
              symbolSize: 8,
              emphasis: { 
                scale: true,
                scaleSize: 12
              }
            }
          ],
          animationDuration: 1500,
          animationEasing: 'cubicOut'
        },
        gauge: {
          tooltip: { formatter: '{a} <br/>{b} : {c}s' },
          series: [{
            name: '平均响应时间',
            type: 'gauge',
            center: ['50%', '60%'],
            radius: '80%',
            startAngle: 200,
            endAngle: -20,
            min: 0,
            max: Math.max(...avgDurations) * 1.5 || 10,
            splitNumber: 10,
            itemStyle: { color: '#58D9F9' },
            progress: { show: true, width: 20 },
            pointer: {
              length: '60%',
              width: 6,
              itemStyle: { 
                color: 'auto',
                shadowColor: 'rgba(0, 0, 0, 0.5)',
                shadowBlur: 5,
                shadowOffsetY: 2
              }
            },
            axisLine: {
              lineStyle: {
                width: 20,
                color: [
                  [0.3, '#67e0e3'],
                  [0.7, '#37a2da'],
                  [1, '#fd666d']
                ]
              }
            },
            axisTick: { distance: -20, length: 8, lineStyle: { color: '#fff', width: 2 } },
            splitLine: { distance: -22, length: 14, lineStyle: { color: '#fff', width: 3 } },
            axisLabel: { 
              distance: -50,
              color: '#999',
              fontSize: 12
            },
            anchor: { show: true, size: 14, itemStyle: { borderWidth: 6, borderColor: '#58D9F9' } },
            title: {
              show: true,
              offsetCenter: [0, '85%'],
              fontSize: 14,
              color: '#666'
            },
            detail: {
              valueAnimation: true,
              width: '60%',
              lineHeight: 40,
              borderRadius: 8,
              offsetCenter: [0, '45%'],
              fontSize: 28,
              fontWeight: 'bold',
              formatter: '{value}s',
              color: 'auto'
            },
            data: [{ value: avgResponseTime, name: '平均响应时间' }]
          }]
        }
      }
    };
  };

  useEffect(() => {
    if (selectedTable) {
      fetchTableData(selectedTable);
    }
  }, [selectedTable, fetchTableData]);

  const built = buildOption();
  const usageOption = built.charts ? built.charts.usage : built;
  const pieOption = built.charts ? built.charts.pie : {};
  const durationOption = built.charts ? built.charts.duration : built;
  const tokensOption = built.charts ? built.charts.tokens : built;
  const gaugeOption = built.charts ? built.charts.gauge : {};
  const stats = built.stats || { totalRequests: 0, totalTokens: 0, avgResponseTime: 0, modelCount: 0 };

  return (
    <div>
      {!dbConfigured && (
        <Alert
          message="数据库未配置"
          description={
            <span>
              您还没有配置数据库连接信息，请先前往
              <Button 
                type="link" 
                icon={<SettingOutlined />} 
                onClick={() => navigate('/settings')}
                style={{ padding: '0 4px' }}
              >
                系统设置
              </Button>
              配置数据库后再使用统计分析功能。
            </span>
          }
          type="warning"
          showIcon
          closable
          style={{ marginBottom: 16 }}
        />
      )}
      
      <Card 
        title={
          <span>
            <DatabaseOutlined style={{ marginRight: 8, color: '#722ed1' }} />
            数据库连接
          </span>
        }
        extra={
          <Button 
            type="primary" 
            icon={<DatabaseOutlined />} 
            onClick={connectDatabase}
            loading={loading}
            disabled={!dbConfigured}
          >
            {connected ? '重新连接' : '连接数据库'}
          </Button>
        }
      >
        {connected ? (
          <div>
            <p>数据库连接状态: <span style={{ color: '#52c41a', fontWeight: 'bold' }}>● 已连接</span></p>
            <p style={{ color: '#666' }}>主机: localhost | 端口: 3306 | 数据库: podcast_db</p>
            <p style={{ color: '#666' }}>数据表: <span style={{ color: '#722ed1', fontWeight: 'bold' }}>{selectedTable || '未选择'}</span></p>
          </div>
        ) : (
          <div>
            <p>数据库连接状态: <span style={{ color: '#ff4d4f', fontWeight: 'bold' }}>● 未连接</span></p>
            {!dbConfigured && (
              <p style={{ color: '#faad14', fontSize: 12 }}>
                提示：请先在系统设置中配置数据库连接信息
              </p>
            )}
          </div>
        )}
      </Card>

      {connected && selectedTable && (
        <>
          {/* 统计卡片 */}
          <Row gutter={16} style={{ marginTop: 16 }}>
            <Col span={6}>
              <Card bordered={false} style={{ 
                background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                color: '#fff'
              }}>
                <Statistic 
                  title={<span style={{ color: '#fff' }}>总请求数</span>}
                  value={stats.totalRequests}
                  prefix={<ApiOutlined />}
                  valueStyle={{ color: '#fff', fontSize: 28, fontWeight: 'bold' }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card bordered={false} style={{ 
                background: 'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)',
                color: '#fff'
              }}>
                <Statistic 
                  title={<span style={{ color: '#fff' }}>总 Token 数</span>}
                  value={stats.totalTokens}
                  prefix={<ThunderboltOutlined />}
                  valueStyle={{ color: '#fff', fontSize: 28, fontWeight: 'bold' }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card bordered={false} style={{ 
                background: 'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)',
                color: '#fff'
              }}>
                <Statistic 
                  title={<span style={{ color: '#fff' }}>平均响应时间</span>}
                  value={stats.avgResponseTime}
                  suffix="s"
                  prefix={<ClockCircleOutlined />}
                  precision={2}
                  valueStyle={{ color: '#fff', fontSize: 28, fontWeight: 'bold' }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card bordered={false} style={{ 
                background: 'linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)',
                color: '#fff'
              }}>
                <Statistic 
                  title={<span style={{ color: '#fff' }}>模型总数</span>}
                  value={stats.modelCount}
                  prefix={<DatabaseOutlined />}
                  valueStyle={{ color: '#fff', fontSize: 28, fontWeight: 'bold' }}
                />
              </Card>
            </Col>
          </Row>

          {/* 图表展示 */}
          <Row gutter={16} style={{ marginTop: 16 }}>
            <Col span={12}>
              <Card title="模型调用分析" bordered={false}>
                <ReactECharts option={usageOption} style={{ height: 400 }} />
              </Card>
            </Col>
            <Col span={12}>
              <Card title="模型占比分布" bordered={false}>
                <ReactECharts option={pieOption} style={{ height: 400 }} />
              </Card>
            </Col>
          </Row>

          <Row gutter={16} style={{ marginTop: 16 }}>
            <Col span={12}>
              <Card title="响应时间分析" bordered={false}>
                <ReactECharts option={durationOption} style={{ height: 400 }} />
              </Card>
            </Col>
            <Col span={12}>
              <Card title="响应时间仪表盘" bordered={false}>
                <ReactECharts option={gaugeOption} style={{ height: 400 }} />
              </Card>
            </Col>
          </Row>

          <Card style={{ marginTop: 16 }} title="Token 使用详情" bordered={false}>
            <ReactECharts option={tokensOption} style={{ height: 450 }} />
          </Card>
        </>
      )}
    </div>
  );
};

export default DatabaseVisualization;