import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getPlans, getHistory, generateWorkout, queueWorkout } from '../api';

export default function GenerateWorkout() {
  const navigate = useNavigate();
  const [plans, setPlans] = useState([]);
  const [selectedPlanId, setSelectedPlanId] = useState(null);
  const [recentSessions, setRecentSessions] = useState([]);
  const [userContext, setUserContext] = useState('');
  const [generating, setGenerating] = useState(false);
  const [generated, setGenerated] = useState(null);
  const [editedTitle, setEditedTitle] = useState('');
  const [editedExercises, setEditedExercises] = useState('');
  const [queueing, setQueueing] = useState(false);
  const [justQueued, setJustQueued] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getPlans(true).then(pl => {
      setPlans(pl || []);
      if (pl?.length > 0) setSelectedPlanId(pl[0].id);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedPlanId) return;
    getHistory({ plan_id: selectedPlanId, status: 'completed', limit: 3 })
      .then(setRecentSessions)
      .catch(() => setRecentSessions([]));
  }, [selectedPlanId]);

  const handleGenerate = async () => {
    setGenerating(true);
    setError(null);
    setGenerated(null);
    try {
      const result = await generateWorkout(selectedPlanId, userContext);
      setGenerated(result);
      setEditedTitle(result.title);
      setEditedExercises(result.exercises.join('\n'));
    } catch (e) {
      setError(e.message);
    }
    setGenerating(false);
  };

  const handleQueue = async () => {
    setQueueing(true);
    try {
      await queueWorkout({
        plan_id: selectedPlanId,
        title: editedTitle,
        exercises: editedExercises.split('\n').filter(l => l.trim()),
        reasoning: generated.reasoning,
        user_context: userContext,
      });
      const plan = plans.find(p => p.id === selectedPlanId);
      setJustQueued(plan?.name || 'plan');
      setGenerated(null);
    } catch (e) {
      setError(e.message);
    }
    setQueueing(false);
  };

  const handleLogNow = async () => {
    setQueueing(true);
    try {
      await queueWorkout({
        plan_id: selectedPlanId,
        title: editedTitle,
        exercises: editedExercises.split('\n').filter(l => l.trim()),
        reasoning: generated.reasoning,
        user_context: userContext,
      });
      navigate('/log', { state: { planId: selectedPlanId } });
    } catch (e) {
      setError(e.message);
    }
    setQueueing(false);
  };

  if (loading) return <div className="text-gray-500">Loading...</div>;

  if (plans.length === 0) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-bold text-gray-900">Generate Workout</h1>
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
          <p className="text-yellow-800">Please create a plan first.</p>
          <a href="/plans" className="text-sm text-blue-600 hover:text-blue-800 mt-2 inline-block">Go to Plans &rarr;</a>
        </div>
      </div>
    );
  }

  const selectedPlan = plans.find(p => p.id === selectedPlanId);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Generate Workout</h1>

      {justQueued && (
        <div className="bg-green-50 border border-green-200 rounded-lg p-4">
          <p className="text-green-800 font-medium">Workout queued for {justQueued}!</p>
          <a href="/log" className="text-sm text-blue-600 hover:text-blue-800 mt-1 inline-block">Log your workout &rarr;</a>
        </div>
      )}

      {/* Plan selection */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Select a plan</label>
        <select
          value={selectedPlanId || ''}
          onChange={e => { setSelectedPlanId(Number(e.target.value)); setGenerated(null); setJustQueued(null); }}
          className="w-full md:w-64 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          {plans.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
      </div>

      {selectedPlan?.queued_session_id && !justQueued && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-sm text-blue-800">
          {selectedPlan.name} already has a queued workout. Queueing a new one will replace it.
        </div>
      )}

      {/* Recent workouts */}
      <div>
        <h2 className="text-lg font-semibold text-gray-800 mb-2">Recent Workouts</h2>
        {recentSessions.length > 0 ? (
          <div className="space-y-2">
            {recentSessions.map(s => (
              <SessionCard key={s.id} session={s} />
            ))}
          </div>
        ) : (
          <p className="text-sm text-gray-500">No completed workouts yet for this plan.</p>
        )}
        <a href="/history" className="text-sm text-blue-600 hover:text-blue-800 mt-2 inline-block">See more history &rarr;</a>
      </div>

      {/* Context input */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Any context for today?</label>
        <textarea
          value={userContext}
          onChange={e => setUserContext(e.target.value)}
          placeholder="e.g., 'Feeling tired', 'Want to focus on back', 'Only have 30 mins'"
          rows={2}
          className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      <button
        onClick={handleGenerate}
        disabled={generating}
        className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 font-medium"
      >
        {generating ? 'Generating...' : 'Generate Workout'}
      </button>

      {error && <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-red-800 text-sm">{error}</div>}

      {/* Generated workout */}
      {generated && (
        <div className="border-t border-gray-200 pt-6 space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Workout Title</label>
            <input
              type="text"
              value={editedTitle}
              onChange={e => setEditedTitle(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <p className="text-sm text-gray-500">Plan: {selectedPlan?.name}</p>

          {generated.reasoning && (
            <details className="bg-gray-50 border border-gray-200 rounded-lg" open>
              <summary className="px-4 py-2 cursor-pointer text-sm font-medium text-gray-700">Why this workout?</summary>
              <div className="px-4 pb-3 text-sm text-gray-600">{generated.reasoning}</div>
            </details>
          )}

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Exercises (edit if needed, one per line)</label>
            <textarea
              value={editedExercises}
              onChange={e => setEditedExercises(e.target.value)}
              rows={12}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="flex gap-3">
            <button
              onClick={handleQueue}
              disabled={queueing}
              className="px-5 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 disabled:opacity-50 font-medium"
            >
              Queue for later
            </button>
            <button
              onClick={handleLogNow}
              disabled={queueing}
              className="px-5 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 font-medium"
            >
              Log this workout
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

function SessionCard({ session }) {
  const [open, setOpen] = useState(false);
  const statusIcon = { completed: '\u2705', planned: '\uD83D\uDCCB', skipped: '\u23ED\uFE0F' };
  const exercises = session.actual_exercises?.length > 0 ? session.actual_exercises : session.planned_exercises || [];

  return (
    <div className="bg-white border border-gray-200 rounded-lg">
      <button
        onClick={() => setOpen(!open)}
        className="w-full text-left px-4 py-3 flex items-center justify-between hover:bg-gray-50"
      >
        <span className="text-sm font-medium text-gray-800">
          {statusIcon[session.status] || ''} {session.date} - {session.title || 'Workout'}
        </span>
        <svg className={`w-4 h-4 text-gray-400 transition-transform ${open ? 'rotate-180' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>
      {open && (
        <div className="px-4 pb-3 border-t border-gray-100">
          {session.duration_minutes && <p className="text-sm text-gray-600 mt-2"><strong>Duration:</strong> {session.duration_minutes} min</p>}
          {session.notes && <p className="text-sm text-gray-600 mt-1"><strong>Notes:</strong> {session.notes}</p>}
          {exercises.length > 0 && (
            <ul className="mt-2 space-y-1">
              {exercises.map((ex, i) => <li key={i} className="text-sm text-gray-700">- {ex.text}</li>)}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
