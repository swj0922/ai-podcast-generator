import React, { useState } from 'react';
import { Layout, Menu, theme, ConfigProvider, Avatar, Dropdown, Space } from 'antd';
import {
  DatabaseOutlined,
  AudioOutlined,
  MessageOutlined,
  SettingOutlined,
  UserOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  SoundOutlined,
  FileTextOutlined,
} from '@ant-design/icons';
import { Routes, Route, useNavigate, useLocation } from 'react-router-dom';
import PaperPodcast from './pages/PaperPodcast';

import PodcastManagement from './pages/PodcastManagement';
import ChatInterface from './pages/ChatInterface';
import AudioSynthesis from './pages/AudioSynthesis';
import Settings from './pages/Settings';
import ScriptManagement from './pages/ScriptManagement';
import DatabaseVisualization from './pages/DatabaseVisualization';

const { Header, Sider, Content } = Layout;

function App() {
  const [collapsed, setCollapsed] = useState(false);
  const {
    token: { colorBgContainer, borderRadiusLG },
  } = theme.useToken();

  const navigate = useNavigate();
  const location = useLocation();

  const menuItems = [
    {
      key: '/chat',
      icon: <MessageOutlined />,
      label: '智能创作',
    },
    {
      key: '/database',
      icon: <DatabaseOutlined />,
      label: '统计分析',
    },
    {
      key: '/paper',
      icon: <FileTextOutlined />,
      label: '论文播客',
    },
    {
      key: '/podcast',
      icon: <AudioOutlined />,
      label: '播客管理',
    },
    {
      key: '/scripts',
      icon: <FileTextOutlined />,
      label: '文案管理',
    },
    {
      key: '/synthesize',
      icon: <SoundOutlined />,
      label: '音频合成',
    },
    {
      key: '/settings',
      icon: <SettingOutlined />,
      label: '系统设置',
    },
  ];

  const handleMenuClick = ({ key }) => {
    navigate(key);
  };

  const userMenu = {
    items: [
      {
        key: 'profile',
        label: '个人中心',
        icon: <UserOutlined />,
      },
      {
        key: 'logout',
        label: '退出登录',
        danger: true,
      },
    ],
  };

  return (
    <ConfigProvider
      theme={{
        token: {
          colorPrimary: '#722ed1', // Purple accent for "Podcast/Creative" feel
          borderRadius: 8,
        },
        components: {
          Layout: {
            bodyBg: '#f5f5f5',
            headerBg: '#ffffff',
            siderBg: '#001529',
          },
          Card: {
            boxShadow: '0 1px 2px 0 rgba(0, 0, 0, 0.03), 0 1px 6px -1px rgba(0, 0, 0, 0.02), 0 2px 4px 0 rgba(0, 0, 0, 0.02)',
          }
        },
      }}
    >
      <Layout style={{ minHeight: '100vh' }}>
        <Sider
          trigger={null}
          collapsible
          collapsed={collapsed}
          style={{
            overflow: 'auto',
            height: '100vh',
            position: 'fixed',
            left: 0,
            top: 0,
            bottom: 0,
            zIndex: 1001,
            boxShadow: '2px 0 8px 0 rgba(29,35,41,.05)'
          }}
          width={220}
        >
          <div className="logo" style={{
            height: 64,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            borderBottom: '1px solid rgba(255,255,255,0.1)',
            marginBottom: 8
          }}>
            <div style={{
              width: 32,
              height: 32,
              background: '#722ed1',
              borderRadius: 6,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              marginRight: collapsed ? 0 : 12,
              transition: 'all 0.2s'
            }}>
              <AudioOutlined style={{ color: '#fff', fontSize: 18 }} />
            </div>
            {!collapsed && (
              <h1 style={{
                color: 'white',
                fontSize: 18,
                fontWeight: 600,
                margin: 0,
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                opacity: 1,
                transition: 'opacity 0.3s'
              }}>
                播客工坊
              </h1>
            )}
          </div>
          <Menu
            theme="dark"
            mode="inline"
            selectedKeys={[location.pathname === '/' ? '/chat' : location.pathname]}
            items={menuItems}
            onClick={handleMenuClick}
            style={{ borderRight: 0 }}
          />
        </Sider>
        <Layout style={{ marginLeft: collapsed ? 80 : 220, transition: 'all 0.2s' }}>
          <Header
            style={{
              padding: '0 24px',
              background: colorBgContainer,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              position: 'sticky',
              top: 0,
              zIndex: 1000,
              boxShadow: '0 1px 4px rgba(0,21,41,0.08)',
              height: 64
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center' }}>
              {React.createElement(collapsed ? MenuUnfoldOutlined : MenuFoldOutlined, {
                className: 'trigger',
                onClick: () => setCollapsed(!collapsed),
                style: { fontSize: '18px', cursor: 'pointer', transition: 'color 0.3s' }
              })}
              <span style={{ marginLeft: 16, fontSize: 16, fontWeight: 500 }}>
                {menuItems.find(item => item.key === location.pathname)?.label || '首页'}
              </span>
            </div>

            <Dropdown menu={userMenu}>
              <Space style={{ cursor: 'pointer' }}>
                <Avatar style={{ backgroundColor: '#fde3cf', color: '#f56a00' }}>Admin</Avatar>
                <span style={{ fontSize: 14 }}>管理员</span>
              </Space>
            </Dropdown>
          </Header>
          <Content
            style={{
              margin: '24px 24px',
              padding: 0, // Remove padding here to let children control it
              minHeight: 280,
              borderRadius: borderRadiusLG,
            }}
          >
            <Routes>
              <Route path="/" element={<ChatInterface />} />
              <Route path="/database" element={<DatabaseVisualization />} />
              <Route path="/podcast" element={<PodcastManagement />} />
              <Route path="/chat" element={<ChatInterface />} />
              <Route path="/paper" element={<PaperPodcast />} />
              <Route path="/scripts" element={<ScriptManagement />} />
              <Route path="/synthesize" element={<AudioSynthesis />} />
              <Route path="/settings" element={<Settings />} />
            </Routes>
          </Content>
        </Layout>
      </Layout>
    </ConfigProvider>
  );
}

export default App;
