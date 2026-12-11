import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, Download, Eye, History, Loader2 } from 'lucide-react';
import { api } from '@/services/api';
import { Badge, Button, Card } from '@/components/ui/primitives';

export function AssessmentHistoryPage() {
  const navigate = useNavigate();
  const [sessions, setSessions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getAssessmentHistory()
      .then((res) => setSessions(res.sessions || []))
      .catch((err: any) => setError(err.message || 'Failed to load assessment history.'))
      .finally(() => setLoading(false));
  }, []);

  const handleDownloadPdf = async (sessionId: number) => {
    setDownloadingId(sessionId);
    setError(null);
    try {
      await api.downloadAssessmentPdf(sessionId);
    } catch (err: any) {
      setError(err.message || 'Failed to download PDF report.');
    } finally {
      setDownloadingId(null);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-7 w-7 animate-spin text-blue-600" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Assessment History</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Track your adaptive assessment progress and inspect past session results.
          </p>
        </div>
        <Link to="/app/assessment">
          <Button size="sm">New Assessment</Button>
        </Link>
      </div>

      {error && (
        <Card className="p-4 border-rose-300 dark:border-rose-500/30 text-sm text-rose-600 dark:text-rose-400 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </Card>
      )}

      {sessions.length === 0 ? (
        <Card className="p-10 text-center space-y-3">
          <History className="h-9 w-9 mx-auto text-slate-400" />
          <p className="text-sm text-slate-500">No assessment sessions recorded yet.</p>
          <Link to="/app/assessment">
            <Button size="sm">Start Your First Assessment</Button>
          </Link>
        </Card>
      ) : (
        <div className="space-y-4">
          {sessions.map((s) => (
            <Card key={s.id} className="p-5 space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-bold">Session #{s.id}</span>
                    <Badge variant={s.status === 'completed' ? 'green' : 'amber'}>
                      {s.status.toUpperCase()}
                    </Badge>
                    <span className="text-xs text-slate-400">
                      {new Date(s.started_at).toLocaleString()}
                    </span>
                  </div>
                  <p className="text-xs text-slate-500 mt-1">
                    Skills: {(s.selected_skills || []).join(', ')} • {s.questions_answered} questions answered
                  </p>
                </div>

                <div className="flex items-center gap-2.5">
                  <span className="text-lg font-extrabold text-blue-600 dark:text-blue-400 mr-2">
                    {s.overall_score}%
                  </span>
                  {s.status === 'completed' && (
                    <>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => navigate(`/app/history/${s.id}`)}
                      >
                        <Eye className="h-3.5 w-3.5" /> Details
                      </Button>
                      <Button
                        size="sm"
                        onClick={() => handleDownloadPdf(s.id)}
                        disabled={downloadingId === s.id}
                      >
                        {downloadingId === s.id ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <Download className="h-3.5 w-3.5" />
                        )}
                        PDF
                      </Button>
                    </>
                  )}
                </div>
              </div>

              {s.skill_results?.length > 0 && (
                <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-200/70 dark:border-slate-800">
                  {s.skill_results.map((sr: any) => (
                    <Badge key={sr.skill_name} variant="neutral">
                      {sr.skill_name}: {sr.proficiency_level} ({sr.proficiency_score}%) • {sr.confidence_label}
                    </Badge>
                  ))}
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
