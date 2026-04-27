/**
 * NutriLens AI - Zustand Global Store
 * Manages auth, food logs, UI state, and insights.
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { ChatMessage, DailySummary, FoodLog, GraphInsights, UserProfile, WeeklyTrend } from '../types';

interface NutriLensState {
  // Auth
  user: UserProfile | null;
  authLoading: boolean;
  setUser: (user: UserProfile | null) => void;
  setAuthLoading: (loading: boolean) => void;

  // Food logs
  foodLogs: FoodLog[];
  dailySummary: DailySummary | null;
  weeklyTrends: WeeklyTrend[];
  streak: number;
  setFoodLogs: (logs: FoodLog[]) => void;
  addFoodLog: (log: FoodLog) => void;
  setDailySummary: (summary: DailySummary) => void;
  setWeeklyTrends: (trends: WeeklyTrend[]) => void;
  setStreak: (streak: number) => void;

  // Graph insights
  graphInsights: GraphInsights | null;
  setGraphInsights: (insights: GraphInsights) => void;

  // Chat
  chatMessages: ChatMessage[];
  addChatMessage: (message: ChatMessage) => void;
  clearChat: () => void;

  // UI
  isAnalyzing: boolean;
  analysisProgress: number;
  setIsAnalyzing: (value: boolean) => void;
  setAnalysisProgress: (value: number) => void;
}

export const useStore = create<NutriLensState>()(
  persist(
    (set, get) => ({
      // Auth
      user: null,
      authLoading: true,
      setUser: (user) => set({ user }),
      setAuthLoading: (authLoading) => set({ authLoading }),

      // Food logs
      foodLogs: [],
      dailySummary: null,
      weeklyTrends: [],
      streak: 0,
      setFoodLogs: (foodLogs) => set({ foodLogs }),
      addFoodLog: (log) =>
        set((state) => ({ foodLogs: [log, ...state.foodLogs] })),
      setDailySummary: (dailySummary) => set({ dailySummary }),
      setWeeklyTrends: (weeklyTrends) => set({ weeklyTrends }),
      setStreak: (streak) => set({ streak }),

      // Graph insights
      graphInsights: null,
      setGraphInsights: (graphInsights) => set({ graphInsights }),

      // Chat
      chatMessages: [],
      addChatMessage: (message) =>
        set((state) => ({ chatMessages: [...state.chatMessages, message] })),
      clearChat: () => set({ chatMessages: [] }),

      // UI
      isAnalyzing: false,
      analysisProgress: 0,
      setIsAnalyzing: (isAnalyzing) => set({ isAnalyzing }),
      setAnalysisProgress: (analysisProgress) => set({ analysisProgress }),
    }),
    {
      name: 'nutrilens-storage',
      partialize: (state) => ({
        // Only persist user and chat — don't cache API data across sessions
        chatMessages: state.chatMessages.slice(-20), // Keep last 20 messages
        streak: state.streak,
      }),
    }
  )
);
