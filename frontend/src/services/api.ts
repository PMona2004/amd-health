/**
 * NutriLens AI - Axios API Client
 * Attaches Firebase auth token to every request automatically.
 */

import axios from 'axios';
import { getAuth } from 'firebase/auth';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8080';

export const api = axios.create({
  baseURL: `${API_URL}/api/v1`,
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

// Attach Firebase ID token to every request
api.interceptors.request.use(async (config) => {
  const auth = getAuth();
  const user = auth.currentUser;
  if (user) {
    const token = await user.getIdToken();
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle 401 — redirect to login
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      const auth = getAuth();
      await auth.signOut();
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// ── Food API ────────────────────────────────────────────────────────────────

export const foodApi = {
  /** Upload image, returns { image_url } */
  uploadImage: async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    const { data } = await api.post('/food/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data as { image_url: string };
  },

  /** Analyze food from uploaded image URL */
  analyzeFood: async (imageUrl: string, mealType = 'lunch') => {
    const formData = new FormData();
    formData.append('image_url', imageUrl);
    formData.append('meal_type', mealType);
    const { data } = await api.post('/food/analyze', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },

  /** Get food logs for past N days */
  getLogs: async (days = 7, limit = 50) => {
    const { data } = await api.get(`/food/logs?days=${days}&limit=${limit}`);
    return data;
  },

  /** Daily nutrition summary */
  getDailySummary: async () => {
    const { data } = await api.get('/food/daily');
    return data;
  },

  /** Healthy eating streak */
  getStreak: async () => {
    const { data } = await api.get('/food/streak');
    return data;
  },
};

// ── User API ────────────────────────────────────────────────────────────────

export const userApi = {
  initProfile: async () => api.post('/user/profile/init'),
  getProfile: async () => {
    const { data } = await api.get('/user/profile');
    return data;
  },
  updateProfile: async (updates: Record<string, unknown>) => {
    const { data } = await api.put('/user/profile', updates);
    return data;
  },
};

// ── Insights API ─────────────────────────────────────────────────────────────

export const insightsApi = {
  getPatterns: async () => {
    const { data } = await api.get('/insights/patterns');
    return data;
  },
  getWeeklyTrends: async () => {
    const { data } = await api.get('/insights/weekly');
    return data;
  },
  getRecommendations: async () => {
    const { data } = await api.get('/insights/recommend');
    return data;
  },
};
