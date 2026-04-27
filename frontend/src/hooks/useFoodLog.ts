/**
 * NutriLens AI - useFoodLog Hook
 * Handles food analysis pipeline: upload → analyze → store.
 */

import { useState } from 'react';
import { foodApi } from '../services/api';
import { useStore } from '../store';
import type { FoodLog, MealType } from '../types';

interface UseFoodLogReturn {
  analyzing: boolean;
  error: string | null;
  analyzeFood: (file: File | Blob, mealType: MealType) => Promise<FoodLog | null>;
}

export function useFoodLog(): UseFoodLogReturn {
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { addFoodLog, setIsAnalyzing, setAnalysisProgress } = useStore();

  const analyzeFood = async (
    file: File | Blob,
    mealType: MealType = 'lunch'
  ): Promise<FoodLog | null> => {
    setAnalyzing(true);
    setIsAnalyzing(true);
    setError(null);
    setAnalysisProgress(0);

    try {
      // Step 1: Upload image (30% progress)
      const imageFile = file instanceof File ? file : new File([file], 'food.webp', { type: 'image/webp' });
      setAnalysisProgress(10);
      const { image_url } = await foodApi.uploadImage(imageFile);
      setAnalysisProgress(30);

      // Step 2: Analyze (70% → 100%)
      const foodLog = await foodApi.analyzeFood(image_url, mealType);
      setAnalysisProgress(100);

      addFoodLog(foodLog);
      return foodLog;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Analysis failed. Please try again.';
      setError(message);
      return null;
    } finally {
      setAnalyzing(false);
      setIsAnalyzing(false);
    }
  };

  return { analyzing, error, analyzeFood };
}
