import React from 'react';
import { Input, Select, Typography, Button } from 'antd';
import { SendOutlined } from '@ant-design/icons';
import { PODCAST_TYPES, UI_TEXT } from '../../utils/constants';
import styles from './ChatInput.module.css';

const { TextArea } = Input;
const { Text } = Typography;

const ChatInput = ({ inputValue, setInputValue, selectedType, setSelectedType, onSend, loading }) => {
    return (
        <div className={styles.container}>
            <div className={styles.inputBox}>
                <div className={styles.typeSelector}>
                    <Text type="secondary" style={{ fontSize: 12 }}>{UI_TEXT.PODCAST_TYPE}</Text>
                    <Select
                        size="small"
                        value={selectedType}
                        onChange={setSelectedType}
                        options={PODCAST_TYPES}
                        style={{ width: 140 }}
                    />
                </div>
                <TextArea
                    value={inputValue}
                    onChange={e => setInputValue(e.target.value)}
                    placeholder={UI_TEXT.INPUT_PLACEHOLDER}
                    autoSize={{ minRows: 1, maxRows: 6 }}
                    bordered={false}
                    onPressEnter={(e) => {
                        if (!e.shiftKey) {
                            e.preventDefault();
                            onSend();
                        }
                    }}
                    disabled={loading}
                    className={styles.textArea}
                />
                <div className={styles.buttonContainer}>
                    <Button
                        type="primary"
                        icon={<SendOutlined />}
                        onClick={onSend}
                        loading={loading}
                        disabled={!inputValue.trim()}
                        className={styles.sendButton}
                    >
                        {UI_TEXT.SEND}
                    </Button>
                </div>
            </div>
            <div className={styles.disclaimer}>
                <Text type="secondary" className={styles.disclaimerText}>
                    {UI_TEXT.DISCLAIMER}
                </Text>
            </div>
        </div>
    );
};

export default ChatInput;
