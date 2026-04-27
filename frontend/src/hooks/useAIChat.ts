/**
 * NutriLens AI - useAIChat Hook
 * Manages streaming Gemini coaching chat with SSE.
 */

import { useCallback, useState } from 'react';
import { useStore } from '../store';
import type { ChatMessage } from '../types';
import { authService } from '../services/auth';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8080';

export function useAIChat() {
  const { chatMessages, addChatMessage } = useStore();
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const sendMessage = useCallback(async (content: string) => {
    if (!content.trim() || streaming) return;

    // Add user message immediately
    const userMessage: ChatMessage = {
      id: `msg-${Date.now()}-user`,
      role: 'user',
      content: content.trim(),
      timestamp: Date.now(),
    };
    addChatMessage(userMessage);

    // Prepare AI response placeholder
    const aiMessageId = `msg-${Date.now()}-ai`;
    const aiMessage: ChatMessage = {
      id: aiMessageId,
      role: 'assistant',
      content: '',
      timestamp: Date.now(),
    };
    addChatMessage(aiMessage);
    setStreaming(true);
    setError(null);

    try {
      const token = await authService.getIdToken();
      const response = await fetch(`${API_URL}/api/v1/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ message: content, include_history: true }),
      });

      if (!response.ok) throw new Error(`HTTP ${response.status}`);

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      let fullContent = '';

      // Stream SSE chunks
      while (reader) {
        const { done, value } = await reader.read();
        if (done) break;

        const text = decoder.decode(value, { stream: true });
        const lines = text.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const chunk = line.slice(6);
            if (chunk === '[DONE]') break;
            if (chunk.startsWith('[ERROR]')) {
              setError(chunk.slice(8));
              break;
            }
            fullContent += chunk;

            // Update the AI message in store
            useStore.setState((state) => ({
              chatMessages: state.chatMessages.map((msg) =>
                msg.id === aiMessageId
                  ? { ...msg, content: fullContent }
                  : msg
              ),
            }));
          }
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Chat unavailable');
      useStore.setState((state) => ({
        chatMessages: state.chatMessages.map((msg) =>
          msg.id === aiMessageId
            ? { ...msg, content: '⚠️ Unable to get response. Please try again.' }
            : msg
        ),
      }));
    } finally {
      setStreaming(false);
    }
  }, [streaming, addChatMessage]);

  return { chatMessages, sendMessage, streaming, error };
}
