/**
 * NutriLens AI - Scan/Capture Page
 */

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, ChevronDown, ChevronUp } from 'lucide-react';
import { CameraCapture } from '../components/CameraCapture';
import { HealthScoreRing } from '../components/HealthScoreRing';
import type { FoodLog } from '../types';

export const ScanPage: React.FC = () => {
  const navigate = useNavigate();
  const [result, setResult] = useState<FoodLog | null>(null);
  const [expanded, setExpanded] = useState(false);
  const n = result?.nutrition;

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-3">
        <button onClick={() => navigate(-1)} className="w-9 h-9 rounded-full bg-white/10 flex items-center justify-center">
          <ArrowLeft className="w-5 h-5 text-white" />
        </button>
        <h1 className="text-white font-bold text-lg">Log a Meal</h1>
      </div>

      <CameraCapture onAnalysisComplete={(log) => { setResult(log); }} />

      {result && (
        <div className="bg-white/5 backdrop-blur-xl rounded-3xl border border-white/10 overflow-hidden animate-slide-up">
          {result.imageUrl && (
            <div className="relative">
              <img src={result.imageUrl} alt="Food" className="w-full h-48 object-cover" />
              <div className="absolute inset-0 bg-gradient-to-t from-black/80 to-transparent" />
              <div className="absolute bottom-4 left-4 right-4 flex items-end justify-between">
                <h2 className="text-white font-bold text-xl">{result.recognizedFood?.name || 'Unknown'}</h2>
                {result.healthScore !== undefined && <HealthScoreRing score={result.healthScore} size={80} />}
              </div>
            </div>
          )}

          <div className="p-4 space-y-4">
            {n && (
              <div className="grid grid-cols-4 gap-2">
                {[
                  { label: 'Cal', value: Math.round(n.calories), color: '#f59e0b' },
                  { label: 'Protein', value: Math.round(n.protein), color: '#10b981' },
                  { label: 'Carbs', value: Math.round(n.carbohydrates), color: '#6366f1' },
                  { label: 'Fat', value: Math.round(n.fat), color: '#ec4899' },
                ].map((m) => (
                  <div key={m.label} className="bg-white/5 rounded-xl p-2.5 text-center">
                    <p className="text-lg font-bold" style={{ color: m.color }}>{m.value}</p>
                    <p className="text-white/50 text-[10px]">{m.label}</p>
                  </div>
                ))}
              </div>
            )}

            {result.aiInsights?.map((insight, i) => (
              <div key={i} className="flex gap-2 text-sm text-white/70 bg-white/5 rounded-xl px-3 py-2">
                <span className="text-emerald-400">✦</span>{insight}
              </div>
            ))}

            {n && (
              <>
                <button onClick={() => setExpanded(!expanded)} className="w-full flex items-center justify-center gap-1 text-white/40 text-xs py-1">
                  {expanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                  {expanded ? 'Less' : 'More'} details
                </button>
                {expanded && (
                  <div className="grid grid-cols-2 gap-2 text-sm">
                    {[['Fiber', `${n.fiber?.toFixed(1)}g`], ['Sugar', `${n.sugar?.toFixed(1)}g`], ['Sodium', `${n.sodium?.toFixed(0)}mg`]].map(([label, val]) => (
                      <div key={label} className="flex justify-between text-white/50 bg-white/5 rounded-lg px-3 py-2">
                        <span>{label}</span><span className="text-white/80">{val}</span>
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
