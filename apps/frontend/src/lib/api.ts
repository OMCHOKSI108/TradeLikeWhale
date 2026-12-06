import { awaitCommand } from './commands';
import axios from 'axios';
import { useDashboardStore } from '@/store/dashboardStore';

// Extend axios config type to include metadata
declare module 'axios' {
  interface InternalAxiosRequestConfig {
    metadata?: {
      startTime: Date;
    };
  }
}

// Enhanced API configuration with proper error handling
const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || '',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000, // 10 second timeout
});

// Request interceptor with token and error handling
api.interceptors.request.use(
  (config) => {
    try {
      const token = typeof window !== 'undefined' ? localStorage.getItem('accessToken') : null;
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      // Add request timestamp for debugging
      config.metadata = { startTime: new Date() };
      return config;
    } catch (error) {
      console.error('Request interceptor error:', error);
      return config;
    }
  },
  (error) => {
    console.error('Request error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor with enhanced error handling
api.interceptors.response.use(
  async (response) => {
    // Log response time for monitoring
    if (response.config.metadata) {
      const endTime = new Date();
      const duration = endTime.getTime() - response.config.metadata.startTime.getTime();
      console.debug(`API call to ${response.config.url} took ${duration}ms`);
    }
    if (response.status === 202 && response.data?.command_id && !response.config.url?.includes("/research/")) {
      response.data = await awaitCommand(api, response.data.command_id);
    }
    return response;
  },
  (error) => {
    // Enhanced error handling
    if (error.code === 'ECONNABORTED') {
      console.error('Request timeout:', error.config?.url);
      error.message = 'Request timeout. Please check your connection.';
    } else if (error.response) {
      // Server responded with error status
      const status = error.response.status;
      const message = error.response.data?.detail || error.response.data?.message || 'Server error';

      console.error(`API Error ${status}:`, message);

      if (status === 401) {
        // Unauthorized - clear token and redirect to login
        if (typeof window !== 'undefined') {
          localStorage.removeItem('accessToken');
          document.cookie = 'token=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/;';
          window.location.replace(new URL('/login', window.location.origin));
        }
      } else if (status === 403) {
        error.message = 'Access forbidden. Insufficient permissions.';
      } else if (status === 404) {
        error.message = 'Resource not found.';
      } else if (status >= 500) {
        error.message = 'Server error. Please try again later.';
      } else {
        error.message = message;
      }
    } else if (error.request) {
      // Network error
      console.error('Network error:', error.message);
      error.message = 'Network error. Please check your connection and try again.';
    } else {
      // Other error
      console.error('Unexpected error:', error.message);
      error.message = 'An unexpected error occurred.';
    }

    return Promise.reject(error);
  }
);

// Enhanced hooks for better error handling
export const useStats = () => {
  const { stats, loading, error, fetchData } = useDashboardStore();
  return {
    stats,
    loading,
    error: error ? new Error(error) : null,
    refresh: fetchData
  };
};

export const useConfig = () => {
  const { config, updateConfig } = useDashboardStore();
  return {
    config,
    updateConfig
  };
};

export const useUpdateConfig = () => {
  const { updateConfig } = useDashboardStore();
  return {
    mutate: updateConfig,
    isLoading: false
  };
};

export const useCloseTrade = () => {
  const { closeTrade } = useDashboardStore();
  return {
    mutate: closeTrade,
    isLoading: false
  };
};

// Utility functions for better API handling
export const apiCall = async (method: 'GET' | 'POST' | 'PUT' | 'DELETE', url: string, data?: unknown) => {
  try {
    const config = {
      method,
      url,
      ...(data !== undefined ? { data } : {}),
    };
    const response = await api(config);
    return response.data;
  } catch (error) {
    console.error(`API ${method} ${url} failed:`, error);
    throw error;
  }
};

// Health check function
export const checkApiHealth = async () => {
  try {
    const response = await api.get('/health');
    return response.data;
  } catch (error) {
    console.error('Health check failed:', error);
    throw error;
  }
};

export default api;
