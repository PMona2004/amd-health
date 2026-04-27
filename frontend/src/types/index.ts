/**
 * NutriLens AI - TypeScript Type Definitions
 * Single source of truth for all shared interfaces.
 */

export interface UserProfile {
  uid: string;
  email: string;
  displayName: string;
  createdAt: string;
  goals: HealthGoal[];
  preferences: UserPreferences;
  metrics: UserMetrics;
}

export interface UserPreferences {
  dietType: 'omnivore' | 'vegetarian' | 'vegan' | 'keto' | 'paleo';
  allergies: string[];
  dislikes: string[];
  calorieTarget?: number;
  macroTargets?: MacroTargets;
}

export interface MacroTargets {
  protein: number;
  carbs: number;
  fat: number;
}

export interface UserMetrics {
  currentWeight?: number;
  targetWeight?: number;
  height?: number;
  age?: number;
  activityLevel: 'sedentary' | 'light' | 'moderate' | 'active' | 'very_active';
}

export interface HealthGoal {
  id: string;
  type: 'weight_loss' | 'muscle_gain' | 'maintenance' | 'health_condition';
  target: number;
  deadline?: string;
  progress: number;
  status: 'active' | 'achieved' | 'abandoned';
}

export interface FoodLog {
  id: string;
  userId: string;
  timestamp: string;
  imageUrl?: string;
  imageProcessingStatus: 'pending' | 'processed' | 'failed';
  recognizedFood?: {
    name: string;
    confidence: number;
    alternatives: Array<{ name: string; confidence: number }>;
  };
  nutrition?: Nutrition;
  context: MealContext;
  healthScore?: number;
  aiInsights: string[];
  recommendations: Recommendation[];
  userRating?: number;
  userNotes?: string;
}

export interface Nutrition {
  calories: number;
  protein: number;
  carbohydrates: number;
  fat: number;
  fiber: number;
  sugar: number;
  sodium: number;
  vitamins: Record<string, number>;
}

export interface MealContext {
  mealType: 'breakfast' | 'lunch' | 'dinner' | 'snack';
  location?: { type: string; name?: string };
  mood?: 'happy' | 'stressed' | 'tired' | 'neutral';
  companions?: 'alone' | 'family' | 'friends' | 'colleagues';
  hungerLevel?: number;
}

export interface Recommendation {
  type: 'alternative' | 'addition' | 'portion' | 'timing';
  message: string;
  impact: 'high' | 'medium' | 'low';
}

export interface DailySummary {
  date: string;
  logCount: number;
  nutrition: {
    calories: number;
    protein: number;
    carbohydrates: number;
    fat: number;
  };
  averageHealthScore?: number;
}

export interface WeeklyTrend {
  date: string;
  calories: number;
  protein: number;
  carbs: number;
  fat: number;
  avgHealthScore?: number;
  logCount: number;
}

export interface GraphInsights {
  insights: string[];
  rawPatterns: Record<string, unknown>;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: number;
}

export interface AnalysisResult {
  foodLog: FoodLog;
  alternatives: Array<{
    name: string;
    reason: string;
    caloriesSaved: number;
    healthScore: number;
  }>;
}

export type MealType = 'breakfast' | 'lunch' | 'dinner' | 'snack';
export type GoalType = 'weight_loss' | 'muscle_gain' | 'maintenance' | 'health_condition';
