import { useEffect, useState } from 'react';
import { CheckCircle2, Loader2, Save } from 'lucide-react';
import { useAuth } from '@/context/AuthContext';
import { api } from '@/services/api';
import { Button, Card, Input } from '@/components/ui/primitives';

export function ProfilePage() {
  const { user, profile, refreshMe } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [collegeName, setCollegeName] = useState(user?.college_name || '');
  const [headline, setHeadline] = useState(profile?.headline || '');
  const [branch, setBranch] = useState(profile?.branch || '');
  const [gradYear, setGradYear] = useState(profile?.graduation_year ? String(profile.graduation_year) : '');
  const [bio, setBio] = useState(profile?.bio || '');
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    setFullName(user?.full_name || '');
    setCollegeName(user?.college_name || '');
    setHeadline(profile?.headline || '');
    setBranch(profile?.branch || '');
    setGradYear(profile?.graduation_year ? String(profile.graduation_year) : '');
    setBio(profile?.bio || '');
  }, [user, profile]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSaved(false);
    try {
      await api.updateProfile({
        full_name: fullName,
        college_name: collegeName,
        headline,
        branch,
        graduation_year: gradYear ? Number(gradYear) : null,
        bio,
      });
      await refreshMe();
      setSaved(true);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Student Profile</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Manage your academic and career profile information.
        </p>
      </div>

      {saved && (
        <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-500/10 border border-emerald-200 dark:border-emerald-500/30 text-sm text-emerald-700 dark:text-emerald-300 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4" /> Profile updated successfully.
        </div>
      )}

      <Card className="p-6">
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <div className="space-y-1">
              <label className="text-xs font-semibold uppercase text-slate-500">Full Name</label>
              <Input value={fullName} onChange={(e) => setFullName(e.target.value)} required />
            </div>
            <div className="space-y-1">
              <label className="text-xs font-semibold uppercase text-slate-500">Email</label>
              <Input value={user?.email || ''} disabled className="opacity-60" />
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div className="space-y-1">
              <label className="text-xs font-semibold uppercase text-slate-500">College / University</label>
              <Input value={collegeName} onChange={(e) => setCollegeName(e.target.value)} />
            </div>
            <div className="space-y-1">
              <label className="text-xs font-semibold uppercase text-slate-500">Branch / Specialization</label>
              <Input placeholder="B.Tech AI & ML" value={branch} onChange={(e) => setBranch(e.target.value)} />
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div className="space-y-1">
              <label className="text-xs font-semibold uppercase text-slate-500">Headline</label>
              <Input placeholder="Aspiring ML Engineer" value={headline} onChange={(e) => setHeadline(e.target.value)} />
            </div>
            <div className="space-y-1">
              <label className="text-xs font-semibold uppercase text-slate-500">Graduation Year</label>
              <Input type="number" placeholder="2026" value={gradYear} onChange={(e) => setGradYear(e.target.value)} />
            </div>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-semibold uppercase text-slate-500">Bio</label>
            <textarea
              rows={3}
              value={bio}
              onChange={(e) => setBio(e.target.value)}
              className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 p-3 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/60"
            />
          </div>

          <Button type="submit" disabled={saving}>
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save Profile
          </Button>
        </form>
      </Card>
    </div>
  );
}
