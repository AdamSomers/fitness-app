import { useEffect, useState } from 'react';
import { getProfile, updateProfile } from '../api';

export default function Profile() {
  const [form, setForm] = useState({ goals: '', equipment: '', injuries: '', preferences: '' });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    getProfile().then(p => {
      if (p) setForm(p);
      setLoading(false);
    });
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setSaved(false);
    try {
      await updateProfile(form);
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (e) {
      alert('Error saving profile: ' + e.message);
    }
    setSaving(false);
  };

  if (loading) return <div className="text-gray-500">Loading...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Your Profile</h1>
        <p className="text-gray-600 mt-1">This information is sent to the AI with every request to personalize your workouts.</p>
      </div>

      <div className="space-y-4">
        <Field
          label="Goals"
          value={form.goals}
          onChange={v => setForm({ ...form, goals: v })}
          placeholder="e.g., Build strength, lose fat, improve mobility, recomp during paternity leave"
        />
        <Field
          label="Available Equipment"
          value={form.equipment}
          onChange={v => setForm({ ...form, equipment: v })}
          placeholder="e.g., Squat rack, flat bench, adjustable dumbbells (up to 50 lbs), pull-up bar"
        />
        <Field
          label="Injuries / Limitations"
          value={form.injuries}
          onChange={v => setForm({ ...form, injuries: v })}
          placeholder="e.g., Lower back sensitivity - avoid heavy deadlifts without warmup, no overhead pressing"
        />
        <Field
          label="Preferences"
          value={form.preferences}
          onChange={v => setForm({ ...form, preferences: v })}
          placeholder="e.g., Prefer compound movements, like supersets, morning workouts, A/B/C split"
        />
      </div>

      <div className="flex items-center gap-4">
        <button
          onClick={handleSave}
          disabled={saving}
          className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 font-medium"
        >
          {saving ? 'Saving...' : 'Save Profile'}
        </button>
        {saved && <span className="text-green-600 font-medium">Profile saved!</span>}
      </div>
    </div>
  );
}

function Field({ label, value, onChange, placeholder }) {
  return (
    <div>
      <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
      <textarea
        value={value}
        onChange={e => onChange(e.target.value)}
        placeholder={placeholder}
        rows={3}
        className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
      />
    </div>
  );
}
