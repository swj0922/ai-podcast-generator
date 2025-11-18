import React, { useState, useEffect } from 'react';
import { 
  Card, 
  Table, 
  Button, 
  Input, 
  Select, 
  Space, 
  Tabs, 
  Form, 
  message, 
  Spin,
  Row,
  Col,
  Divider
} from 'antd';
import { 
  DatabaseOutlined, 
  ReloadOutlined, 
  SearchOutlined,
  BarChartOutlined,
  LineChartOutlined,
  PieChartOutlined,
  DotChartOutlined,
  TableOutlined
} from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import axios from 'axios';

const { Option } = Select;
const { TextArea } = Input;
const { TabPane } = Tabs;

const DatabaseVisualization = () => {
  const [loading, setLoading] = useState(false);
  const [connected, setConnected] = useState(false);
  const [tables, setTables] = useState([]);
  const [selectedTable, setSelectedTable] = useState('');
  const [tableData, setTableData] = useState([]);
  const [tableSchema, setTableSchema] = useState([]);
  const [queryResult, setQueryResult] = useState([]);
  const [chartType, setChartType] = useState('table');
  const [xAxis, setXAxis] = useState('');
  const [yAxis, setYAxis] = useState('');
  const [query, setQuery] = useState('');
  const [dataLimit, setDataLimit] = useState(100);

  // 连接数据库
  const connectDatabase = async () => {
    setLoading(true);
    try {
      // 这里应该调用实际的API
      // const response = await axios.post('/api/database/connect');
      
      // 模拟连接
      setTimeout(() => {
        setConnected(true);
        message.success('数据库连接成功');
        // 模拟表列表
        setTables(['podcasts', 'audio_files', 'chat_history', 'model_usage', 'system_logs']);
        setLoading(false);
      }, 1000);
    } catch (error) {
      message.error('数据库连接失败');
      setLoading(false);
    }
  };

  // 获取表数据
  const fetchTableData = async (tableName) => {
    if (!tableName) return;
    
    setLoading(true);
    try {
      // 这里应该调用实际的API
      // const response = await axios.get(`/api/database/tables/${tableName}?limit=${dataLimit}`);
      
      // 模拟数据
      setTimeout(() => {
        // 模拟表结构
        const schema = [
          { Field: 'id', Type: 'int(11)', Null: 'NO', Key: 'PRI', Default: null, Extra: 'auto_increment' },
          { Field: 'title', Type: 'varchar(255)', Null: 'NO', Key: '', Default: null, Extra: '' },
          { Field: 'content', Type: 'text', Null: 'YES', Key: '', Default: null, Extra: '' },
          { Field: 'created_at', Type: 'datetime', Null: 'NO', Key: '', Default: 'CURRENT_TIMESTAMP', Extra: '' },
        ];
        setTableSchema(schema);
        
        // 模拟表数据
        const data = [];
        for (let i = 1; i <= Math.min(dataLimit, 20); i++) {
          data.push({
            key: i,
            id: i,
            title: `播客标题 ${i}`,
            content: `这是播客内容 ${i} 的摘要...`,
            created_at: `2023-11-${String(i).padStart(2, '0')} 12:${String(i).padStart(2, '0')}:00`,
          });
        }
        setTableData(data);
        setLoading(false);
      }, 800);
    } catch (error) {
      message.error('获取表数据失败');
      setLoading(false);
    }
  };

  // 执行自定义查询
  const executeQuery = async () => {
    if (!query.trim()) {
      message.warning('请输入SQL查询语句');
      return;
    }
    
    setLoading(true);
    try {
      // 这里应该调用实际的API
      // const response = await axios.post('/api/database/query', { query });
      
      // 模拟查询结果
      setTimeout(() => {
        const result = [
          { key: '1', id: 1, name: '播客1', count: 25 },
          { key: '2', id: 2, name: '播客2', count: 18 },
          { key: '3', id: 3, name: '播客3', count: 32 },
        ];
        setQueryResult(result);
        message.success('查询执行成功');
        setLoading(false);
      }, 1000);
    } catch (error) {
      message.error('查询执行失败');
      setLoading(false);
    }
  };

  // 表格列定义
  const tableColumns = tableSchema.map(col => ({
    title: col.Field,
    dataIndex: col.Field,
    key: col.Field,
    ellipsis: true,
  }));

  // 查询结果列定义
  const queryColumns = queryResult.length > 0 
    ? Object.keys(queryResult[0]).filter(key => key !== 'key').map(key => ({
        title: key,
        dataIndex: key,
        key: key,
        ellipsis: true,
      }))
    : [];

  // 获取数值列
  const numericColumns = tableData.length > 0 
    ? Object.keys(tableData[0]).filter(key => 
        key !== 'key' && typeof tableData[0][key] === 'number'
      )
    : [];

  // 获取所有列
  const allColumns = tableData.length > 0 
    ? Object.keys(tableData[0]).filter(key => key !== 'key')
    : [];

  // 图表配置
  const getChartOption = () => {
    if (!tableData.length || !xAxis || !yAxis) return {};

    const data = tableData.map(item => ({
      name: item[xAxis],
      value: item[yAxis],
    }));

    switch (chartType) {
      case 'bar':
        return {
          title: { text: `${selectedTable} - ${xAxis} vs ${yAxis}` },
          tooltip: { trigger: 'axis' },
          xAxis: { type: 'category', data: data.map(item => item.name) },
          yAxis: { type: 'value' },
          series: [{ name: yAxis, type: 'bar', data: data.map(item => item.value) }],
        };
      case 'line':
        return {
          title: { text: `${selectedTable} - ${xAxis} vs ${yAxis}` },
          tooltip: { trigger: 'axis' },
          xAxis: { type: 'category', data: data.map(item => item.name) },
          yAxis: { type: 'value' },
          series: [{ name: yAxis, type: 'line', data: data.map(item => item.value) }],
        };
      case 'pie':
        return {
          title: { text: `${selectedTable} - ${xAxis} 分布` },
          tooltip: { trigger: 'item' },
          legend: { orient: 'vertical', left: 'left' },
          series: [
            {
              name: xAxis,
              type: 'pie',
              radius: '50%',
              data: data,
              emphasis: {
                itemStyle: {
                  shadowBlur: 10,
                  shadowOffsetX: 0,
                  shadowColor: 'rgba(0, 0, 0, 0.5)',
                },
              },
            },
          ],
        };
      case 'scatter':
        return {
          title: { text: `${selectedTable} - ${xAxis} vs ${yAxis}` },
          xAxis: { type: 'value' },
          yAxis: { type: 'value' },
          series: [
            {
              symbolSize: 20,
              data: data.map(item => [item.name, item.value]),
              type: 'scatter',
            },
          ],
        };
      default:
        return {};
    }
  };

  // 当选择表变化时，获取表数据
  useEffect(() => {
    if (selectedTable) {
      fetchTableData(selectedTable);
    }
  }, [selectedTable, dataLimit]);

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
          </div>
        ) : (
          <p>数据库连接状态: <span style={{ color: 'red' }}>未连接</span></p>
        )}
      </Card>

      {connected && (
        <Card style={{ marginTop: 16 }}>
          <Tabs defaultActiveKey="1">
            <TabPane tab="数据浏览" key="1">
              <Space style={{ marginBottom: 16 }}>
                <Select
                  placeholder="选择表"
                  style={{ width: 200 }}
                  value={selectedTable}
                  onChange={setSelectedTable}
                >
                  {tables.map(table => (
                    <Option key={table} value={table}>{table}</Option>
                  ))}
                </Select>
                <Input
                  type="number"
                  placeholder="显示行数"
                  style={{ width: 120 }}
                  value={dataLimit}
                  onChange={e => setDataLimit(parseInt(e.target.value) || 100)}
                  min={10}
                  max={1000}
                />
                <Button 
                  icon={<ReloadOutlined />} 
                  onClick={() => fetchTableData(selectedTable)}
                  disabled={!selectedTable}
                >
                  刷新
                </Button>
              </Space>

              {selectedTable && (
                <div>
                  <Card 
                    size="small" 
                    title={`表 '${selectedTable}' 的结构`}
                    style={{ marginBottom: 16 }}
                  >
                    <Table
                      columns={[
                        { title: '字段', dataIndex: 'Field', key: 'Field' },
                        { title: '类型', dataIndex: 'Type', key: 'Type' },
                        { title: '允许NULL', dataIndex: 'Null', key: 'Null' },
                        { title: '键', dataIndex: 'Key', key: 'Key' },
                        { title: '默认值', dataIndex: 'Default', key: 'Default' },
                        { title: '额外', dataIndex: 'Extra', key: 'Extra' },
                      ]}
                      dataSource={tableSchema.map((item, index) => ({ ...item, key: index }))}
                      pagination={false}
                      size="small"
                    />
                  </Card>

                  <Card 
                    size="small" 
                    title={`表 '${selectedTable}' 的数据`}
                  >
                    <Table
                      columns={tableColumns}
                      dataSource={tableData}
                      pagination={{ pageSize: 10 }}
                      scroll={{ x: 'max-content' }}
                      loading={loading}
                    />
                  </Card>
                </div>
              )}
            </TabPane>

            <TabPane tab="数据可视化" key="2">
              <Space style={{ marginBottom: 16 }}>
                <Select
                  placeholder="选择表"
                  style={{ width: 200 }}
                  value={selectedTable}
                  onChange={setSelectedTable}
                >
                  {tables.map(table => (
                    <Option key={table} value={table}>{table}</Option>
                  ))}
                </Select>
                <Select
                  placeholder="图表类型"
                  style={{ width: 150 }}
                  value={chartType}
                  onChange={setChartType}
                >
                  <Option value="table"><TableOutlined /> 表格</Option>
                  <Option value="bar"><BarChartOutlined /> 柱状图</Option>
                  <Option value="line"><LineChartOutlined /> 折线图</Option>
                  <Option value="pie"><PieChartOutlined /> 饼图</Option>
                  <Option value="scatter"><DotChartOutlined /> 散点图</Option>
                </Select>
              </Space>

              {selectedTable && chartType !== 'table' && (
                <Row gutter={16} style={{ marginBottom: 16 }}>
                  <Col span={8}>
                    <Select
                      placeholder="选择X轴"
                      style={{ width: '100%' }}
                      value={xAxis}
                      onChange={setXAxis}
                    >
                      {allColumns.map(col => (
                        <Option key={col} value={col}>{col}</Option>
                      ))}
                    </Select>
                  </Col>
                  <Col span={8}>
                    <Select
                      placeholder="选择Y轴"
                      style={{ width: '100%' }}
                      value={yAxis}
                      onChange={setYAxis}
                    >
                      {numericColumns.map(col => (
                        <Option key={col} value={col}>{col}</Option>
                      ))}
                    </Select>
                  </Col>
                </Row>
              )}

              {selectedTable && (
                <Card>
                  {chartType === 'table' ? (
                    <Table
                      columns={tableColumns}
                      dataSource={tableData}
                      pagination={{ pageSize: 10 }}
                      scroll={{ x: 'max-content' }}
                      loading={loading}
                    />
                  ) : (
                    <ReactECharts 
                      option={getChartOption()} 
                      style={{ height: 400 }}
                      loading={loading}
                    />
                  )}
                </Card>
              )}
            </TabPane>

            <TabPane tab="自定义查询" key="3">
              <Form layout="vertical">
                <Form.Item label="SQL查询语句">
                  <TextArea
                    rows={6}
                    placeholder="输入SQL查询语句..."
                    value={query}
                    onChange={e => setQuery(e.target.value)}
                  />
                </Form.Item>
                <Form.Item>
                  <Button 
                    type="primary" 
                    icon={<SearchOutlined />}
                    onClick={executeQuery}
                    loading={loading}
                  >
                    执行查询
                  </Button>
                </Form.Item>
              </Form>

              <Divider>查询示例</Divider>
              <div>
                <code>SELECT * FROM table_name LIMIT 10</code>
                <br />
                <code>SELECT COUNT(*) as total FROM table_name</code>
                <br />
                <code>SELECT column1, column2 FROM table_name WHERE condition</code>
                <br />
                <code>SELECT column1, COUNT(*) FROM table_name GROUP BY column1</code>
              </div>

              {queryResult.length > 0 && (
                <Card title="查询结果" style={{ marginTop: 16 }}>
                  <Table
                    columns={queryColumns}
                    dataSource={queryResult}
                    pagination={{ pageSize: 10 }}
                    scroll={{ x: 'max-content' }}
                  />
                </Card>
              )}
            </TabPane>
          </Tabs>
        </Card>
      )}
    </div>
  );
};

export default DatabaseVisualization;