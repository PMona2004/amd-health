/**
 * NutriLens AI - Firebase Auth Service
 * Wraps Firebase auth operations.
 */

import {
  GoogleAuthProvider,
  createUserWithEmailAndPassword,
  getAuth,
  onAuthStateChanged,
  signInWithEmailAndPassword,
  signInWithPopup,
  signOut,
  type User,
} from 'firebase/auth';
import { app } from './firebase-config';

export const auth = getAuth(app);
const googleProvider = new GoogleAuthProvider();

export const authService = {
  signUpWithEmail: (email: string, password: string) =>
    createUserWithEmailAndPassword(auth, email, password),

  signInWithEmail: (email: string, password: string) =>
    signInWithEmailAndPassword(auth, email, password),

  signInWithGoogle: () => signInWithPopup(auth, googleProvider),

  signOut: () => signOut(auth),

  onAuthStateChanged: (callback: (user: User | null) => void) =>
    onAuthStateChanged(auth, callback),

  getIdToken: async () => {
    const user = auth.currentUser;
    return user ? user.getIdToken() : null;
  },
};
