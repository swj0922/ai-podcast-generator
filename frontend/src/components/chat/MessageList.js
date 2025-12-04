import React, { useState } from 'react';
import { List, Avatar, Space, Button } from 'antd';
import { UserOutlined, MessageOutlined, SoundOutlined, DownloadOutlined, FileTextOutlined, DownOutlined, RightOutlined } from '@ant-design/icons';
import { apiUrl } from '../../api/request';
import styles from './MessageList.module.css';
import { UI_TEXT, COLORS } from '../../utils/constants';

// Parse episodes from bedtime story content
const parseEpisodes = (content) => {
    const episodes = [];
    const detailsRegex = /<details>\s*<summary>(.*?)<\/summary>\s*([\s\S]*?)<\/details>/g;
    let match;
    let episodeNum = 1;

    while ((match = detailsRegex.exec(content)) !== null) {
        episodes.push({
            number: episodeNum,
            title: match[1].trim(),
            content: match[2].trim()
        });
        episodeNum++;
    }

    return episodes;
};

const MessageList = ({ messages, loading, statusText, statusType, onDownloadAudio, messagesEndRef }) => {
    const [expandedEpisodes, setExpandedEpisodes] = useState({});

    const toggleEpisode = (messageKey, episodeNum) => {
        const key = `${messageKey}-${episodeNum}`;
        setExpandedEpisodes(prev => ({
            ...prev,
            [key]: !prev[key]
        }));
    };

    const renderStatus = () => {
        const bg = statusType === 'processing' ? '#e6f4ff' : statusType === 'warning' ? '#fffbe6' : statusType === 'success' ? '#f6ffed' : statusType === 'error' ? '#fff1f0' : '#f5f5f5';
        const bd = statusType === 'processing' ? '#91caff' : statusType === 'warning' ? '#ffe58f' : statusType === 'success' ? '#b7eb8f' : statusType === 'error' ? '#ffa39e' : '#d9d9d9';
        const dot = statusType === 'processing' ? '#1890ff' : statusType === 'warning' ? '#faad14' : statusType === 'success' ? '#52c41a' : statusType === 'error' ? '#ff4d4f' : '#8c8c8c';
        const tx = statusType === 'processing' ? '#0958d9' : statusType === 'warning' ? '#ad6800' : statusType === 'success' ? '#135200' : statusType === 'error' ? '#a8071a' : '#595959';

        return (
            <div className={styles.statusContainer} style={{ border: `1px solid ${bd}`, background: bg }}>
                <span className={styles.statusDot} style={{ background: dot }} />
                <span className={styles.statusText} style={{ color: tx }}>{statusText}</span>
            </div>
        );
    };

    return (
        <div className={styles.container}>
            <List
                itemLayout="horizontal"
                dataSource={messages}
                split={false}
                renderItem={item => (
                    <List.Item className={styles.listItem}>
                        <div className={`${styles.messageRow} ${item.type === 'user' ? styles.messageRowUser : ''}`}>
                            <Avatar
                                icon={item.type === 'user' ? <UserOutlined /> : <MessageOutlined />}
                                className={`${styles.avatar} ${item.type === 'user' ? styles.avatarUser : styles.avatarAi}`}
                                style={{ backgroundColor: item.type === 'user' ? COLORS.USER_AVATAR : COLORS.AI_AVATAR }}
                            />
                            <div className={styles.contentWrapper}>
                                <div className={`${styles.metaInfo} ${item.type === 'user' ? styles.metaInfoUser : styles.metaInfoAi}`}>
                                    {item.type === 'user' ? UI_TEXT.USER : UI_TEXT.AI} <span style={{ margin: '0 4px' }}>•</span> {item.timestamp}
                                </div>

                                {item.type === 'ai' && item === messages[messages.length - 1] && statusText && renderStatus()}

                                <div className={`${styles.bubble} ${item.type === 'user' ? styles.bubbleUser : styles.bubbleAi}`}>
                                    {(() => {
                                        const episodes = parseEpisodes(item.content);
                                        if (episodes.length > 0) {
                                            return (
                                                <div>
                                                    {episodes.map((episode) => {
                                                        const episodeKey = `${item.key}-${episode.number}`;
                                                        const isExpanded = expandedEpisodes[episodeKey] || false;
                                                        return (
                                                            <div key={episodeKey} className={styles.episodeContainer}>
                                                                <div
                                                                    onClick={() => toggleEpisode(item.key, episode.number)}
                                                                    className={styles.episodeHeader}
                                                                >
                                                                    {isExpanded ? (
                                                                        <DownOutlined style={{ fontSize: 12, color: '#1890ff' }} />
                                                                    ) : (
                                                                        <RightOutlined style={{ fontSize: 12, color: '#666' }} />
                                                                    )}
                                                                    <span style={{ fontWeight: 500 }}>
                                                                        {episode.title}
                                                                    </span>
                                                                </div>
                                                                {isExpanded && (
                                                                    <div className={styles.episodeContent}>
                                                                        {episode.content}
                                                                    </div>
                                                                )}
                                                            </div>
                                                        );
                                                    })}
                                                </div>
                                            );
                                        } else {
                                            return <div style={{ whiteSpace: 'pre-wrap' }}>{item.content}</div>;
                                        }
                                    })()}
                                </div>

                                {item.references && item.references.length > 0 && (
                                    <div className={styles.referencesContainer} style={{ marginTop: 8, maxWidth: '80%' }}>
                                        <div
                                            style={{
                                                cursor: 'pointer',
                                                color: '#666',
                                                fontSize: '12px',
                                                display: 'flex',
                                                alignItems: 'center',
                                                marginBottom: 4
                                            }}
                                            onClick={() => {
                                                const key = `ref-${item.key}`;
                                                setExpandedEpisodes(prev => ({ ...prev, [key]: !prev[key] }));
                                            }}
                                        >
                                            {expandedEpisodes[`ref-${item.key}`] ? <DownOutlined /> : <RightOutlined />}
                                            <span style={{ marginLeft: 4, fontSize: '16px' }}>参考来源 ({item.references.length})</span>
                                        </div>

                                        {expandedEpisodes[`ref-${item.key}`] && (
                                            <div style={{
                                                background: '#f9f9f9',
                                                padding: '8px 12px',
                                                borderRadius: 4,
                                                fontSize: '12px',
                                                border: '1px solid #eee'
                                            }}>
                                                {item.references.map((ref, idx) => (
                                                    <div key={idx} style={{ marginBottom: 4 }}>
                                                        <span style={{ marginRight: 4 }}>{idx + 1}.</span>
                                                        <a href={ref.url} target="_blank" rel="noopener noreferrer" style={{ color: '#1890ff' }}>
                                                            {ref.title || ref.url}
                                                        </a>
                                                    </div>
                                                ))}
                                            </div>
                                        )}
                                    </div>
                                )}

                                {item.audioInfo && item.audioInfo.audio && (
                                    <div className={styles.audioCard}>
                                        <div className={styles.audioHeader}>
                                            <SoundOutlined style={{ marginRight: 6, color: COLORS.SUCCESS }} />
                                            {UI_TEXT.PODCAST_READY}
                                        </div>
                                        <audio
                                            controls
                                            className={styles.audioPlayer}
                                            src={apiUrl(`/api/stream-audio?path=${encodeURIComponent(item.audioInfo.audio)}`)}
                                        />
                                        <Space size="small">
                                            <Button
                                                type="primary"
                                                ghost={item.type === 'user'}
                                                size="small"
                                                icon={<DownloadOutlined />}
                                                onClick={() => onDownloadAudio(item.audioInfo.audio)}
                                            >
                                                {UI_TEXT.DOWNLOAD}
                                            </Button>
                                            <Button
                                                size="small"
                                                icon={<FileTextOutlined />}
                                                onClick={() => window.open(apiUrl(`/api/view-script?path=${encodeURIComponent(item.audioInfo.script)}`), '_blank')}
                                            >
                                                {UI_TEXT.SCRIPT}
                                            </Button>
                                        </Space>
                                    </div>
                                )}
                            </div>
                        </div>
                    </List.Item>
                )}
            />
            <div ref={messagesEndRef} />
        </div>
    );
};

export default MessageList;
