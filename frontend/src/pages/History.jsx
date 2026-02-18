import { useEffect, useState } from 'react';
import { getHistory, getPlans, parseImportText, importWorkoutsBatch } from '../api';

function formatDate(d) {
  return new Date(d + 'T00:00:00').toISOString().split('T')[0];
}

function todayStr() {
  return new Date().toISOString().split('T')[0];
}

function thirtyDaysAgo() {
  const d = new Date();
  d.setDate(d.getDate() - 30);
  return d.toISOString().split('T')[0];
}

export default function History() {
  const [sessions, setSessions] = useState([]);
  const [plans, setPlans] = useState([]);
  const [startDate, setStartDate] = useState(thirtyDaysAgo());
  const [endDate, setEndDate] = useState(todayStr());
  const [statusFilter, setStatusFilter] = useState('');
  const [planFilter, setPlanFilter] = useState('');
  const [loading, setLoading] = useState(true);

  // Import state
  const [importMode, setImportMode] = useState(false);
  const [importText, setImportText] = useState('');
  const [importDrafts, setImportDrafts] = useState([]);
  const [importPlanId, setImportPlanId] = useState(null);
  const [importParsing, setImportParsing] = useState(false);
  const [importSaving, setImportSaving] = useState(false);

  useEffect(() => {
    getPlans().then(p => setPlans(p || [])).catch(() => {});
  }, []);

  useEffect(() => {
    fetchHistory();
  }, [startDate, endDate, statusFilter, planFilter]);

  const fetchHistory = async () => {
    setLoading(true);
    try {
      const params = { start_date: startDate, end_date: endDate, limit: 50 };
      if (statusFilter) params.status = statusFilter;
      if (planFilter) params.plan_id = planFilter;
      const data = await getHistory(params);
      setSessions(data || []);
    } catch {
      setSessions([]);
    }
    setLoading(false);
  };

  const handleParseImport = async () => {
    if (!importText.trim()) return;
    setImportParsing(true);
    try {
      const result = await parseImportText(importText);
      setImportDrafts(result.workouts || []);
    } catch (e) {
      alert('Error parsing: ' + e.message);
    }
    setImportParsing(false);
  };

  const handleImportAll = async () => {
    if (!importPlanId) {
      alert('Select a plan first');
      return;
    }
    setImportSaving(true);
    try {
      const result = await importWorkoutsBatch(importDrafts, importPlanId);
      alert(`Imported ${result.imported} workout(s)` + (result.errors?.length ? `. Errors: ${result.errors.join(', ')}` : ''));
      setImportMode(false);
      setImportDrafts([]);
      setImportText('');
      fetchHistory();
    } catch (e) {
      alert('Error: ' + e.message);
    }
    setImportSaving(false);
  };

  const removeDraft = (idx) => {
    setImportDrafts(prev => prev.filter((_, i) => i !== idx));
  };

  const updateDraft = (idx, field, value) => {
    setImportDrafts(prev => prev.map((d, i) => i === idx ? { ...d, [field]: value } : d));
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Workout History</h1>

      {/* Filters */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div>
          <label className="block text-xs font-medium text-gray-500 mb-1">From</label>
          <input type="date" value={startDate} onChange={e => setStartDate(e.target.value)}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-500 mb-1">To</label>
          <input type="date" value={endDate} onChange={e => setEndDate(e.target.value)}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-500 mb-1">Status</label>
          <select value={statusFilter} onChange={e => setStatusFilter(e.target.value)}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
            <option value="">All</option>
            <option value="completed">Completed</option>
            <option value="planned">Planned</option>
            <option value="skipped">Skipped</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-500 mb-1">Plan</label>
          <select value={planFilter} onChange={e => setPlanFilter(e.target.value)}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
            <option value="">All plans</option>
            {plans.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        </div>
      </div>

      {/* Sessions list */}
      {loading ? (
        <p className="text-gray-500">Loading...</p>
      ) : sessions.length === 0 ? (
        <div className="bg-gray-100 border border-gray-200 rounded-lg p-4 text-gray-600">No workouts found for this period.</div>
      ) : (
        <div className="space-y-2">
          <p className="text-sm font-medium text-gray-700">{sessions.length} workouts found</p>
          {sessions.map(s => <SessionCard key={s.id} session={s} />)}
        </div>
      )}

      {/* Import section */}
      <div className="border-t border-gray-200 pt-6">
        <h2 className="text-lg font-semibold text-gray-800 mb-3">Add Workout History</h2>

        {!importMode ? (
          <button onClick={() => { setImportMode(true); setImportDrafts([]); }}
            className="px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50">
            Import Workouts
          </button>
        ) : importDrafts.length === 0 ? (
          <div className="space-y-3">
            <textarea
              value={importText}
              onChange={e => setImportText(e.target.value)}
              placeholder={"Thursday Jan 15 2025\nDuration 1h5m\nDL 3x5 @ 155\nDBBench 3x10 @ 40s\n..."}
              rows={10}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <div className="flex gap-3">
              <button onClick={handleParseImport} disabled={importParsing || !importText.trim()}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 text-sm font-medium">
                {importParsing ? 'Parsing...' : 'Parse Workouts'}
              </button>
              <button onClick={() => { setImportMode(false); setImportText(''); }}
                className="px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50">
                Cancel
              </button>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-sm text-blue-800">
              Found {importDrafts.length} workout(s). Review and edit before importing.
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Assign to plan</label>
              <select value={importPlanId || ''} onChange={e => setImportPlanId(Number(e.target.value))}
                className="w-full md:w-64 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
                <option value="">Select a plan</option>
                {plans.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
            </div>

            {importDrafts.map((draft, i) => (
              <div key={i} className="bg-white border border-gray-200 rounded-lg p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="font-medium text-gray-800">Workout {i + 1}: {draft.title} - {draft.date}</h3>
                  <button onClick={() => removeDraft(i)} className="text-sm text-red-600 hover:text-red-800">Remove</button>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-gray-500 mb-1">Date</label>
                    <input type="date" value={draft.date || ''} onChange={e => updateDraft(i, 'date', e.target.value)}
                      className="w-full border border-gray-300 rounded px-2 py-1 text-sm" />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-500 mb-1">Title</label>
                    <input type="text" value={draft.title || ''} onChange={e => updateDraft(i, 'title', e.target.value)}
                      className="w-full border border-gray-300 rounded px-2 py-1 text-sm" />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-500 mb-1">
                      Duration (min){draft.duration_estimated ? ' (estimated)' : ''}
                    </label>
                    <input type="number" value={draft.duration_minutes || 0}
                      onChange={e => updateDraft(i, 'duration_minutes', Number(e.target.value) || null)}
                      className="w-full border border-gray-300 rounded px-2 py-1 text-sm" />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-500 mb-1">Exercises (one per line)</label>
                  <textarea
                    value={(draft.exercises || []).join('\n')}
                    onChange={e => updateDraft(i, 'exercises', e.target.value.split('\n').filter(l => l.trim()))}
                    rows={4}
                    className="w-full border border-gray-300 rounded px-2 py-1 text-sm font-mono"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-500 mb-1">Notes</label>
                  <input type="text" value={draft.notes || ''} onChange={e => updateDraft(i, 'notes', e.target.value)}
                    className="w-full border border-gray-300 rounded px-2 py-1 text-sm" />
                </div>
              </div>
            ))}

            <div className="flex gap-3">
              <button onClick={handleImportAll} disabled={importSaving || !importPlanId}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 text-sm font-medium">
                {importSaving ? 'Importing...' : 'Import All'}
              </button>
              <button onClick={() => { setImportMode(false); setImportDrafts([]); setImportText(''); }}
                className="px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50">
                Cancel
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function SessionCard({ session }) {
  const [open, setOpen] = useState(false);
  const statusIcon = { completed: '\u2705', planned: '\uD83D\uDCCB', skipped: '\u23ED\uFE0F' };
  const exercises = session.actual_exercises?.length > 0 ? session.actual_exercises : session.planned_exercises || [];
  const planDisplay = session.plan_name ? ` - ${session.plan_name}` : '';

  return (
    <div className="bg-white border border-gray-200 rounded-lg">
      <button
        onClick={() => setOpen(!open)}
        className="w-full text-left px-4 py-3 flex items-center justify-between hover:bg-gray-50"
      >
        <span className="text-sm font-medium text-gray-800">
          {statusIcon[session.status] || ''} {session.date} - {session.title || 'Workout'}{planDisplay} ({session.status})
        </span>
        <svg className={`w-4 h-4 text-gray-400 transition-transform ${open ? 'rotate-180' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>
      {open && (
        <div className="px-4 pb-3 border-t border-gray-100 space-y-2 mt-2">
          {session.duration_minutes && <p className="text-sm text-gray-600"><strong>Duration:</strong> {session.duration_minutes} min</p>}
          {session.notes && <p className="text-sm text-gray-600"><strong>Notes:</strong> {session.notes}</p>}
          {session.user_context && <p className="text-sm text-gray-600"><strong>Context:</strong> {session.user_context}</p>}

          {session.actual_exercises?.length > 0 && (
            <div>
              <p className="text-sm font-medium text-gray-700">Actual Exercises:</p>
              <ul className="space-y-0.5">
                {session.actual_exercises.map((ex, i) => <li key={i} className="text-sm text-gray-700">- {ex.text}</li>)}
              </ul>
            </div>
          )}

          {session.actual_exercises?.length === 0 && session.planned_exercises?.length > 0 && (
            <div>
              <p className="text-sm font-medium text-gray-700">Planned Exercises:</p>
              <ul className="space-y-0.5">
                {session.planned_exercises.map((ex, i) => <li key={i} className="text-sm text-gray-700">- {ex.text}</li>)}
              </ul>
            </div>
          )}

          {session.llm_reasoning && (
            <details className="mt-2 bg-gray-50 rounded p-2">
              <summary className="text-xs text-gray-500 cursor-pointer">Trainer's reasoning</summary>
              <p className="text-sm text-gray-600 mt-1">{session.llm_reasoning}</p>
            </details>
          )}
        </div>
      )}
    </div>
  );
}
