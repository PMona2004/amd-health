/**
 * NutriLens AI - HealthScore Ring Component
 * Animated SVG ring that displays a 0-100 health score with color coding.
 */

import React, { useEffect, useState } from 'react';

interface HealthScoreRingProps {
  score: number;
  size?: number;
  strokeWidth?: number;
  label?: string;
  animated?: boolean;
}

function getScoreColor(score: number): string {
  if (score >= 80) return '#10b981'; // Excellent — emerald
  if (score >= 65) return '#84cc16'; // Good — lime
  if (score >= 45) return '#f59e0b'; // Moderate — amber
  if (score >= 25) return '#ef4444'; // Poor — red
  return '#dc2626';                  // Very poor — dark red
}

function getScoreLabel(score: number): string {
  if (score >= 80) return 'Excellent';
  if (score >= 65) return 'Good';
  if (score >= 45) return 'Moderate';
  if (score >= 25) return 'Poor';
  return 'Very Poor';
}

export const HealthScoreRing: React.FC<HealthScoreRingProps> = ({
  score,
  size = 120,
  strokeWidth = 8,
  label,
  animated = true,
}) => {
  const [displayScore, setDisplayScore] = useState(animated ? 0 : score);

  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const progress = (displayScore / 100) * circumference;
  const offset = circumference - progress;
  const color = getScoreColor(score);

  useEffect(() => {
    if (!animated) {
      setDisplayScore(score);
      return;
    }
    const start = Date.now();
    const duration = 1200;

    const tick = () => {
      const elapsed = Date.now() - start;
      const fraction = Math.min(elapsed / duration, 1);
      // Ease out cubic
      const eased = 1 - Math.pow(1 - fraction, 3);
      setDisplayScore(Math.round(score * eased));
      if (fraction < 1) requestAnimationFrame(tick);
    };

    requestAnimationFrame(tick);
  }, [score, animated]);

  return (
    <div className="flex flex-col items-center gap-1">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }}>
          {/* Background track */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="rgba(255,255,255,0.1)"
            strokeWidth={strokeWidth}
          />
          {/* Score arc */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            style={{ transition: 'stroke-dashoffset 0.05s linear' }}
          />
        </svg>

        {/* Center text */}
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span
            className="text-2xl font-bold"
            style={{ color, lineHeight: 1 }}
          >
            {displayScore}
          </span>
          <span className="text-[10px] text-white/60 uppercase tracking-wider">
            / 100
          </span>
        </div>
      </div>

      {/* Quality label */}
      <span
        className="text-xs font-semibold px-2 py-0.5 rounded-full"
        style={{
          backgroundColor: `${color}25`,
          color,
          border: `1px solid ${color}50`,
        }}
      >
        {label ?? getScoreLabel(score)}
      </span>
    </div>
  );
};
