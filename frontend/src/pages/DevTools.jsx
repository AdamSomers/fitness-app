import { useEffect, useState, useRef } from 'react';
import { getPlans, exportData, validateImport, importData, simulateRollout } from '../api';

function todayStr() {
  return new Date().toISOString().split('T')[0];
}

export default function DevTools() {
  const [plans, setPlans] = useState([]);

  useEffect(() => {
    getPlans(true).then(p => setPlans(p || [])).catch(() => {});
  }, []);

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dev Tools</h1>
        <p className="text-sm text-gray-500">Testing and development utilities</p>
      </div>

      <ExportImportSection />
      <hr className="border-gray-200" />
      <SimulationSection plans={plans} />
    </div>
  );
}

function ExportImportSection() {
  const [tab, setTab] = useState('export'); // export | import
  const [exportPreview, setExportPreview] = useState(null);
  const [exporting, setExporting] = useState(false);

  // Import state
  const [importFileData, setImportFileData] = useState(null);
  const [validation, setValidation] = useState(null);
  const [conflictResolutions, setConflictResolutions] = useState({});
  const [importResult, setImportResult] = useState(null);
  const [importing, setImporting] = useState(false);
  const fileInputRef = useRef(null);

  const handleExport = async () => {
    setExporting(true);
    try {
      const result = await exportData();
      setExportPreview(result.data);
    } catch (e) {
      alert('Error: ' + e.message);
    }
    setExporting(false);
  };

  const handleDownload = () => {
    if (!exportPreview) return;
    const blob = new Blob([exportPreview], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'fitness_data_export.json';
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      const data = JSON.parse(text);
      setImportFileData(data);

      const result = await validateImport(data);
      setValidation(result);

      // Default all conflicts to "overwrite"
      const defaults = {};
      for (const c of result.conflicts || []) {
        let key = '';
        if (c.entity_type === 'profile') key = 'profile';
        else if (c.entity_type === 'plan') key = `plan:${c.existing_name}`;
        else {
          const d = c.imported_data?.date || '';
          const t = c.imported_data?.title || 'Workout';
          key = `session:${d}:${t}`;
        }
        defaults[key] = 'overwrite';
      }
      setConflictResolutions(defaults);
    } catch (err) {
      alert('Invalid JSON file: ' + err.message);
    }
  };

  const handleImport = async () => {
    if (!importFileData) return;
    setImporting(true);
    try {
      const result = await importData(importFileData, conflictResolutions);
      setImportResult(result);
      setImportFileData(null);
      setValidation(null);
    } catch (e) {
      alert('Error: ' + e.message);
    }
    setImporting(false);
  };

  const cancelImport = () => {
    setImportFileData(null);
    setValidation(null);
    setConflictResolutions({});
    setImportResult(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  return (
    <div>
      <h2 className="text-lg font-semibold text-gray-800 mb-3">Data Export/Import</h2>

      <div className="flex gap-2 mb-4">
        <button onClick={() => setTab('export')}
          className={`px-4 py-1.5 rounded text-sm font-medium ${tab === 'export' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700'}`}>
          Export
        </button>
        <button onClick={() => setTab('import')}
          className={`px-4 py-1.5 rounded text-sm font-medium ${tab === 'import' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700'}`}>
          Import
        </button>
      </div>

      {tab === 'export' && (
        <div className="space-y-3">
          <p className="text-sm text-gray-600">Export all data (profile, plans, workouts) as JSON for backup or migration.</p>
          <button onClick={handleExport} disabled={exporting}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 text-sm font-medium">
            {exporting ? 'Exporting...' : 'Generate Export'}
          </button>
          {exportPreview && (
            <div className="space-y-2">
              <textarea value={exportPreview} readOnly rows={12}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-xs font-mono bg-gray-50" />
              <button onClick={handleDownload}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm font-medium">
                Download JSON
              </button>
            </div>
          )}
        </div>
      )}

      {tab === 'import' && (
        <div className="space-y-4">
          <p className="text-sm text-gray-600">Import data from a JSON export file.</p>

          <input ref={fileInputRef} type="file" accept=".json"
            onChange={handleFileUpload}
            className="block text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100" />

          {importResult && (
            <div className="bg-green-50 border border-green-200 rounded-lg p-4 text-sm">
              <p className="font-medium text-green-800">Import Complete:</p>
              <ul className="text-green-700 mt-1 space-y-0.5">
                <li>Profiles: {importResult.profiles_imported}</li>
                <li>Plans: {importResult.plans_imported} imported, {importResult.plans_skipped} skipped</li>
                <li>Sessions: {importResult.sessions_imported} imported, {importResult.sessions_skipped} skipped</li>
                <li>Exercises: {importResult.exercises_imported}</li>
              </ul>
              {importResult.errors?.length > 0 && (
                <div className="mt-2 text-red-700">
                  {importResult.errors.map((e, i) => <p key={i}>{e}</p>)}
                </div>
              )}
            </div>
          )}

          {validation && (
            <div className="space-y-4">
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-sm text-blue-800">
                <strong>Import Summary:</strong>
                <ul className="mt-1 space-y-0.5">
                  <li>Profile: {validation.summary?.has_profile ? 'Yes' : 'No'}</li>
                  <li>Plans: {validation.summary?.plans_count || 0}</li>
                  <li>Sessions: {validation.summary?.sessions_count || 0}</li>
                  <li>Conflicts: {validation.summary?.conflicts_count || 0}</li>
                </ul>
              </div>

              {!validation.valid && (
                <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-sm text-red-800">
                  {validation.errors.map((e, i) => <p key={i}>{e}</p>)}
                </div>
              )}

              {validation.conflicts?.length > 0 && (
                <div className="space-y-3">
                  <p className="text-sm font-medium text-yellow-800 bg-yellow-50 border border-yellow-200 rounded-lg p-3">
                    {validation.conflicts.length} conflict(s) detected. Choose how to handle each:
                  </p>
                  {validation.conflicts.map((c, i) => {
                    let key = '';
                    if (c.entity_type === 'profile') key = 'profile';
                    else if (c.entity_type === 'plan') key = `plan:${c.existing_name}`;
                    else {
                      const d = c.imported_data?.date || '';
                      const t = c.imported_data?.title || 'Workout';
                      key = `session:${d}:${t}`;
                    }

                    return (
                      <details key={i} className="bg-white border border-gray-200 rounded-lg">
                        <summary className="px-4 py-2 cursor-pointer text-sm font-medium text-gray-800">
                          {c.entity_type}: {c.existing_name}
                        </summary>
                        <div className="px-4 pb-3 space-y-2">
                          <div className="grid grid-cols-2 gap-4">
                            <div>
                              <p className="text-xs font-medium text-gray-500">Existing</p>
                              <pre className="text-xs bg-gray-50 rounded p-2 overflow-auto">{JSON.stringify(c.existing_data, null, 2)}</pre>
                            </div>
                            <div>
                              <p className="text-xs font-medium text-gray-500">Importing</p>
                              <pre className="text-xs bg-gray-50 rounded p-2 overflow-auto">{JSON.stringify(c.imported_data, null, 2)}</pre>
                            </div>
                          </div>
                          <div className="flex gap-4">
                            <label className="flex items-center gap-2 text-sm">
                              <input type="radio" checked={conflictResolutions[key] === 'overwrite'}
                                onChange={() => setConflictResolutions(prev => ({ ...prev, [key]: 'overwrite' }))} />
                              Overwrite existing
                            </label>
                            <label className="flex items-center gap-2 text-sm">
                              <input type="radio" checked={conflictResolutions[key] === 'skip'}
                                onChange={() => setConflictResolutions(prev => ({ ...prev, [key]: 'skip' }))} />
                              Skip (keep existing)
                            </label>
                          </div>
                        </div>
                      </details>
                    );
                  })}
                </div>
              )}

              {validation.valid && (
                <div className="flex gap-3">
                  <button onClick={handleImport} disabled={importing}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 text-sm font-medium">
                    {importing ? 'Importing...' : 'Import Data'}
                  </button>
                  <button onClick={cancelImport}
                    className="px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50">
                    Cancel
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function SimulationSection({ plans }) {
  const [selectedPlanId, setSelectedPlanId] = useState(null);
  const [numWorkouts, setNumWorkouts] = useState(7);
  const [startDate, setStartDate] = useState(todayStr());
  const [simulating, setSimulating] = useState(false);
  const [progress, setProgress] = useState(0);
  const [workouts, setWorkouts] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (plans.length > 0 && !selectedPlanId) setSelectedPlanId(plans[0].id);
  }, [plans]);

  const handleSimulate = async () => {
    if (!selectedPlanId) return;
    setSimulating(true);
    setError(null);
    setWorkouts(null);
    try {
      const result = await simulateRollout(selectedPlanId, numWorkouts, startDate);
      setWorkouts(result.workouts || []);
    } catch (e) {
      setError(e.message);
    }
    setSimulating(false);
  };

  if (plans.length === 0) {
    return (
      <div>
        <h2 className="text-lg font-semibold text-gray-800 mb-3">Plan Rollout Simulation</h2>
        <p className="text-sm text-gray-500">Set up a profile and plan first to use this feature.</p>
      </div>
    );
  }

  const selectedPlan = plans.find(p => p.id === selectedPlanId);

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-lg font-semibold text-gray-800">Plan Rollout Simulation</h2>
        <p className="text-sm text-gray-500 mt-1">
          Generate a sequence of workouts to see how a plan evolves over time. Each workout is generated
          with context of previous workouts as if they were completed. This doesn't save anything.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div>
          <label className="block text-xs font-medium text-gray-500 mb-1">Plan</label>
          <select value={selectedPlanId || ''} onChange={e => setSelectedPlanId(Number(e.target.value))}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
            {plans.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-500 mb-1">Number of workouts</label>
          <input type="number" value={numWorkouts} onChange={e => setNumWorkouts(Number(e.target.value))}
            min={1} max={30}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-500 mb-1">Start date</label>
          <input type="date" value={startDate} onChange={e => setStartDate(e.target.value)}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
        </div>
      </div>

      <button onClick={handleSimulate} disabled={simulating}
        className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 text-sm font-medium">
        {simulating ? 'Generating...' : 'Generate Rollout'}
      </button>

      {error && <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-red-800 text-sm">{error}</div>}

      {workouts && workouts.length > 0 && (
        <div className="border-t border-gray-200 pt-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold text-gray-800">Rollout Preview: {selectedPlan?.name}</h3>
            <span className="text-sm text-gray-500">{workouts.length} workouts</span>
          </div>

          {workouts.map((w, i) => (
            <details key={i} className="bg-white border border-gray-200 rounded-lg" open={i < 3}>
              <summary className="px-4 py-2 cursor-pointer text-sm font-medium text-gray-800">
                Day {i + 1}: {w.date} - {w.title}
              </summary>
              <div className="px-4 pb-3">
                {w.reasoning && <p className="text-sm text-gray-500 italic mb-2">{w.reasoning}</p>}
                <ul className="space-y-0.5">
                  {w.exercises.map((ex, j) => <li key={j} className="text-sm text-gray-700">- {ex}</li>)}
                </ul>
              </div>
            </details>
          ))}

          <button onClick={() => setWorkouts(null)}
            className="px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50">
            Clear
          </button>
        </div>
      )}
    </div>
  );
}
