import { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { getPlans, getQueuedWorkout, parseWorkoutLog, completeWorkout, createAdhocWorkout, generateFeedback } from '../api';

export default function LogWorkout() {
  const location = useLocation();
  const initialPlanId = location.state?.planId || null;

  const [plans, setPlans] = useState([]);
  const [selectedPlanId, setSelectedPlanId] = useState(null);
  const [queued, setQueued] = useState(null);
  const [queuedExercises, setQueuedExercises] = useState([]);
  const [useQueued, setUseQueued] = useState(true);
  const [workoutTitle, setWorkoutTitle] = useState('Workout');
  const [freeform, setFreeform] = useState('');
  const [parsing, setParsing] = useState(false);
  const [parsed, setParsed] = useState(null);
  const [editedExercises, setEditedExercises] = useState('');
  const [notes, setNotes] = useState('');
  const [duration, setDuration] = useState(0);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState(null);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getPlans(true).then(pl => {
      setPlans(pl || []);
      if (initialPlanId) {
        setSelectedPlanId(initialPlanId);
      } else if (pl?.length > 0) {
        setSelectedPlanId(pl[0].id);
      }
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedPlanId) return;
    getQueuedWorkout(selectedPlanId).then(q => {
      setQueued(q);
      if (q) {
        setWorkoutTitle(q.title || 'Workout');
        const exercises = q.planned_exercises || [];
        setQueuedExercises(exercises);
        setFreeform(exercises.map(e => e.text).join('\n'));
        setUseQueued(true);
      } else {
        setQueuedExercises([]);
        setUseQueued(false);
        setFreeform('');
      }
      setParsed(null);
      setFeedback(null);
      setSaved(false);
    }).catch(() => {
      setQueued(null);
      setQueuedExercises([]);
    });
  }, [selectedPlanId]);

  const handleParse = async () => {
    if (!freeform.trim()) return;
    setParsing(true);
    setError(null);
    try {
      const planned = useQueued ? queuedExercises.map(e => e.text) : [];
      const result = await parseWorkoutLog(freeform, planned);
      setParsed(result);
      setEditedExercises(result.exercises.join('\n'));
      setNotes(result.notes || '');
    } catch (e) {
      setError(e.message);
    }
    setParsing(false);
  };

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    try {
      const exercises = editedExercises.split('\n').filter(l => l.trim());
      let session;

      if (useQueued && queued) {
        session = await completeWorkout(queued.id, {
          exercises,
          notes,
          duration_minutes: duration > 0 ? duration : null,
        });
      } else {
        session = await createAdhocWorkout({
          exercises,
          title: workoutTitle,
          plan_id: selectedPlanId,
          notes,
          duration_minutes: duration > 0 ? duration : null,
        });
      }

      setSaved(true);
      setParsed(null);

      // Try to get feedback
      try {
        const fb = await generateFeedback(session.id);
        setFeedback(fb.feedback);
      } catch {
        // Feedback is optional
      }
    } catch (e) {
      setError(e.message);
    }
    setSaving(false);
  };

  if (loading) return <div className="text-gray-500">Loading...</div>;

  if (plans.length === 0) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-bold text-gray-900">Log Workout</h1>
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
          <p className="text-yellow-800">Please create a plan first.</p>
          <a href="/plans" className="text-sm text-blue-600 hover:text-blue-800 mt-2 inline-block">Go to Plans &rarr;</a>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Log Workout</h1>

      {saved && (
        <div className="bg-green-50 border border-green-200 rounded-lg p-4">
          <p className="text-green-800 font-medium">Workout logged!</p>
          {feedback && (
            <div className="mt-3">
              <h3 className="font-semibold text-gray-800">Coach Feedback</h3>
              <p className="text-sm text-gray-700 mt-1">{feedback}</p>
            </div>
          )}
        </div>
      )}

      {/* Plan selection */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Select a plan</label>
        <select
          value={selectedPlanId || ''}
          onChange={e => setSelectedPlanId(Number(e.target.value))}
          className="w-full md:w-64 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          {plans.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
      </div>

      {/* Queued workout info */}
      {queued && (
        <div>
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-sm text-blue-800">
            Queued workout: <strong>{queued.title || 'Workout'}</strong>
          </div>

          <details className="mt-2 bg-gray-50 border border-gray-200 rounded-lg">
            <summary className="px-4 py-2 cursor-pointer text-sm font-medium text-gray-700">View queued workout</summary>
            <ul className="px-4 pb-3 space-y-1">
              {queuedExercises.map((ex, i) => <li key={i} className="text-sm text-gray-700">- {ex.text}</li>)}
            </ul>
          </details>

          <div className="mt-3 flex gap-4">
            <label className="flex items-center gap-2 text-sm">
              <input type="radio" checked={useQueued} onChange={() => { setUseQueued(true); setFreeform(queuedExercises.map(e => e.text).join('\n')); }} />
              Log queued workout
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input type="radio" checked={!useQueued} onChange={() => { setUseQueued(false); setFreeform(''); }} />
              Log something else
            </label>
          </div>
        </div>
      )}

      {/* Workout title */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Workout title</label>
        <input
          type="text"
          value={workoutTitle}
          onChange={e => setWorkoutTitle(e.target.value)}
          className="w-full md:w-64 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      {/* Freeform input */}
      <div>
        <h2 className="text-lg font-semibold text-gray-800 mb-1">What did you do?</h2>
        {useQueued && queued ? (
          <p className="text-sm text-gray-500 mb-2">The queued workout has been pre-filled. Edit as needed to match what you actually did.</p>
        ) : (
          <p className="text-sm text-gray-500 mb-2">Enter your workout - exercises, notes, comments, anything.</p>
        )}
        <textarea
          value={freeform}
          onChange={e => setFreeform(e.target.value)}
          placeholder="DL 3x5 @ 155&#10;Bench 3x8 @ 95&#10;Felt strong today"
          rows={8}
          className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      <button
        onClick={handleParse}
        disabled={parsing || !freeform.trim()}
        className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 font-medium"
      >
        {parsing ? 'Parsing...' : 'Parse Workout'}
      </button>

      {error && <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-red-800 text-sm">{error}</div>}

      {/* Parsed results */}
      {parsed && (
        <div className="border-t border-gray-200 pt-6 space-y-4">
          <h2 className="text-lg font-semibold text-gray-800">Confirm Workout</h2>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Exercises (edit if needed, one per line)</label>
            <textarea
              value={editedExercises}
              onChange={e => setEditedExercises(e.target.value)}
              rows={8}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Duration (minutes)</label>
              <input
                type="number"
                value={duration}
                onChange={e => setDuration(Number(e.target.value))}
                min={0}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Notes</label>
              <textarea
                value={notes}
                onChange={e => setNotes(e.target.value)}
                placeholder="How did it feel? Any observations?"
                rows={3}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>

          <button
            onClick={handleSave}
            disabled={saving}
            className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 font-medium"
          >
            {saving ? 'Saving...' : 'Save Workout'}
          </button>
        </div>
      )}
    </div>
  );
}
