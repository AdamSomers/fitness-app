import { useEffect, useState } from 'react';
import { getPlans, createPlan, updatePlan, archivePlan, planChat, extractPlan, generateExamples } from '../api';

export default function Plans() {
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [mode, setMode] = useState('list'); // list | create | modify
  const [planToModify, setPlanToModify] = useState(null);

  // Chat state
  const [chatMessages, setChatMessages] = useState([]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);

  // Proposed plan
  const [proposed, setProposed] = useState(null);
  const [extracting, setExtracting] = useState(false);

  // Examples
  const [examples, setExamples] = useState(null);
  const [examplesLoading, setExamplesLoading] = useState(false);

  const fetchPlans = () => {
    getPlans().then(p => { setPlans(p || []); setLoading(false); }).catch(() => setLoading(false));
  };

  useEffect(() => { fetchPlans(); }, []);

  const resetChat = () => {
    setMode('list');
    setChatMessages([]);
    setChatInput('');
    setProposed(null);
    setExamples(null);
    setPlanToModify(null);
  };

  const sendMessage = async () => {
    if (!chatInput.trim() || chatLoading) return;
    const newMessages = [...chatMessages, { role: 'user', content: chatInput }];
    setChatMessages(newMessages);
    setChatInput('');
    setChatLoading(true);

    try {
      const result = await planChat(newMessages, planToModify?.id || null);
      setChatMessages([...newMessages, { role: 'assistant', content: result.reply }]);
    } catch (e) {
      setChatMessages([...newMessages, { role: 'assistant', content: `Error: ${e.message}` }]);
    }
    setChatLoading(false);
  };

  const handleExtract = async () => {
    setExtracting(true);
    try {
      const result = await extractPlan(chatMessages);
      setProposed(result);
    } catch (e) {
      alert('Error extracting plan: ' + e.message);
    }
    setExtracting(false);
  };

  const handleShowExamples = async () => {
    if (!proposed) return;
    setExamplesLoading(true);
    try {
      const result = await generateExamples(proposed.name, proposed.description);
      setExamples(result.workouts || []);
    } catch (e) {
      alert('Error generating examples: ' + e.message);
    }
    setExamplesLoading(false);
  };

  const handleSavePlan = async () => {
    if (!proposed) return;
    try {
      if (mode === 'modify' && planToModify) {
        await updatePlan(planToModify.id, {
          name: proposed.name,
          description: proposed.description,
        });
      } else {
        await createPlan({
          name: proposed.name,
          description: proposed.description,
        });
      }
      resetChat();
      fetchPlans();
    } catch (e) {
      alert('Error saving plan: ' + e.message);
    }
  };

  const handleArchive = async (planId) => {
    try {
      await archivePlan(planId);
      fetchPlans();
    } catch (e) {
      alert('Error archiving plan: ' + e.message);
    }
  };

  if (loading) return <div className="text-gray-500">Loading...</div>;

  // Chat mode (create or modify)
  if (mode === 'create' || mode === 'modify') {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-gray-900">
          {mode === 'create' ? 'Create New Plan' : `Modify Plan: ${planToModify?.name}`}
        </h1>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Chat column */}
          <div className="lg:col-span-2 space-y-4">
            <p className="text-sm font-medium text-gray-700">Chat with your coach to {mode === 'create' ? 'design' : 'modify'} a plan</p>

            {mode === 'modify' && planToModify && (
              <details className="bg-gray-50 border border-gray-200 rounded-lg">
                <summary className="px-4 py-2 cursor-pointer text-sm font-medium text-gray-700">Original Plan</summary>
                <div className="px-4 pb-3 text-sm text-gray-600 whitespace-pre-wrap">{planToModify.description || 'No description'}</div>
              </details>
            )}

            {/* Messages */}
            <div className="space-y-3 min-h-[200px] max-h-[400px] overflow-y-auto">
              {chatMessages.map((msg, i) => (
                <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div className={`max-w-[80%] rounded-lg px-4 py-2 text-sm ${
                    msg.role === 'user' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-800'
                  }`}>
                    <div className="whitespace-pre-wrap">{msg.content}</div>
                  </div>
                </div>
              ))}
              {chatLoading && (
                <div className="flex justify-start">
                  <div className="bg-gray-100 rounded-lg px-4 py-2 text-sm text-gray-500">Thinking...</div>
                </div>
              )}
            </div>

            {/* Input */}
            <div className="flex gap-2">
              <input
                type="text"
                value={chatInput}
                onChange={e => setChatInput(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && sendMessage()}
                placeholder={mode === 'create' ? 'Describe what you want to achieve...' : 'Describe what you want to change...'}
                className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <button onClick={sendMessage} disabled={chatLoading || !chatInput.trim()}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 text-sm font-medium">
                Send
              </button>
            </div>
          </div>

          {/* Actions column */}
          <div className="space-y-4">
            <p className="text-sm font-medium text-gray-700">Actions</p>

            {chatMessages.length >= 4 && (
              <button onClick={handleExtract} disabled={extracting}
                className="w-full px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 text-sm font-medium">
                {extracting ? 'Extracting...' : mode === 'modify' ? 'Extract Updated Plan' : 'Extract Plan from Conversation'}
              </button>
            )}

            <button onClick={resetChat}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50">
              Cancel
            </button>

            {/* Proposed plan */}
            {proposed && (
              <div className="border-t border-gray-200 pt-4 space-y-3">
                <p className="text-sm font-medium text-gray-700">{mode === 'modify' ? 'Updated Plan' : 'Proposed Plan'}</p>
                <div>
                  <p className="text-sm"><strong>Name:</strong> {proposed.name}</p>
                  <p className="text-xs font-medium text-gray-500 mt-2">Description:</p>
                  <div className="bg-gray-50 border border-gray-200 rounded p-2 text-sm text-gray-700 whitespace-pre-wrap max-h-48 overflow-y-auto">
                    {proposed.description}
                  </div>
                </div>

                <button onClick={handleShowExamples} disabled={examplesLoading}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-50">
                  {examplesLoading ? 'Generating...' : 'Show Example Workouts'}
                </button>

                <button onClick={handleSavePlan}
                  className="w-full px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm font-medium">
                  {mode === 'modify' ? 'Save Changes' : 'Save Plan'}
                </button>
              </div>
            )}
          </div>
        </div>

        {/* Example workouts */}
        {examples && examples.length > 0 && (
          <div className="border-t border-gray-200 pt-6">
            <h2 className="text-lg font-semibold text-gray-800 mb-2">Example Workouts</h2>
            <p className="text-sm text-gray-500 mb-4">
              These are examples of what workouts in this plan might look like. They won't be saved.
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {examples.map((w, i) => (
                <details key={i} className="bg-white border border-gray-200 rounded-lg" open={i < 2}>
                  <summary className="px-4 py-2 cursor-pointer text-sm font-medium text-gray-800">{w.title}</summary>
                  <ul className="px-4 pb-3 space-y-0.5">
                    {(w.exercises || []).map((ex, j) => <li key={j} className="text-sm text-gray-700">- {ex}</li>)}
                  </ul>
                </details>
              ))}
            </div>
          </div>
        )}
      </div>
    );
  }

  // List mode
  const activePlans = plans.filter(p => p.is_active);
  const archivedPlans = plans.filter(p => !p.is_active);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Training Plans</h1>
        <button onClick={() => setMode('create')}
          className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm font-medium">
          Create New Plan
        </button>
      </div>

      {plans.length === 0 ? (
        <div className="bg-gray-100 border border-gray-200 rounded-lg p-4 text-gray-600">
          No plans yet. Create your first plan to get started!
        </div>
      ) : (
        <>
          {activePlans.length > 0 && (
            <div>
              <h2 className="text-lg font-semibold text-gray-800 mb-3">Active Plans</h2>
              <div className="space-y-3">
                {activePlans.map(plan => (
                  <div key={plan.id} className="bg-white border border-gray-200 rounded-lg p-4">
                    <h3 className="font-semibold text-gray-900">{plan.name}</h3>
                    <p className="text-sm text-gray-600 mt-1 whitespace-pre-wrap">{plan.description || 'No description'}</p>
                    <div className="flex gap-3 mt-3">
                      <button onClick={() => { setPlanToModify(plan); setMode('modify'); }}
                        className="px-3 py-1.5 border border-gray-300 rounded text-sm text-gray-700 hover:bg-gray-50">
                        Modify
                      </button>
                      <button onClick={() => handleArchive(plan.id)}
                        className="px-3 py-1.5 border border-gray-300 rounded text-sm text-gray-700 hover:bg-gray-50">
                        Archive
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {archivedPlans.length > 0 && (
            <div>
              <h2 className="text-lg font-semibold text-gray-800 mb-3">Archived Plans</h2>
              <div className="space-y-3">
                {archivedPlans.map(plan => (
                  <div key={plan.id} className="bg-white border border-gray-200 rounded-lg p-4 opacity-60">
                    <h3 className="font-semibold text-gray-900 line-through">{plan.name}</h3>
                    <p className="text-sm text-gray-600 mt-1">{plan.description || 'No description'}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
