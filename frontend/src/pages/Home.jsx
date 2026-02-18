import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getProfile, getPlans, getHistory } from '../api';

export default function Home() {
  const [profile, setProfile] = useState(null);
  const [plans, setPlans] = useState([]);
  const [todaySession, setTodaySession] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      getProfile().catch(() => null),
      getPlans(true).catch(() => []),
      getHistory({ start_date: new Date().toISOString().split('T')[0], end_date: new Date().toISOString().split('T')[0], limit: 1 }).catch(() => []),
    ]).then(([p, pl, sessions]) => {
      setProfile(p);
      setPlans(pl || []);
      setTodaySession(sessions?.[0] || null);
      setLoading(false);
    });
  }, []);

  if (loading) return <div className="text-gray-500">Loading...</div>;

  const hasProfile = profile && (profile.goals || profile.equipment);
  const hasPlans = plans.length > 0;

  return (
    <div className="space-y-8">
      <h1 className="text-3xl font-bold text-gray-900">Fitness AI Trainer</h1>

      {/* Getting started guide */}
      {(!hasProfile || !hasPlans) && (
        <div>
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Getting Started</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StepCard
              step={1}
              title="Profile"
              done={hasProfile}
              description={hasProfile ? 'Your goals and equipment are set up.' : 'Tell us your goals, equipment, and any limitations.'}
              linkTo="/profile"
              linkLabel="Create Profile"
            />
            <StepCard
              step={2}
              title="Plan"
              done={hasPlans}
              enabled={hasProfile}
              description={hasPlans ? 'You have an active training plan.' : 'Create a training plan to guide your workouts.'}
              linkTo="/plans"
              linkLabel="Create Plan"
            />
            <StepCard
              step={3}
              title="Generate"
              done={false}
              enabled={hasProfile && hasPlans}
              description="Generate personalized workouts based on your plan."
              linkTo="/generate"
              linkLabel="Generate Workout"
            />
            <StepCard
              step={4}
              title="Log"
              done={false}
              enabled={false}
              description="Record what you did and track your progress."
            />
          </div>
        </div>
      )}

      {/* Today's status */}
      <div>
        <h2 className="text-xl font-semibold text-gray-800 mb-4">Today's Status</h2>
        {todaySession ? (
          <div className={`rounded-lg p-4 ${todaySession.status === 'completed' ? 'bg-green-50 border border-green-200' : 'bg-blue-50 border border-blue-200'}`}>
            <p className={`font-medium ${todaySession.status === 'completed' ? 'text-green-800' : 'text-blue-800'}`}>
              {todaySession.status === 'completed'
                ? `Workout complete: ${todaySession.title || 'Workout'}${todaySession.plan_name ? ` (${todaySession.plan_name})` : ''}`
                : `You have a planned workout: ${todaySession.title || 'Workout'}${todaySession.plan_name ? ` (${todaySession.plan_name})` : ''}`
              }
            </p>
            <Link
              to={todaySession.status === 'completed' ? '/history' : '/log'}
              className="inline-block mt-2 text-sm font-medium text-blue-600 hover:text-blue-800"
            >
              {todaySession.status === 'completed' ? 'View History' : 'Log Workout'} &rarr;
            </Link>
          </div>
        ) : (
          <div className="rounded-lg p-4 bg-gray-100 border border-gray-200">
            {hasProfile && hasPlans ? (
              <>
                <p className="text-gray-700">No workout planned for today.</p>
                <Link to="/generate" className="inline-block mt-2 text-sm font-medium text-blue-600 hover:text-blue-800">
                  Generate Workout &rarr;
                </Link>
              </>
            ) : (
              <p className="text-gray-700">Complete the setup steps above to generate your first workout.</p>
            )}
          </div>
        )}
      </div>

      {/* Active plans */}
      <div>
        <h2 className="text-xl font-semibold text-gray-800 mb-4">Your Training Plans</h2>
        {plans.length > 0 ? (
          <div className="space-y-3">
            {plans.map(plan => (
              <div key={plan.id} className="bg-white rounded-lg border border-gray-200 p-4">
                <h3 className="font-semibold text-gray-900">{plan.name}</h3>
                {plan.description && (
                  <p className="text-sm text-gray-600 mt-1">
                    {plan.description.length > 200 ? plan.description.slice(0, 200) + '...' : plan.description}
                  </p>
                )}
              </div>
            ))}
            <Link to="/plans" className="inline-block text-sm font-medium text-blue-600 hover:text-blue-800">
              Manage Plans &rarr;
            </Link>
          </div>
        ) : hasProfile ? (
          <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
            <p className="text-yellow-800">You don't have any training plans yet.</p>
            <p className="text-sm text-yellow-700 mt-1">A training plan helps the AI generate appropriate workouts for your goals.</p>
            <Link to="/plans" className="inline-block mt-2 text-sm font-medium text-blue-600 hover:text-blue-800">
              Create Your First Plan &rarr;
            </Link>
          </div>
        ) : (
          <div className="bg-gray-100 border border-gray-200 rounded-lg p-4">
            <p className="text-gray-600">Create your profile first, then set up a training plan.</p>
          </div>
        )}
      </div>
    </div>
  );
}

function StepCard({ step, title, done, enabled = true, description, linkTo, linkLabel }) {
  const borderColor = done ? 'border-green-300 bg-green-50' : enabled ? 'border-red-300 bg-red-50' : 'border-gray-200 bg-gray-50';

  return (
    <div className={`rounded-lg border-2 p-4 ${borderColor}`}>
      <div className="flex items-center gap-2 mb-2">
        {done ? (
          <span className="text-green-600 font-bold">&#10003;</span>
        ) : (
          <span className="text-gray-400 font-bold">{step}</span>
        )}
        <h3 className="font-semibold text-gray-900">Step {step}: {title}</h3>
      </div>
      <p className="text-sm text-gray-600">{description}</p>
      {linkTo && enabled && !done && (
        <Link to={linkTo} className="inline-block mt-2 text-sm font-medium text-blue-600 hover:text-blue-800">
          {linkLabel} &rarr;
        </Link>
      )}
    </div>
  );
}
