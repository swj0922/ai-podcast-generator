import React, { useState, useEffect, useCallback } from 'react';
import { 
  Card, 
  Button, 
  message
} from 'antd';
import { 
  DatabaseOutlined
} from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import axios from 'axios';

 

const DatabaseVisualization = () => {
  const [loading, setLoading] = useState(false);
  const [connected, setConnected] = useState(false);
  const [selectedTable, setSelectedTable] = useState('');
  const [tableData, setTableData] = useState([]);
  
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
      message.error('数据库连接失败');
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

    return {
      charts: {
        usage: {
          title: { text: '模型使用情况（请求次数）' },
          tooltip: { trigger: 'axis' },
          xAxis: { type: 'category', data: topModelNames },
          yAxis: { type: 'value' },
          series: [{ name: '请求次数', type: 'bar', data: usageCounts }]
        },
        duration: {
          title: { text: '模型响应时间（平均秒）' },
          tooltip: { trigger: 'axis' },
          xAxis: { type: 'category', data: topModelNames },
          yAxis: { type: 'value' },
          series: [{ name: '平均响应时间', type: 'bar', data: avgDurations }]
        },
        tokens: {
          title: { text: 'Token 使用（按模型）' },
          tooltip: { trigger: 'axis' },
          legend: { data: ['prompt_tokens', 'completion_tokens', 'total_tokens'] },
          xAxis: { type: 'category', data: topModelNames },
          yAxis: { type: 'value' },
          series: [
            { name: 'prompt_tokens', type: 'bar', data: promptTotals },
            { name: 'completion_tokens', type: 'bar', data: completionTotals },
            { name: 'total_tokens', type: 'bar', data: totalTotals },
          ]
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
  const durationOption = built.charts ? built.charts.duration : built;
  const tokensOption = built.charts ? built.charts.tokens : built;

  return (
    <div>
      <Card 
        title="数据库连接" 
        extra={
          <Button 
            type="primary" 
            icon={<DatabaseOutlined />} 
            onClick={connectDatabase}
            loading={loading}
          >
            {connected ? '重新连接' : '连接数据库'}
          </Button>
        }
      >
        {connected ? (
          <div>
            <p>数据库连接状态: <span style={{ color: 'green' }}>已连接</span></p>
            <p>主机: localhost | 端口: 3306 | 数据库: podcast_db</p>
            <p>数据表: {selectedTable || '未选择'}</p>
          </div>
        ) : (
          <p>数据库连接状态: <span style={{ color: 'red' }}>未连接</span></p>
        )}
      </Card>

      {connected && selectedTable && (
        <>
          <Card style={{ marginTop: 16 }} title="模型使用情况">
            <ReactECharts option={usageOption} style={{ height: 360 }} />
          </Card>
          <Card style={{ marginTop: 16 }} title="模型响应时间（平均秒）">
            <ReactECharts option={durationOption} style={{ height: 360 }} />
          </Card>
          <Card style={{ marginTop: 16 }} title="Token 使用（prompt/completion/total）">
            <ReactECharts option={tokensOption} style={{ height: 360 }} />
          </Card>
        </>
      )}
    </div>
  );
};

export default DatabaseVisualization;