import React, { useMemo, useState } from 'react';
import { Activity, Brain, HeartPulse, RefreshCw, Sparkles } from 'lucide-react';
import Card from '@/components/common/ui/cards/Card';
import { useThemeGlobal } from '@/components/common/theme/ThemeProvider';
import { useApi } from '@/contexts/ApiContext';
import { toast } from 'react-toastify';

const FEATURE_GROUPS = [
  {
    title: 'Mind & Emotions',
    items: [
      { key: 'anxiety_level', label: 'Anxiety Level', description: 'Daily feelings of worry or panic' },
      { key: 'self_esteem', label: 'Self Esteem', description: 'How confident you feel about yourself' },
      { key: 'mental_health_history', label: 'Mental Health History', description: 'History of diagnosed conditions' },
      { key: 'depression', label: 'Depression', description: 'Low mood, loss of energy or motivation' },
    ],
  },
  {
    title: 'Physical Wellness',
    items: [
      { key: 'headache', label: 'Headaches', description: 'Frequency & intensity of headaches' },
      { key: 'blood_pressure', label: 'Blood Pressure', description: 'Doctor-reported or home readings' },
      { key: 'sleep_quality', label: 'Sleep Quality', description: 'How rested you feel each morning' },
      { key: 'breathing_problem', label: 'Breathing Issues', description: 'Shortness of breath or chest tightness' },
    ],
  },
  {
    title: 'Environment & Safety',
    items: [
      { key: 'noise_level', label: 'Noise Around You', description: 'Study or rest interruptions' },
      { key: 'living_conditions', label: 'Living Conditions', description: 'Comfort of dorm/home environment' },
      { key: 'safety', label: 'Sense of Safety', description: 'Feeling protected at campus and home' },
      { key: 'basic_needs', label: 'Basic Needs Met', description: 'Food, transport, financial support' },
    ],
  },
  {
    title: 'Academic Load',
    items: [
      { key: 'academic_performance', label: 'Academic Performance', description: 'Perceived performance & grades' },
      { key: 'study_load', label: 'Study Load', description: 'Assignments, exams, daily workload' },
      { key: 'teacher_student_relationship', label: 'Teacher Relationships', description: 'How supported you feel by faculty' },
      { key: 'future_career_concerns', label: 'Future Career Concerns', description: 'Uncertainty about next steps' },
    ],
  },
  {
    title: 'Social Anchors',
    items: [
      { key: 'social_support', label: 'Social Support', description: 'Friends, family, mentorship' },
      { key: 'peer_pressure', label: 'Peer Pressure', description: 'Pressure to fit in or over-achieve' },
      { key: 'extracurricular_activities', label: 'Extracurricular Load', description: 'Clubs, sports, volunteering demands' },
      { key: 'bullying', label: 'Bullying / Harassment', description: 'Any negative social experiences' },
    ],
  },
];

const DEFAULT_INPUTS = FEATURE_GROUPS.reduce((acc, group) => {
  group.items.forEach((item) => {
    acc[item.key] = 5;
  });
  return acc;
}, {});

const STRESS_OUTCOME_MAP = {
  low: {
    key: 'low',
    label: 'Low Stress',
    subtitle: 'Steady baseline, keep nurturing routines.',
  },
  medium: {
    key: 'medium',
    label: 'Moderate Stress',
    subtitle: 'Some strain detected—plan recovery windows.',
  },
  high: {
    key: 'high',
    label: 'High Stress',
    subtitle: 'Take action soon and lean on your support network.',
  },
  unclassified: {
    key: 'unclassified',
    label: 'Unclassified',
    subtitle: 'Model needs more context to judge accurately.',
  },
};

const NUMERIC_STATUS_MAP = {
  '0': 'low',
  '1': 'medium',
  '2': 'high',
};

const normalizeStressKey = (value) => {
  if (value === undefined || value === null) return 'unclassified';
  let raw = String(value).trim().toLowerCase();
  if (!raw) return 'unclassified';
  if (STRESS_OUTCOME_MAP[raw]) return raw;
  if (NUMERIC_STATUS_MAP[raw]) return NUMERIC_STATUS_MAP[raw];

  const simplified = raw
    .replace(/stress|level|class/gi, '')
    .replace(/[_\-]+/g, ' ')
    .trim();
  if (STRESS_OUTCOME_MAP[simplified]) return simplified;
  if (NUMERIC_STATUS_MAP[simplified]) return NUMERIC_STATUS_MAP[simplified];

  const parsed = Number(simplified);
  if (!Number.isNaN(parsed)) {
    const normalizedNumeric = String(Math.trunc(parsed));
    if (NUMERIC_STATUS_MAP[normalizedNumeric]) {
      return NUMERIC_STATUS_MAP[normalizedNumeric];
    }
  }
  return 'unclassified';
};

const normalizeStressOutcome = (value) => STRESS_OUTCOME_MAP[normalizeStressKey(value)] || STRESS_OUTCOME_MAP.unclassified;

const VERDICT_SCORES = {
  low: 8.5,
  medium: 6.0,
  high: 3.0,
  unclassified: 5.0,
};

const coerceScore = (value, verdictKey) => {
  if (typeof value === 'number' && !Number.isNaN(value)) return value;
  if (typeof value === 'string') {
    const parsed = Number(value);
    if (!Number.isNaN(parsed)) return parsed;
  }
  return VERDICT_SCORES[verdictKey] ?? VERDICT_SCORES.unclassified;
};

const enrichAssessmentEntry = (entry) => {
  if (!entry) return entry;
  const rawData = entry.analysis_data || {};
  const verdictKey = normalizeStressKey(
    rawData.verdict_key ?? rawData.status ?? rawData.label ?? rawData.raw_prediction
  );
  const verdict = STRESS_OUTCOME_MAP[verdictKey] || STRESS_OUTCOME_MAP.unclassified;
  const resolvedScore = coerceScore(
    rawData.verdict_score ?? rawData.score,
    verdict.key
  );
  const normalizedData = {
    ...rawData,
    status: verdict.key,
    label: verdict.label,
    score: resolvedScore,
  };
  return {
    ...entry,
    analysis_data: normalizedData,
    _verdict: verdict,
  };
};

const MentalWellBeing = () => {
  const { theme } = useThemeGlobal();
  const darkMode = theme === 'dark';
  const { assessWellBeing } = useApi();

  const [inputs, setInputs] = useState(() => ({ ...DEFAULT_INPUTS }));
  const [activeResult, setActiveResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const currentAnalysis = activeResult?.analysis_data || null;
  const verdict = useMemo(() => {
    if (!currentAnalysis) return null;
    if (activeResult?._verdict) {
      return { ...activeResult._verdict, rawStatus: currentAnalysis.status };
    }
    const normalized = normalizeStressOutcome(currentAnalysis.status ?? currentAnalysis.label);
    return {
      ...normalized,
      rawStatus: currentAnalysis.status,
    };
  }, [currentAnalysis, activeResult]);
  const stats = useMemo(() => {
    return [
      {
        title: 'Balance Score',
        value: currentAnalysis?.score ? `${currentAnalysis.score.toFixed(1)}/10` : '--',
        subtitle: currentAnalysis?.label || 'Awaiting evaluation',
        icon: HeartPulse,
      },
      {
        title: 'Current Status',
        value: verdict ? verdict.label : 'Not assessed',
        subtitle: verdict ? verdict.subtitle : 'Reported by stress model',
        icon: Brain,
      },
      {
        title: 'Logged Entries',
        value: history.length ? history.length.toString() : '0',
        subtitle: 'Stored wellbeing checkpoints',
        icon: Activity,
      },
      {
        title: 'Last Assessment',
        value: activeResult?.generated_at
          ? new Date(activeResult.generated_at).toLocaleString()
          : 'Not available',
        subtitle: 'Timestamps are local to you',
        icon: Sparkles,
      },
    ];
  }, [currentAnalysis, history.length, activeResult, verdict]);

  const probabilityEntries = useMemo(() => {
    if (!currentAnalysis?.probabilities) return [];
    return Object.entries(currentAnalysis.probabilities).map(([key, score]) => ({
      key,
      score,
      label: normalizeStressOutcome(key).label,
    }));
  }, [currentAnalysis]);

  const handleSliderChange = (key, value) => {
    setInputs((prev) => ({ ...prev, [key]: Number(value) }));
  };

  const handleReset = () => {
    setInputs({ ...DEFAULT_INPUTS });
    setActiveResult(null);
  };

  const handleAssessment = async () => {
    setIsSubmitting(true);
    try {
      const response = await assessWellBeing(inputs);
      const enriched = enrichAssessmentEntry(response);
      setActiveResult(enriched);
      setHistory((prev) => [enriched, ...prev].slice(0, 5));
      toast.success('Mental well-being calculated');
    } catch (error) {
      toast.error(error?.message || 'Failed to calculate well-being');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className={`min-h-screen space-y-6 p-6 ${darkMode ? 'bg-slate-900/20' : 'bg-slate-50'}`}>
      <div className="flex flex-col gap-2">
        <h1 className={`text-3xl font-bold ${darkMode ? 'text-white' : 'text-slate-900'}`}>
          Mental Well-Being
        </h1>
        <p className={darkMode ? 'text-slate-400' : 'text-slate-600'}>
          Adjust the sliders to reflect how you are doing today and let RahnumAI estimate your stress level in seconds.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        {stats.map((stat) => (
          <Card
            key={stat.title}
            className={`p-5 flex items-center gap-4 ${darkMode ? 'bg-slate-800 border-slate-700' : ''}`}
          >
            <div className={`p-3 rounded-full ${darkMode ? 'bg-slate-700' : 'bg-orange-100'}`}>
              <stat.icon className={`w-6 h-6 ${darkMode ? 'text-white' : 'text-orange-600'}`} />
            </div>
            <div>
              <p className={`text-sm ${darkMode ? 'text-slate-400' : 'text-slate-500'}`}>{stat.title}</p>
              <p className={`text-2xl font-bold ${darkMode ? 'text-white' : 'text-slate-900'}`}>{stat.value}</p>
              <p className={`text-xs ${darkMode ? 'text-slate-500' : 'text-slate-500'}`}>{stat.subtitle}</p>
            </div>
          </Card>
        ))}
      </div>

      <Card className={`p-6 ${darkMode ? 'bg-slate-800 border-slate-700' : 'bg-white'}`}>
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-6">
          <div>
            <h2 className={`text-xl font-semibold ${darkMode ? 'text-white' : 'text-slate-900'}`}>
              Daily Check-In
            </h2>
            <p className={darkMode ? 'text-slate-400' : 'text-slate-600'}>
              Rate each factor from 0 (low/comfortable) to 10 (very intense/challenging).
            </p>
          </div>
          <div className="flex gap-3">
            <button
              onClick={handleReset}
              disabled={isSubmitting}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg border text-sm font-medium ${
                darkMode
                  ? 'border-slate-600 text-slate-200 hover:bg-slate-700'
                  : 'border-slate-200 text-slate-700 hover:bg-slate-50'
              } ${isSubmitting ? 'opacity-60 cursor-not-allowed' : ''}`}
            >
              <RefreshCw className="w-4 h-4" />
              Reset sliders
            </button>
            <button
              onClick={handleAssessment}
              disabled={isSubmitting}
              className={`px-5 py-2 rounded-lg font-semibold text-white transition-all ${
                isSubmitting
                  ? 'bg-orange-300 cursor-not-allowed'
                  : 'bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600'
              }`}
            >
              {isSubmitting ? 'Calculating...' : 'Calculate Well-Being'}
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {FEATURE_GROUPS.map((group) => (
            <div key={group.title} className="space-y-4">
              <h3 className={`text-sm font-semibold uppercase tracking-wide ${
                darkMode ? 'text-slate-300' : 'text-slate-600'
              }`}>
                {group.title}
              </h3>
              <div className="space-y-4">
                {group.items.map((item) => (
                  <div key={item.key} className="space-y-2">
                    <div className="flex items-center justify-between text-sm">
                      <span className={darkMode ? 'text-slate-200' : 'text-slate-800'}>{item.label}</span>
                      <span className="font-semibold text-orange-500">{inputs[item.key]}</span>
                    </div>
                    <input
                      type="range"
                      min={0}
                      max={10}
                      step={1}
                      value={inputs[item.key]}
                      onChange={(e) => handleSliderChange(item.key, e.target.value)}
                      className="w-full accent-orange-500"
                    />
                    <p className={`text-xs ${darkMode ? 'text-slate-400' : 'text-slate-500'}`}>
                      {item.description}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </Card>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <Card className={`p-6 ${darkMode ? 'bg-slate-800 border-slate-700' : 'bg-white'}`}>
          <h3 className={`text-lg font-semibold mb-4 ${darkMode ? 'text-white' : 'text-slate-900'}`}>
            Assessment Summary
          </h3>
          {currentAnalysis ? (
            <div className="space-y-4">
              <div className="flex flex-col gap-2">
                <span className={`text-sm uppercase tracking-wide ${darkMode ? 'text-slate-400' : 'text-slate-500'}`}>
                  Model Verdict
                </span>
                <div className="flex items-center gap-3">
                  <span className="text-4xl font-bold text-orange-500">
                    {currentAnalysis.score?.toFixed ? currentAnalysis.score.toFixed(1) : currentAnalysis.score || '--'}
                  </span>
                  <div>
                    <p className={`text-xl font-semibold ${darkMode ? 'text-white' : 'text-slate-900'}`}>
                      {verdict?.label || currentAnalysis.label || '—'}
                    </p>
                    <p className={darkMode ? 'text-slate-400' : 'text-slate-600'}>
                      {verdict?.subtitle || 'Status unavailable'}
                      {verdict?.rawStatus !== undefined && (
                        <span className="block text-xs mt-1">
                          Raw model status: {String(verdict.rawStatus ?? '') || '—'}
                        </span>
                      )}
                    </p>
                  </div>
                </div>
              </div>

              {probabilityEntries.length > 0 && (
                <div>
                  <p className={`text-sm font-medium mb-2 ${darkMode ? 'text-slate-200' : 'text-slate-800'}`}>
                    Model Confidence
                  </p>
                  <div className="space-y-3">
                    {probabilityEntries.map(({ key, score, label }) => (
                      <div key={key}>
                        <div className="flex justify-between text-xs mb-1">
                          <span className={darkMode ? 'text-slate-400' : 'text-slate-600'}>
                            {label}
                          </span>
                          <span className="font-semibold">{(score * 100).toFixed(1)}%</span>
                        </div>
                        <div className={`h-2 rounded-full ${darkMode ? 'bg-slate-700' : 'bg-slate-200'}`}>
                          <div
                            className="h-2 rounded-full bg-gradient-to-r from-orange-500 to-amber-500"
                            style={{ width: `${Math.min(100, score * 100)}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <p className={`text-sm font-semibold mb-2 ${darkMode ? 'text-slate-200' : 'text-slate-800'}`}>
                    Signals spotted
                  </p>
                  <ul className="space-y-2">
                    {(currentAnalysis.factors || []).map((factor) => (
                      <li key={factor} className={`text-sm ${darkMode ? 'text-slate-300' : 'text-slate-600'}`}>
                        • {factor}
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <p className={`text-sm font-semibold mb-2 ${darkMode ? 'text-slate-200' : 'text-slate-800'}`}>
                    Recommended next steps
                  </p>
                  <ul className="space-y-2">
                    {(currentAnalysis.recommendations || []).map((tip) => (
                      <li key={tip} className={`text-sm ${darkMode ? 'text-slate-300' : 'text-slate-600'}`}>
                        • {tip}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          ) : (
            <p className={darkMode ? 'text-slate-400' : 'text-slate-600'}>
              Move the sliders and run the assessment to unlock insights tailored to you.
            </p>
          )}
        </Card>

        <Card className={`p-6 ${darkMode ? 'bg-slate-800 border-slate-700' : 'bg-white'}`}>
          <h3 className={`text-lg font-semibold mb-4 ${darkMode ? 'text-white' : 'text-slate-900'}`}>
            Recent Checkpoints
          </h3>
          {history.length === 0 ? (
            <p className={darkMode ? 'text-slate-400' : 'text-slate-600'}>
              No assessments logged yet. Each calculation automatically saves a snapshot for trend tracking.
            </p>
          ) : (
            <div className="space-y-4">
              {history.map((entry) => {
                const data = entry.analysis_data || {};
                return (
                  <div
                    key={entry.id || entry.generated_at}
                    className={`p-4 rounded-xl border ${darkMode ? 'border-slate-700 bg-slate-900/40' : 'border-slate-200 bg-slate-50'}`}
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <p className={`text-sm font-semibold ${darkMode ? 'text-white' : 'text-slate-900'}`}>
                          {data.label || 'Stress check'}
                        </p>
                        <p className={`text-xs ${darkMode ? 'text-slate-500' : 'text-slate-600'}`}>
                          {entry.generated_at
                            ? new Date(entry.generated_at).toLocaleString()
                            : '—'}
                        </p>
                      </div>
                      <span className="text-lg font-bold text-orange-500">
                        {data.score?.toFixed ? data.score.toFixed(1) : data.score || '--'}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
};

export default MentalWellBeing;