import React, { useEffect, useRef } from 'react';
import { Typography, Tag, Modal, Button, Space } from 'antd';
import { MessageOutlined } from '@ant-design/icons';
import ChatSidebar from '../components/chat/ChatSidebar';
import MessageList from '../components/chat/MessageList';
import ChatInput from '../components/chat/ChatInput';
import useChatHistory from '../hooks/useChatHistory';
import useStreamChat from '../hooks/useStreamChat';
import styles from './ChatInterface.module.css';
import { UI_TEXT } from '../utils/constants';

const { Title } = Typography;

const ChatInterface = () => {
  const messagesEndRef = useRef(null);

  // Ref to break circular dependency
  const fetchHistoryRef = useRef(() => { });

  const {
    messages,
    setMessages,
    inputValue,
    setInputValue,
    loading,
    currentChatId,
    setCurrentChatId,
    selectedType,
    setSelectedType,
    statusText,
    statusType,
    similarityInfo,
    confirmationVisible,
    setConfirmationVisible,
    confirmationLoading,
    startNewChat,
    loadChatHistory,
    sendMessage,
    handleUserConfirmation,
    downloadAudio
  } = useStreamChat(() => fetchHistoryRef.current());

  const {
    chatHistory,
    historyLoading,
    historyPage,
    historyTotal,
    historyPageSize,
    selectedChatIds,
    setSelectedChatIds,
    fetchChatHistory,
    deleteChatHistory,
    deleteSelectedChats,
    setHistoryPage,
    setHistoryPageSize
  } = useChatHistory(currentChatId, setCurrentChatId, setMessages);

  // Update ref when fetchChatHistory changes
  useEffect(() => {
    fetchHistoryRef.current = fetchChatHistory;
  }, [fetchChatHistory]);

  // Initial load
  useEffect(() => {
    fetchChatHistory();
    startNewChat();
  }, [fetchChatHistory, startNewChat]);

  // Scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  return (
    <div className={styles.container}>
      <ChatSidebar
        onNewChat={startNewChat}
        history={chatHistory}
        loading={historyLoading}
        currentChatId={currentChatId}
        onSelectChat={loadChatHistory}
        onDeleteChat={deleteChatHistory}
        onDeleteBatch={deleteSelectedChats}
        selectedChatIds={selectedChatIds}
        setSelectedChatIds={setSelectedChatIds}
        onRefresh={() => fetchChatHistory()}
        pagination={{
          current: historyPage,
          total: historyTotal,
          pageSize: historyPageSize,
          onChange: (page, size) => {
            setHistoryPage(page);
            setHistoryPageSize(size);
            fetchChatHistory(page, size);
          }
        }}
      />

      <div className={styles.mainContent}>
        <div className={styles.header}>
          <Title level={5} className={styles.title}>
            <Space>
              <MessageOutlined style={{ color: '#1890ff' }} />
              {UI_TEXT.ASSISTANT_NAME}
              <Tag color="blue">beta</Tag>
            </Space>
          </Title>
        </div>

        <MessageList
          messages={messages}
          loading={loading}
          statusText={statusText}
          statusType={statusType}
          onDownloadAudio={downloadAudio}
          messagesEndRef={messagesEndRef}
        />

        <Modal
          open={confirmationVisible}
          onCancel={() => { if (!confirmationLoading) { setConfirmationVisible(false); } }}
          title={UI_TEXT.SIMILARITY_DETECTED}
          footer={[
            <Button key="use-current" onClick={() => handleUserConfirmation(false)} loading={confirmationLoading}>{UI_TEXT.USE_CURRENT}</Button>,
            <Button key="regenerate" type="primary" onClick={() => handleUserConfirmation(true)} loading={confirmationLoading}>{UI_TEXT.REGENERATE}</Button>
          ]}
        >
          {similarityInfo && (
            <div>
              <div className={styles.similarityInfo}>{UI_TEXT.SIMILARITY_FOUND(similarityInfo.similar_count || 0)}</div>
              {similarityInfo.most_similar && (
                <div className={styles.similarContent}>
                  <div className={styles.similarLabel}>{UI_TEXT.MOST_SIMILAR}</div>
                  <div>{UI_TEXT.TOPIC}{similarityInfo.most_similar.topic}</div>
                  <div>{UI_TEXT.SIMILARITY}{(similarityInfo.most_similar.similarity * 100).toFixed(0)}%</div>
                  <div className={styles.similarPreview}>{UI_TEXT.PREVIEW}{similarityInfo.most_similar.text_preview}</div>
                </div>
              )}
            </div>
          )}
        </Modal>

        <ChatInput
          inputValue={inputValue}
          setInputValue={setInputValue}
          selectedType={selectedType}
          setSelectedType={setSelectedType}
          onSend={sendMessage}
          loading={loading}
        />
      </div>
    </div>
  );
};

export default ChatInterface;
