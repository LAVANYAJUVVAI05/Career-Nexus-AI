import { useState } from 'react';
import { CheckCircle2, KeyRound, Loader2 } from 'lucide-react';
import { useTheme } from '@/context/ThemeContext';
import { api } from '@/services/api';
import { Button, Card, Input } from '@/components/ui/primitives';

export function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmNewPassword, setConfirmNewPassword] = useState('');
  const [pwSaving, setPwSaving] = useState(false);
  const [pwFeedback, setPwFeedback] = useState<{ type: 'success' | 'error'; msg: string } | null>(null);

  const handleThemeSelect = async (next: 'light' | 'dark') => {
    setTheme(next);
    try {
      await api.updateProfile({ preferred_theme: next });
    } catch {
      // localStorage already updated
    }
  };

  const handlePasswordUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwFeedback(null);
    if (newPassword !== confirmNewPassword) {
      setPwFeedback({ type: 'error', msg: 'New passwords do not match.' });
      return;
    }
    setPwSaving(true);
    try {
      await api.updatePassword({
        current_password: currentPassword,
        new_password: newPassword,
        confirm_new_password: confirmNewPassword,
      });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmNewPassword('');
      setPwFeedback({ type: 'success', msg: 'Password updated successfully.' });
    } catch (err: any) {
      setPwFeedback({ type: 'error', msg: err.message || 'Could not update password.' });
    } finally {
      setPwSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Customize your workspace appearance and account security.
        </p>
      </div>

      <Card className="p-6 space-y-4">
        <div>
          <h3 className="font-bold text-base">Appearance Theme</h3>
          <p className="text-xs text-slate-500">Select light or dark mode. Your choice is persisted automatically.</p>
        </div>
        <div className="flex gap-3">
          <Button
            variant={theme === 'dark' ? 'primary' : 'outline'}
            onClick={() => handleThemeSelect('dark')}
          >
            Deep Navy (Dark)
          </Button>
          <Button
            variant={theme === 'light' ? 'primary' : 'outline'}
            onClick={() => handleThemeSelect('light')}
          >
            Near White (Light)
          </Button>
        </div>
      </Card>

      <Card className="p-6 space-y-4">
        <div className="flex items-center gap-2">
          <KeyRound className="h-4 w-4 text-blue-500" />
          <h3 className="font-bold text-base">Update Password</h3>
        </div>

        {pwFeedback && (
          <div
            className={`p-3 rounded-xl border text-xs flex items-center gap-2 ${
              pwFeedback.type === 'success'
                ? 'bg-emerald-50 dark:bg-emerald-500/10 border-emerald-200 dark:border-emerald-500/30 text-emerald-700 dark:text-emerald-300'
                : 'bg-rose-50 dark:bg-rose-500/10 border-rose-200 dark:border-rose-500/30 text-rose-700 dark:text-rose-300'
            }`}
          >
            {pwFeedback.type === 'success' && <CheckCircle2 className="h-4 w-4" />}
            <span>{pwFeedback.msg}</span>
          </div>
        )}

        <form onSubmit={handlePasswordUpdate} className="space-y-3">
          <div className="space-y-1">
            <label className="text-xs font-semibold uppercase text-slate-500">Current Password</label>
            <Input
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              required
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-semibold uppercase text-slate-500">New Password</label>
            <Input
              type="password"
              placeholder="Min. 8 characters"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              required
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-semibold uppercase text-slate-500">Confirm New Password</label>
            <Input
              type="password"
              value={confirmNewPassword}
              onChange={(e) => setConfirmNewPassword(e.target.value)}
              required
            />
          </div>
          <Button type="submit" disabled={pwSaving}>
            {pwSaving ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Update Password'}
          </Button>
        </form>
      </Card>
    </div>
  );
}
