import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  BrainCircuit,
  Calendar,
  CheckCircle2,
  Download,
  Loader2,
  XCircle,
} from 'lucide-react';
import { api } from '@/services/api';
import { AssessmentResultsResponse } from '@/types';
import { Badge, Button, Card } from '@/components/ui/primitives';

export function AssessmentDetailsPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
  const [results, setResults] = useState<AssessmentResultsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const id = Number(sessionId);
    if (!sessionId || !Number.isInteger(id) || id <= 0) {
      setError('Invalid assessment session ID.');
      setLoading(false);
      return;
    }

    let active = true;
    setLoading(true);
    setError(null);
    api
      .getAssessmentResults(id)
      .then((res) => {
        if (active) setResults(res);
      })
      .catch((err: any) => {
        if (active) setError(err.message || 'Could not load assessment session details.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [sessionId]);

  const handleDownloadPdf = async () => {
    if (!results) return;
    setDownloading(true);
    try {
      await api.downloadAssessmentPdf(results.session.id);
    } catch (err: any) {
      setError(err.message || 'Failed to download PDF report.');
    } finally {
      setDownloading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-7 w-7 animate-spin text-blue-600" />
      </div>
    );
  }

  if (error || !results) {
    return (
      <Card className="p-8 max-w-xl mx-auto text-center space-y-4 border-rose-300 dark:border-rose-500/30">
        <AlertCircle className="h-9 w-9 mx-auto text-rose-500" />
        <h2 className="text-lg font-bold">Unable to Load Assessment Details</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          {error || 'Assessment session not found.'}
        </p>
        <div className="flex justify-center gap-3">
          <Button variant="outline" onClick={() => navigate('/app/history')}>
            <ArrowLeft className="h-4 w-4" /> Back to Assessment History
          </Button>
          <Link to="/app/assessment">
            <Button>New Assessment</Button>
          </Link>
        </div>
      </Card>
    );
  }

  const { session, skill_results, question_review } = results;
  const initQ = session.initial_questions_answered ?? session.questions_answered;
  const follQ = session.followup_questions_answered ?? 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <Button variant="ghost" size="sm" onClick={() => navigate('/app/history')}>
              <ArrowLeft className="h-4 w-4" /> Assessment History
            </Button>
            <Badge variant="green">Completed</Badge>
          </div>
          <h1 className="text-2xl font-bold tracking-tight">
            Assessment Session #{session.id} Details
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
            <Calendar className="h-3.5 w-3.5" />
            Completed {session.completed_at ? new Date(session.completed_at).toLocaleString() : new Date(session.started_at).toLocaleString()}
          </p>
        </div>

        <div className="flex flex-wrap gap-2.5">
          <Button variant="outline" onClick={handleDownloadPdf} disabled={downloading}>
            {downloading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
            Download PDF Report
          </Button>
          <Link to="/app/reports">
            <Button>Open Report Center</Button>
          </Link>
        </div>
      </div>

      {/* KPI Summary Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-4">
          <p className="text-xs text-slate-500">Overall Score</p>
          <p className="text-2xl font-extrabold text-blue-600 dark:text-blue-400 mt-1">
            {session.overall_score}%
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-slate-500">Questions Answered</p>
          <p className="text-2xl font-bold mt-1">{session.questions_answered}</p>
          <p className="text-[11px] text-slate-400">
            {initQ} initial + {follQ} adaptive follow-up
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-slate-500">Correct Answers</p>
          <p className="text-2xl font-bold text-emerald-600 dark:text-emerald-400 mt-1">
            {session.correct_answers}
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-slate-500">Incorrect Answers</p>
          <p className="text-2xl font-bold text-rose-600 dark:text-rose-400 mt-1">
            {session.incorrect_answers}
          </p>
        </Card>
      </div>

      {/* Performance Summary */}
      <Card className="p-5 bg-gradient-to-br from-blue-600/5 to-violet-600/5 border-blue-500/20 space-y-1.5">
        <h2 className="font-bold text-sm flex items-center gap-2">
          <BrainCircuit className="h-4 w-4 text-blue-500" /> Performance Summary
        </h2>
        <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-300">
          Assessed {skill_results.length} skill(s) ({(session.selected_skills || []).join(', ')}) across {session.questions_answered} adaptive questions ({initQ} initial, {follQ} follow-up), achieving {session.overall_score}% overall accuracy.
        </p>
      </Card>

      {/* Skill-wise Breakdown */}
      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
        {skill_results.map((sr) => (
          <Card key={sr.skill_name} className="p-5 space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h3 className="font-bold text-base">{sr.skill_name}</h3>
              <div className="flex items-center gap-1.5">
                <Badge variant="blue">{sr.proficiency_level}</Badge>
                {sr.evidence_sufficiency && (
                  <Badge
                    variant={
                      sr.evidence_sufficiency === 'Sufficient'
                        ? 'green'
                        : sr.evidence_sufficiency === 'Limited'
                        ? 'amber'
                        : 'red'
                    }
                  >
                    {sr.evidence_sufficiency}
                  </Badge>
                )}
              </div>
            </div>

            <div className="text-xs text-slate-500 space-y-1">
              <p>
                Accuracy: <strong className="text-emerald-600 dark:text-emerald-400">{sr.correct_count} correct</strong>
                {' • '}
                <strong className="text-rose-600 dark:text-rose-400">{sr.incorrect_count ?? (sr.questions_asked - sr.correct_count)} incorrect</strong>
                {' '}({sr.raw_accuracy}%)
              </p>
              <p>
                Difficulty-Weighted Score: <strong className="text-slate-800 dark:text-slate-100">{sr.proficiency_score}%</strong>
              </p>
              <p>
                Confidence: <strong className="text-violet-600 dark:text-violet-400">{sr.confidence_label} ({sr.confidence_score}%)</strong>
              </p>
            </div>

            {sr.topic_breakdown && Object.keys(sr.topic_breakdown).length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {Object.entries(sr.topic_breakdown).map(([topic, stats]) => (
                  <span
                    key={topic}
                    className="text-[11px] px-2 py-0.5 rounded bg-slate-100 dark:bg-navy-950 text-slate-600 dark:text-slate-300"
                  >
                    {topic}: {stats.correct}/{stats.total} ({stats.accuracy}%)
                  </span>
                ))}
              </div>
            )}

            {sr.strengths.length > 0 && (
              <p className="text-xs text-emerald-600 dark:text-emerald-400">
                Strengths: {sr.strengths.join(', ')}
              </p>
            )}
            {sr.improvements.length > 0 && (
              <p className="text-xs text-amber-600 dark:text-amber-400">
                Areas Requiring Improvement: {sr.improvements.join(', ')}
              </p>
            )}
            {sr.recommendation && (
              <p className="text-[11px] text-slate-500 pt-2 border-t border-slate-200/60 dark:border-slate-800">
                {sr.recommendation}
              </p>
            )}
          </Card>
        ))}
      </div>

      {/* Question Review & Explanations */}
      <Card className="p-6 space-y-4">
        <h2 className="font-bold text-lg">Question-by-Question Evidence &amp; Explanations</h2>
        <div className="space-y-3">
          {question_review.map((qr, i) => (
            <div
              key={qr.question_id}
              className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-semibold text-slate-500">
                  Q{i + 1} • {qr.skill_name} • {qr.topic} ({qr.difficulty})
                </span>
                {qr.is_correct ? (
                  <Badge variant="green">
                    <CheckCircle2 className="h-3 w-3" /> Correct
                  </Badge>
                ) : (
                  <Badge variant="red">
                    <XCircle className="h-3 w-3" /> Incorrect
                  </Badge>
                )}
              </div>
              <p className="text-sm font-medium">{qr.question_text}</p>
              <p className="text-xs text-slate-500">
                Your answer:{' '}
                <span className="font-medium text-slate-800 dark:text-slate-200">
                  {qr.selected_answer}
                </span>
                {!qr.is_correct && (
                  <>
                    {' '}• Correct:{' '}
                    <span className="font-medium text-emerald-600 dark:text-emerald-400">
                      {qr.correct_answer}
                    </span>
                  </>
                )}
              </p>
              <p className="text-xs text-slate-600 dark:text-slate-400 bg-slate-50 dark:bg-navy-950 p-2.5 rounded-lg">
                {qr.explanation}
              </p>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
