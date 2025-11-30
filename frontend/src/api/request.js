import axios from 'axios';
import { API_BASE, UI_TEXT } from '../utils/constants';
import { message } from 'antd';

const request = axios.create({
    baseURL: API_BASE,
    timeout: 60000, // 1 minute timeout
});

// Request interceptor
request.interceptors.request.use(
    (config) => {
        // You can add token here if needed
        return config;
    },
    (error) => {
        return Promise.reject(error);
    }
);

// Response interceptor
request.interceptors.response.use(
    (response) => {
        return response;
    },
    (error) => {
        // Global error handling
        if (error.response) {
            const { status, data } = error.response;
            const errorMsg = data?.detail || data?.message || UI_TEXT.ERROR.REQUEST_FAILED;

            if (status === 401) {
                message.error(UI_TEXT.ERROR.UNAUTHORIZED);
                // Handle logout logic here if needed
            } else if (status === 500) {
                message.error(UI_TEXT.ERROR.SERVER_ERROR + errorMsg);
            } else {
                message.error(errorMsg);
            }
        } else {
            message.error(UI_TEXT.ERROR.NETWORK_ERROR);
        }
        return Promise.reject(error);
    }
);

export const apiUrl = (path) => (API_BASE ? `${API_BASE}${path}` : path);

export default request;
