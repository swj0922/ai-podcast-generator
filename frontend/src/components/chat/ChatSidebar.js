import React from 'react';
import { Button, List, Empty, Spin, Pagination, Popconfirm, Checkbox, Space, Tooltip, Typography, Tag } from 'antd';
import { PlusOutlined, ReloadOutlined, DeleteOutlined } from '@ant-design/icons';
import styles from './ChatSidebar.module.css';
import { UI_TEXT, PODCAST_TYPES } from '../../utils/constants';

const { Text } = Typography;

const ChatSidebar = ({
    onNewChat,
    history,
    loading,
    currentChatId,
    onSelectChat,
    onDeleteChat,
    onDeleteBatch,
    selectedChatIds,
    setSelectedChatIds,
    onRefresh,
    pagination
}) => {
    const getPodcastTypeLabel = (type) => {
        const found = PODCAST_TYPES.find(t => t.value === type);
        return found ? found.label : type;
    };

    return (
        <div className={styles.sidebar}>
            <div className={styles.header}>
                <Button
                    type="primary"
                    block
                    icon={<PlusOutlined />}
                    onClick={onNewChat}
                    className={styles.newChatBtn}
                >
                    {UI_TEXT.NEW_CHAT}
                </Button>
            </div>

            <div className={styles.historyHeader}>
                <span>{UI_TEXT.HISTORY}</span>
                <Space>
                    <Tooltip title={UI_TEXT.REFRESH}>
                        <Button type="text" size="small" icon={<ReloadOutlined />} onClick={onRefresh} />
                    </Tooltip>
                    {selectedChatIds.length > 0 && (
                        <Popconfirm
                            title={UI_TEXT.DELETE_BATCH_CONFIRM(selectedChatIds.length)}
                            onConfirm={onDeleteBatch}
                        >
                            <Button type="text" danger size="small" icon={<DeleteOutlined />} />
                        </Popconfirm>
                    )}
                </Space>
            </div>

            <div className={styles.historyList}>
                <Spin spinning={loading}>
                    {history.length === 0 ? (
                        <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description={UI_TEXT.NO_HISTORY} />
                    ) : (
                        <List
                            itemLayout="horizontal"
                            dataSource={history}
                            split={false}
                            renderItem={item => (
                                <div
                                    className={`${styles.historyItem} ${currentChatId === parseInt(item.id) ? styles.historyItemActive : ''}`}
                                    onClick={() => onSelectChat(item.id)}
                                >
                                    <div className={styles.historyItemContent}>
                                        <Checkbox
                                            checked={selectedChatIds.includes(item.id)}
                                            onChange={(e) => {
                                                e.stopPropagation();
                                                if (e.target.checked) setSelectedChatIds([...selectedChatIds, item.id]);
                                                else setSelectedChatIds(selectedChatIds.filter(id => id !== item.id));
                                            }}
                                            onClick={e => e.stopPropagation()}
                                            className={styles.checkbox}
                                        />
                                        <div className={styles.itemText}>
                                            <Text ellipsis strong className={styles.itemTitle}>
                                                {item.title || '无标题对话'}
                                            </Text>
                                            <div className={styles.itemMeta}>
                                                <Text type="secondary" className={styles.itemDate}>{item.date}</Text>
                                                <Tag bordered={false} className={styles.itemTag}>
                                                    {getPodcastTypeLabel(item.type)}
                                                </Tag>
                                            </div>
                                        </div>
                                        <div className={styles.deleteBtn}>
                                            <Popconfirm
                                                title={UI_TEXT.DELETE_CONFIRM}
                                                onConfirm={(e) => onDeleteChat(item.id, e)}
                                            >
                                                <Button type="text" size="small" danger icon={<DeleteOutlined />} onClick={e => e.stopPropagation()} />
                                            </Popconfirm>
                                        </div>
                                    </div>
                                </div>
                            )}
                        />
                    )}
                </Spin>
            </div>

            {pagination.total > 0 && (
                <div className={styles.pagination}>
                    <Pagination
                        simple
                        current={pagination.current}
                        total={pagination.total}
                        pageSize={pagination.pageSize}
                        onChange={pagination.onChange}
                        size="small"
                    />
                </div>
            )}
        </div>
    );
};

export default ChatSidebar;
