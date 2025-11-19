import React, { useState } from 'react';
import { Layout, Menu, theme } from 'antd';
import {
  DashboardOutlined,
  DatabaseOutlined,
  AudioOutlined,
  MessageOutlined,
  SettingOutlined,
  BarChartOutlined,
} from '@ant-design/icons';
import { Routes, Route, useNavigate, useLocation } from 'react-router-dom';
import Dashboard from './pages/Dashboard';
import DatabaseVisualization from './pages/DatabaseVisualization';
import PodcastManagement from './pages/PodcastManagement';
import ChatInterface from './pages/ChatInterface';
import Settings from './pages/Settings';
import './App.css';

const { Header, Sider, Content } = Layout;

function App() {
  const [collapsed, setCollapsed] = useState(false);
  const {
    token: { colorBgContainer },
  } = theme.useToken();
  
  const navigate = useNavigate();
  const location = useLocation();

  const menuItems = [
    {
      key: '/',
      icon: <DashboardOutlined />,
      label: '仪表盘',
    },
    {
      key: '/database',
      icon: <DatabaseOutlined />,
      label: '数据库可视化',
    },
    {
      key: '/podcast',
      icon: <AudioOutlined />,
      label: '播客音频下载',
    },
    {
      key: '/chat',
      icon: <MessageOutlined />,
      label: '聊天界面',
    },
    {
      key: '/settings',
      icon: <SettingOutlined />,
      label: '设置',
    },
  ];

  const handleMenuClick = ({ key }) => {
    navigate(key);
  };

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider trigger={null} collapsible collapsed={collapsed}>
        <div className="logo">
          <h2 style={{ color: 'white', textAlign: 'center', margin: 0 }}>
            {collapsed ? '播客' : '播客制作系统'}
          </h2>
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={handleMenuClick}
        />
      </Sider>
      <Layout>
        <Header
          style={{
            padding: 0,
            background: colorBgContainer,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center' }}>
            <BarChartOutlined
              style={{ fontSize: '18px', marginLeft: '16px', cursor: 'pointer' }}
              onClick={() => setCollapsed(!collapsed)}
            />
            <h1 style={{ marginLeft: '16px', margin: 0 }}>播客制作系统</h1>
          </div>
        </Header>
        <Content
          style={{
            margin: '24px 16px',
            padding: 24,
            minHeight: 280,
            background: colorBgContainer,
          }}
        >
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/database" element={<DatabaseVisualization />} />
            <Route path="/podcast" element={<PodcastManagement />} />
            <Route path="/chat" element={<ChatInterface />} />
            <Route path="/settings" element={<Settings />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
}

export default App;