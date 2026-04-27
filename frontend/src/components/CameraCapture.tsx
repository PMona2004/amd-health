/**
 * NutriLens AI - Camera Capture Component
 * Handles webcam stream, capture, and file upload fallback.
 */

import React, { useRef, useState } from 'react';
import { Camera, Upload, RefreshCw, X, Zap } from 'lucide-react';
import { useCamera } from '../hooks/useCamera';
import { useFoodLog } from '../hooks/useFoodLog';
import type { FoodLog, MealType } from '../types';

interface CameraCaptureProps {
  onAnalysisComplete: (log: FoodLog) => void;
}

const MEAL_TYPES: { value: MealType; label: string; emoji: string }[] = [
  { value: 'breakfast', label: 'Breakfast', emoji: '🌅' },
  { value: 'lunch', label: 'Lunch', emoji: '☀️' },
  { value: 'dinner', label: 'Dinner', emoji: '🌙' },
  { value: 'snack', label: 'Snack', emoji: '🍎' },
];

export const CameraCapture: React.FC<CameraCaptureProps> = ({ onAnalysisComplete }) => {
  const {
    videoRef,
    canvasRef,
    isStreaming,
    error: cameraError,
    capturedImage,
    capturedBlob,
    startCamera,
    capturePhoto,
    resetCapture,
  } = useCamera();

  const { analyzing, error: analysisError, analyzeFood } = useFoodLog();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [mealType, setMealType] = useState<MealType>('lunch');
  const [analysisProgress, setAnalysisProgress] = useState(0);

  const handleAnalyze = async () => {
    if (!capturedBlob) return;
    const result = await analyzeFood(capturedBlob, mealType);
    if (result) {
      onAnalysisComplete(result);
      resetCapture();
    }
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      analyzeFood(file, mealType).then((result) => {
        if (result) onAnalysisComplete(result);
      });
    }
  };

  return (
    <div className="bg-white/5 backdrop-blur-xl rounded-3xl border border-white/10 p-6 space-y-5">
      {/* Meal type selector */}
      <div className="flex gap-2 flex-wrap">
        {MEAL_TYPES.map((mt) => (
          <button
            key={mt.value}
            onClick={() => setMealType(mt.value)}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm font-medium transition-all ${
              mealType === mt.value
                ? 'bg-emerald-500 text-white shadow-lg shadow-emerald-500/30'
                : 'bg-white/10 text-white/60 hover:bg-white/20'
            }`}
          >
            <span>{mt.emoji}</span>
            {mt.label}
          </button>
        ))}
      </div>

      {/* Camera viewfinder / captured image */}
      <div className="relative rounded-2xl overflow-hidden bg-black/40 aspect-video">
        {!capturedImage ? (
          <>
            <video
              ref={videoRef}
              className={`w-full h-full object-cover ${isStreaming ? '' : 'hidden'}`}
              muted
              playsInline
            />
            {!isStreaming && (
              <div className="absolute inset-0 flex flex-col items-center justify-center gap-4">
                <div className="w-20 h-20 rounded-full bg-white/10 flex items-center justify-center">
                  <Camera className="w-8 h-8 text-white/40" />
                </div>
                <p className="text-white/40 text-sm">Camera ready to capture your meal</p>
              </div>
            )}

            {/* Corner overlay guides */}
            {isStreaming && (
              <div className="absolute inset-4 pointer-events-none">
                <div className="absolute top-0 left-0 w-8 h-8 border-t-2 border-l-2 border-emerald-400 rounded-tl-lg" />
                <div className="absolute top-0 right-0 w-8 h-8 border-t-2 border-r-2 border-emerald-400 rounded-tr-lg" />
                <div className="absolute bottom-0 left-0 w-8 h-8 border-b-2 border-l-2 border-emerald-400 rounded-bl-lg" />
                <div className="absolute bottom-0 right-0 w-8 h-8 border-b-2 border-r-2 border-emerald-400 rounded-br-lg" />
              </div>
            )}
          </>
        ) : (
          <>
            <img
              src={capturedImage}
              alt="Captured food"
              className="w-full h-full object-cover"
            />
            <button
              onClick={resetCapture}
              className="absolute top-3 right-3 w-8 h-8 rounded-full bg-black/60 flex items-center justify-center hover:bg-black/80 transition-colors"
            >
              <X className="w-4 h-4 text-white" />
            </button>
          </>
        )}

        {/* Analysis progress overlay */}
        {analyzing && (
          <div className="absolute inset-0 bg-black/70 flex flex-col items-center justify-center gap-3">
            <div className="relative w-16 h-16">
              <div className="absolute inset-0 rounded-full border-4 border-white/10" />
              <div
                className="absolute inset-0 rounded-full border-4 border-transparent border-t-emerald-400"
                style={{ animation: 'spin 1s linear infinite' }}
              />
            </div>
            <p className="text-white font-medium text-sm">Analyzing your meal...</p>
            <div className="text-xs text-white/50 flex items-center gap-1">
              <Zap className="w-3 h-3 text-amber-400" />
              Vision AI + Gemini processing
            </div>
          </div>
        )}
      </div>

      <canvas ref={canvasRef} className="hidden" />

      {/* Error display */}
      {(cameraError || analysisError) && (
        <p className="text-red-400 text-sm bg-red-400/10 rounded-xl px-4 py-2 border border-red-400/20">
          {cameraError || analysisError}
        </p>
      )}

      {/* Action buttons */}
      <div className="flex gap-3">
        {!capturedImage ? (
          <>
            {!isStreaming ? (
              <button
                onClick={startCamera}
                className="flex-1 flex items-center justify-center gap-2 bg-emerald-500 hover:bg-emerald-400 text-white font-semibold py-3 rounded-2xl transition-all hover:shadow-lg hover:shadow-emerald-500/30 active:scale-95"
              >
                <Camera className="w-5 h-5" />
                Open Camera
              </button>
            ) : (
              <button
                onClick={capturePhoto}
                className="flex-1 flex items-center justify-center gap-2 bg-emerald-500 hover:bg-emerald-400 text-white font-bold py-3 rounded-2xl transition-all hover:shadow-lg hover:shadow-emerald-500/30 active:scale-95"
              >
                <div className="w-4 h-4 rounded-full bg-white" />
                Capture
              </button>
            )}
            <button
              onClick={() => fileInputRef.current?.click()}
              className="flex items-center justify-center gap-2 bg-white/10 hover:bg-white/20 text-white font-medium py-3 px-4 rounded-2xl transition-all"
            >
              <Upload className="w-5 h-5" />
              Upload
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              onChange={handleFileUpload}
              className="hidden"
            />
          </>
        ) : (
          <>
            <button
              onClick={handleAnalyze}
              disabled={analyzing}
              className="flex-1 flex items-center justify-center gap-2 bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold py-3 rounded-2xl transition-all hover:shadow-lg hover:shadow-emerald-500/30 active:scale-95"
            >
              <Zap className="w-5 h-5" />
              {analyzing ? 'Analyzing...' : 'Analyze Meal'}
            </button>
            <button
              onClick={resetCapture}
              className="flex items-center justify-center gap-2 bg-white/10 hover:bg-white/20 text-white font-medium py-3 px-4 rounded-2xl transition-all"
            >
              <RefreshCw className="w-5 h-5" />
              Retake
            </button>
          </>
        )}
      </div>
    </div>
  );
};
