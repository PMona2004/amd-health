/**
 * NutriLens AI - AI Chat Page
 * Streaming Gemini coaching interface with SSE.
 */

import React, { useEffect, useRef, useState } from 'react';
import { Send, Bot, User, Loader2 } from 'lucide-react';
import { useAIChat } from '../hooks/useAIChat';

export const ChatPage: React.FC = () => {
  const { chatMessages, sendMessage, streaming } = useAIChat();
  const [input, setInput] = useState('');
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatMessages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    const msg = input;
    setInput('');
    await sendMessage(msg);
  };

  const suggestedQuestions = [
    "What should I eat for breakfast?",
    "How can I increase my protein intake?",
    "What are my eating patterns this week?",
    "Suggest a healthy snack under 200 calories",
  ];

  return (
    <div className="flex flex-col h-[calc(100vh-8rem)]">
      {/* Header */}
      <div className="flex items-center gap-3 pb-4 border-b border-white/10">
        <div className="w-10 h-10 rounded-full bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center">
          <Bot className="w-5 h-5 text-emerald-400" />
        </div>
        <div>
          <h1 className="text-white font-bold">NutriLens AI Coach</h1>
          <div className="flex items-center gap-1.5">
            <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <span className="text-white/40 text-xs">Powered by Gemini 2.0</span>
          </div>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto py-4 space-y-4">
        {chatMessages.length === 0 ? (
          <div className="space-y-4 animate-fade-in">
            <p className="text-white/40 text-sm text-center mt-8">
              Ask your AI nutrition coach anything about your food choices and health goals.
            </p>
            <div className="grid grid-cols-1 gap-2 mt-4">
              {suggestedQuestions.map((q) => (
                <button
                  key={q}
                  onClick={() => sendMessage(q)}
                  className="text-left px-4 py-3 bg-white/5 hover:bg-white/10 border border-white/10 rounded-xl text-white/60 hover:text-white/80 text-sm transition-all"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          chatMessages.map((msg) => (
            <div key={msg.id} className={`flex gap-3 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
                msg.role === 'user'
                  ? 'bg-emerald-500/20 border border-emerald-500/40'
                  : 'bg-white/10 border border-white/20'
              }`}>
                {msg.role === 'user'
                  ? <User className="w-4 h-4 text-emerald-400" />
                  : <Bot className="w-4 h-4 text-white/60" />
                }
              </div>
              <div className={`max-w-[80%] px-4 py-3 rounded-2xl text-sm leading-relaxed ${
                msg.role === 'user'
                  ? 'bg-emerald-500/20 text-white border border-emerald-500/30 rounded-tr-sm'
                  : 'bg-white/5 text-white/80 border border-white/10 rounded-tl-sm'
              }`}>
                {msg.content || (
                  <span className="flex items-center gap-2 text-white/40">
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Thinking...
                  </span>
                )}
              </div>
            </div>
          ))
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <form onSubmit={handleSubmit} className="pt-4 border-t border-white/10">
        <div className="flex gap-3">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask your nutrition coach..."
            disabled={streaming}
            className="flex-1 bg-white/5 border border-white/10 rounded-2xl px-4 py-3 text-white placeholder-white/30 text-sm focus:outline-none focus:border-emerald-500/50 transition-colors disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={!input.trim() || streaming}
            className="w-12 h-12 rounded-2xl bg-emerald-500 hover:bg-emerald-400 disabled:opacity-40 disabled:cursor-not-allowed flex items-center justify-center transition-all hover:shadow-lg hover:shadow-emerald-500/30 active:scale-95"
          >
            {streaming ? (
              <Loader2 className="w-5 h-5 text-white animate-spin" />
            ) : (
              <Send className="w-5 h-5 text-white" />
            )}
          </button>
        </div>
      </form>
    </div>
  );
};
