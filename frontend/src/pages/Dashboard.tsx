/**
 * NutriLens AI - Dashboard Page
 * Full-featured dashboard with daily summary, streak, chart, and quick actions.
 */

import React, { useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import {
  Camera,
  Flame,
  MessageCircle,
  Star,
  TrendingUp,
  Zap,
  Leaf,
} from 'lucide-react';
import { HealthScoreRing } from '../components/HealthScoreRing';
import { useStore } from '../store';
import { foodApi, insightsApi } from '../services/api';

const MacroBar: React.FC<{ label: string; value: number; target: number; color: string }> = ({
  label, value, target, color,
}) => {
  const pct = Math.min((value / target) * 100, 100);
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs text-white/60">
        <span>{label}</span>
        <span className="text-white/80">{value.toFixed(0)}g / {target}g</span>
      </div>
      <div className="h-2 bg-white/10 rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-700"
          style={{ width: `${pct}%`, backgroundColor: color }}
        />
      </div>
    </div>
  );
};

export const Dashboard: React.FC = () => {
  const {
    user,
    dailySummary,
    weeklyTrends,
    streak,
    foodLogs,
    graphInsights,
    setDailySummary,
    setWeeklyTrends,
    setStreak,
    setFoodLogs,
    setGraphInsights,
  } = useStore();

  useEffect(() => {
    const loadData = async () => {
      try {
        const [summary, logsData, streakData, trends, insights] = await Promise.allSettled([
          foodApi.getDailySummary(),
          foodApi.getLogs(7, 20),
          foodApi.getStreak(),
          insightsApi.getWeeklyTrends(),
          insightsApi.getPatterns(),
        ]);

        if (summary.status === 'fulfilled') setDailySummary(summary.value);
        if (logsData.status === 'fulfilled') setFoodLogs(logsData.value.logs || []);
        if (streakData.status === 'fulfilled') setStreak(streakData.value.streak_days || 0);
        if (trends.status === 'fulfilled') setWeeklyTrends(trends.value.weekly_trends || []);
        if (insights.status === 'fulfilled') setGraphInsights(insights.value);
      } catch {
        // Graceful degradation — show cached/empty state
      }
    };

    loadData();
  }, []);

  const avgScore = dailySummary?.averageHealthScore;
  const calories = dailySummary?.nutrition.calories || 0;
  const calorieTarget = user?.preferences?.calorieTarget || 2000;

  const chartData = weeklyTrends.map((t) => ({
    day: new Date(t.date).toLocaleDateString('en', { weekday: 'short' }),
    score: t.avgHealthScore || 0,
    calories: Math.round(t.calories),
  }));

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Welcome header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">
            Hey, {user?.displayName?.split(' ')[0] || 'there'} 👋
          </h1>
          <p className="text-white/50 text-sm mt-0.5">
            {new Date().toLocaleDateString('en', { weekday: 'long', month: 'long', day: 'numeric' })}
          </p>
        </div>

        {/* Streak badge */}
        {streak > 0 && (
          <div className="flex flex-col items-center bg-amber-500/10 border border-amber-500/30 rounded-2xl px-4 py-2">
            <Flame className="w-5 h-5 text-amber-400" />
            <span className="text-xl font-bold text-amber-400">{streak}</span>
            <span className="text-[10px] text-amber-400/70 uppercase tracking-wider">Day Streak</span>
          </div>
        )}
      </div>

      {/* Today's stats row */}
      <div className="grid grid-cols-3 gap-3">
        {/* Health score */}
        <div className="col-span-1 bg-white/5 backdrop-blur rounded-2xl border border-white/10 p-4 flex flex-col items-center justify-center">
          {avgScore !== undefined ? (
            <HealthScoreRing score={avgScore} size={90} animated />
          ) : (
            <div className="text-white/30 text-sm text-center">No meals<br/>logged yet</div>
          )}
        </div>

        {/* Calories */}
        <div className="col-span-2 bg-white/5 backdrop-blur rounded-2xl border border-white/10 p-4 space-y-3">
          <div className="flex items-center gap-2">
            <Zap className="w-4 h-4 text-amber-400" />
            <span className="text-white/60 text-sm">Calories Today</span>
          </div>
          <div className="flex items-end gap-1">
            <span className="text-3xl font-bold text-white">{Math.round(calories)}</span>
            <span className="text-white/40 text-sm mb-1">/ {calorieTarget} kcal</span>
          </div>
          <div className="h-2 bg-white/10 rounded-full overflow-hidden">
            <div
              className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-emerald-400 transition-all duration-700"
              style={{ width: `${Math.min((calories / calorieTarget) * 100, 100)}%` }}
            />
          </div>
          {/* Macro bars */}
          <div className="space-y-1.5 pt-1">
            <MacroBar label="Protein" value={dailySummary?.nutrition.protein || 0} target={120} color="#10b981" />
            <MacroBar label="Carbs" value={dailySummary?.nutrition.carbohydrates || 0} target={250} color="#f59e0b" />
            <MacroBar label="Fat" value={dailySummary?.nutrition.fat || 0} target={65} color="#6366f1" />
          </div>
        </div>
      </div>

      {/* Weekly trend chart */}
      <div className="bg-white/5 backdrop-blur rounded-2xl border border-white/10 p-4 space-y-3">
        <div className="flex items-center gap-2">
          <TrendingUp className="w-4 h-4 text-emerald-400" />
          <span className="text-white font-semibold text-sm">7-Day Health Trend</span>
        </div>
        {chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height={140}>
            <AreaChart data={chartData} margin={{ top: 5, right: 5, left: -30, bottom: 0 }}>
              <defs>
                <linearGradient id="scoreGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10b981" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="day" tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ backgroundColor: '#0f1117', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 12 }}
                labelStyle={{ color: 'rgba(255,255,255,0.7)' }}
                itemStyle={{ color: '#10b981' }}
              />
              <Area
                type="monotone"
                dataKey="score"
                stroke="#10b981"
                strokeWidth={2}
                fill="url(#scoreGradient)"
                name="Health Score"
              />
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-[140px] flex items-center justify-center text-white/30 text-sm">
            Log meals to see your trend
          </div>
        )}
      </div>

      {/* Graph Insights */}
      {graphInsights?.insights && graphInsights.insights.length > 0 && (
        <div className="bg-white/5 backdrop-blur rounded-2xl border border-white/10 p-4 space-y-3">
          <div className="flex items-center gap-2">
            <Star className="w-4 h-4 text-amber-400" />
            <span className="text-white font-semibold text-sm">Your Eating Patterns</span>
          </div>
          <div className="space-y-2">
            {graphInsights.insights.slice(0, 3).map((insight, i) => (
              <div key={i} className="flex gap-3 items-start p-3 bg-white/5 rounded-xl">
                <Leaf className="w-4 h-4 text-emerald-400 mt-0.5 shrink-0" />
                <p className="text-white/70 text-sm">{insight}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Recent food logs */}
      {foodLogs.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-white font-semibold text-sm flex items-center gap-2">
            <Camera className="w-4 h-4 text-white/40" />
            Recent Meals
          </h2>
          {foodLogs.slice(0, 5).map((log) => (
            <div
              key={log.id}
              className="flex items-center gap-3 bg-white/5 backdrop-blur rounded-xl p-3 border border-white/10"
            >
              {log.imageUrl && (
                <img
                  src={log.imageUrl}
                  alt={log.recognizedFood?.name}
                  className="w-12 h-12 rounded-xl object-cover"
                />
              )}
              <div className="flex-1 min-w-0">
                <p className="text-white font-medium text-sm truncate">
                  {log.recognizedFood?.name || 'Unknown Food'}
                </p>
                <p className="text-white/40 text-xs">
                  {log.nutrition ? `${Math.round(log.nutrition.calories)} kcal` : 'Processing...'}
                  {' · '}
                  {new Date(log.timestamp).toLocaleTimeString('en', { hour: '2-digit', minute: '2-digit' })}
                </p>
              </div>
              {log.healthScore !== undefined && (
                <div
                  className="shrink-0 text-sm font-bold px-2 py-1 rounded-lg"
                  style={{
                    backgroundColor: `${log.healthScore >= 70 ? '#10b981' : log.healthScore >= 50 ? '#f59e0b' : '#ef4444'}20`,
                    color: log.healthScore >= 70 ? '#10b981' : log.healthScore >= 50 ? '#f59e0b' : '#ef4444',
                  }}
                >
                  {log.healthScore}/100
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Quick action buttons */}
      <div className="grid grid-cols-2 gap-3 pb-4">
        <Link
          to="/scan"
          className="flex items-center justify-center gap-2 bg-emerald-500 hover:bg-emerald-400 text-white font-semibold py-4 rounded-2xl transition-all hover:shadow-lg hover:shadow-emerald-500/30 active:scale-95"
        >
          <Camera className="w-5 h-5" />
          Log a Meal
        </Link>
        <Link
          to="/chat"
          className="flex items-center justify-center gap-2 bg-white/10 hover:bg-white/15 text-white font-medium py-4 rounded-2xl transition-all border border-white/10 active:scale-95"
        >
          <MessageCircle className="w-5 h-5 text-emerald-400" />
          AI Coach
        </Link>
      </div>
    </div>
  );
};
