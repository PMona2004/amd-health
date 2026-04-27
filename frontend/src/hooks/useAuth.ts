/**
 * NutriLens AI - useAuth Hook
 * Manages Firebase auth state with profile initialization.
 */

import { useEffect } from 'react';
import { authService } from '../services/auth';
import { userApi } from '../services/api';
import { useStore } from '../store';

export function useAuth() {
  const { user, authLoading, setUser, setAuthLoading } = useStore();

  useEffect(() => {
    const unsubscribe = authService.onAuthStateChanged(async (firebaseUser) => {
      if (firebaseUser) {
        try {
          // Initialize/fetch profile
          await userApi.initProfile();
          const profile = await userApi.getProfile();
          setUser(profile);
        } catch {
          // Profile fetch failed — set minimal user data
          setUser({
            uid: firebaseUser.uid,
            email: firebaseUser.email ?? '',
            displayName: firebaseUser.displayName ?? 'User',
            createdAt: new Date().toISOString(),
            goals: [],
            preferences: { dietType: 'omnivore', allergies: [], dislikes: [] },
            metrics: { activityLevel: 'moderate' },
          });
        }
      } else {
        setUser(null);
      }
      setAuthLoading(false);
    });

    return unsubscribe;
  }, [setUser, setAuthLoading]);

  return { user, authLoading };
}
