import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  AlertCircle,
  ArrowLeft,
  Award,
  BrainCircuit,
  Calendar,
  CheckCircle2,
  ChevronDown,
  Compass,
  Download,
  Eye,
  FileBarChart,
  GitCompare,
  Layers,
  Loader2,
  Map,
  Plus,
  Printer,
  Search,
  Sparkles,
  Target,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '@/services/api';
import { CareerReportSnapshot, CareerReportSummary } from '@/types';
import { Badge, Button, Card, ProgressBar } from '@/components/ui/primitives';

const REPORT_SECTIONS = [
  { id: 'sec-executive', label: 'Executive Summary' },
  { id: 'sec-readiness', label: 'Career Readiness' },
  { id: 'sec-assessment', label: 'Assessment' },
  { id: 'sec-skills', label: 'Verified Skills' },
  { id: 'sec-skill-results', label: 'Skill Results' },
  { id: 'sec-careers', label: 'Careers' },
  { id: 'sec-gaps', label: 'Skill Gaps' },
  { id: 'sec-roadmap', label: 'Roadmap' },
  { id: 'sec-actions', label: 'Recommendations' },
];

export function ReportsPage() {
  const [reports, setReports] = useState<CareerReportSummary[]>([]);
  const [completedSessions, setCompletedSessions] = useState<any[]>([]);
  const [selectedSessionId, setSelectedSessionId] = useState<string>('');
  const [activeReport, setActiveReport] = useState<{
    report: CareerReportSummary;
    snapshot: CareerReportSnapshot;
  } | null>(null);

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [openingId, setOpeningId] = useState<number | null>(null);
  const [downloadingId, setDownloadingId] = useState<number | null>(null);
  const [expandedSkills, setExpandedSkills] = useState<Record<string, boolean>>({});
  const [expandedRoadmap, setExpandedRoadmap] = useState<Record<string, boolean>>({});
  const [searchQuery, setSearchQuery] = useState('');
  const [sessionFilter, setSessionFilter] = useState<string>('all');
  const [error, setError] = useState<string | null>(null);

  const loadReports = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getReports();
      setReports(res.reports || []);
      const sessions = res.completed_sessions || [];
      setCompletedSessions(sessions);
      if (sessions.length > 0 && !selectedSessionId) {
        setSelectedSessionId(String(sessions[0].id));
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load reports.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReports();
  }, []);

  const handleGenerate = async () => {
    setGenerating(true);
    setError(null);
    try {
      const sid = selectedSessionId ? Number(selectedSessionId) : undefined;
      const res = await api.generateReport(sid, sid ? 'assessment' : 'career');
      setActiveReport({ report: res.report, snapshot: res.snapshot });
      await loadReports();
    } catch (err: any) {
      setError(err.message || 'Could not generate report snapshot.');
    } finally {
      setGenerating(false);
    }
  };

  const handleOpenReport = async (reportId: number) => {
    setOpeningId(reportId);
    setError(null);
    try {
      const res = await api.getReportDetail(reportId);
      setActiveReport({ report: res.report, snapshot: res.snapshot });
    } catch (err: any) {
      setError(err.message || 'Failed to open report.');
    } finally {
      setOpeningId(null);
    }
  };

  const handleDownloadPdf = async (reportId: number) => {
    setDownloadingId(reportId);
    setError(null);
    try {
      await api.downloadSavedReportPdf(reportId);
    } catch (err: any) {
      setError(err.message || 'Failed to download PDF report.');
    } finally {
      setDownloadingId(null);
    }
  };

  const scrollToSection = (id: string) => {
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  const sessionOptions = useMemo(() => {
    const ids = Array.from(
      new Set(reports.map((r) => r.session_id).filter((id): id is number => id != null))
    ).sort((a, b) => b - a);
    return ids;
  }, [reports]);

  const filteredReports = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return reports.filter((r) => {
      const matchesSession =
        sessionFilter === 'all' ||
        (sessionFilter === 'none' && r.session_id == null) ||
        String(r.session_id) === sessionFilter;
      const matchesQuery =
        !q ||
        r.title.toLowerCase().includes(q) ||
        (r.target_career_title || '').toLowerCase().includes(q) ||
        `#${r.id}`.includes(q) ||
        (r.session_id != null && `session #${r.session_id}`.includes(q));
      return matchesSession && matchesQuery;
    });
  }, [reports, searchQuery, sessionFilter]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-7 w-7 animate-spin text-blue-600" />
      </div>
    );
  }

  // Interactive Report Viewer
  if (activeReport) {
    const { report, snapshot } = activeReport;
    const ov = snapshot.overview;
    const perf = snapshot.assessment_performance;
    const chartSkills = (snapshot.verified_skills?.skills || []).slice(0, 8);

    return (
      <div className="space-y-6">
        {/* Top Action Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 print:hidden">
          <div className="flex items-center gap-3">
            <Button variant="outline" size="sm" onClick={() => setActiveReport(null)}>
              <ArrowLeft className="h-4 w-4" /> All Reports
            </Button>
            <div>
              <Badge variant="violet">Saved Snapshot #{report.id}</Badge>
              <h1 className="text-xl sm:text-2xl font-bold tracking-tight mt-0.5">
                {ov.report_title}
              </h1>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" size="sm" onClick={() => window.print()}>
              <Printer className="h-4 w-4" /> Print Preview
            </Button>
            <Button
              size="sm"
              onClick={() => handleDownloadPdf(report.id)}
              disabled={downloadingId === report.id}
            >
              {downloadingId === report.id ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Download className="h-4 w-4" />
              )}
              Download PDF
            </Button>
          </div>
        </div>

        {/* Clickable Section Navigation */}
        <Card className="p-2.5 flex flex-wrap gap-1.5 sticky top-16 z-20 backdrop-blur-md bg-white/90 dark:bg-navy-900/90 print:hidden">
          {REPORT_SECTIONS.map((sec) => (
            <button
              key={sec.id}
              type="button"
              onClick={() => scrollToSection(sec.id)}
              className="px-3 py-1.5 rounded-lg text-xs font-medium text-slate-600 dark:text-slate-300 hover:bg-blue-600/10 hover:text-blue-600 dark:hover:text-blue-400 transition"
            >
              {sec.label}
            </button>
          ))}
        </Card>

        {error && (
          <Card className="p-4 border-rose-300 dark:border-rose-500/30 text-sm text-rose-600 dark:text-rose-400">
            {error}
          </Card>
        )}

        {/* 1. Executive Summary & 2. Overall Career Readiness */}
        <section id="sec-executive" className="space-y-4 scroll-mt-32">
          <Card className="p-6 bg-gradient-to-br from-blue-600/10 via-transparent to-violet-600/10 border-blue-500/20 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-blue-600 dark:text-blue-400">
                  Career Nexus AI • 1. Executive Summary
                </p>
                <h2 className="text-xl font-bold mt-1">{ov.student.full_name}</h2>
                <p className="text-xs text-slate-500">
                  {ov.student.email} • {ov.student.college_name} • Generated{' '}
                  {new Date(ov.generated_at).toLocaleString()}
                </p>
              </div>
              <div className="text-left md:text-right">
                <p className="text-xs text-slate-500">Target Role</p>
                <p className="font-bold text-base text-violet-600 dark:text-violet-400">
                  {ov.target_career_title}
                </p>
              </div>
            </div>
            <p className="text-sm text-slate-700 dark:text-slate-300 leading-relaxed">
              {snapshot.executive_summary}
            </p>
          </Card>
        </section>

        <section id="sec-readiness" className="space-y-3 scroll-mt-32">
          <h2 className="text-sm font-bold uppercase tracking-wider text-slate-500">
            2. Overall Career Readiness
          </h2>
          <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
            <Card className="p-4 border-t-2 border-t-violet-500">
              <p className="text-xs text-slate-500">Career Readiness</p>
              <p className="text-2xl font-extrabold text-violet-600 dark:text-violet-400">
                {ov.career_readiness ?? ov.overall_score}%
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-xs text-slate-500">Assessment Score</p>
              <p className="text-2xl font-bold text-blue-600 dark:text-blue-400">
                {ov.overall_score}%
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-xs text-slate-500">Skills Assessed</p>
              <p className="text-2xl font-bold">{ov.skills_assessed_count}</p>
            </Card>
            <Card className="p-4">
              <p className="text-xs text-slate-500">Verified Skills</p>
              <p className="text-2xl font-bold text-emerald-600 dark:text-emerald-400">
                {ov.verified_skills_count}
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-xs text-slate-500">Provisional / Unverified</p>
              <p className="text-2xl font-bold text-amber-600 dark:text-amber-400">
                {ov.provisional_skills_count} / {ov.unverified_skills_count}
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-xs text-slate-500">Roadmap Progress</p>
              <p className="text-2xl font-bold text-blue-600 dark:text-blue-400">
                {ov.roadmap_completion_pct}%
              </p>
            </Card>
          </div>
        </section>

        {/* 3. Assessment Performance */}
        <section id="sec-assessment" className="space-y-4 scroll-mt-32">
          <Card className="p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-bold flex items-center gap-2">
                <BrainCircuit className="h-5 w-5 text-blue-500" /> 3. Assessment Performance
              </h2>
              {perf.session_id && (
                <div className="flex flex-wrap gap-1.5">
                  <Badge variant="blue">
                    Session #{perf.session_id} • {perf.correct_answers}/{perf.questions_answered} Correct
                  </Badge>
                  <Badge variant="violet">
                    {perf.initial_questions_answered ?? perf.questions_answered} Initial + {perf.followup_questions_answered ?? 0} Follow-up
                  </Badge>
                </div>
              )}
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200/70 dark:border-slate-800">
                <p className="text-slate-500">Total Answered</p>
                <p className="text-lg font-bold">{perf.questions_answered}</p>
              </div>
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200/70 dark:border-slate-800">
                <p className="text-slate-500">Initial / Follow-up</p>
                <p className="text-lg font-bold">
                  {perf.initial_questions_answered ?? perf.questions_answered} / {perf.followup_questions_answered ?? 0}
                </p>
              </div>
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200/70 dark:border-slate-800">
                <p className="text-slate-500">Correct / Incorrect</p>
                <p className="text-lg font-bold">
                  <span className="text-emerald-600">{perf.correct_answers}</span> /{' '}
                  <span className="text-rose-500">{perf.incorrect_answers}</span>
                </p>
              </div>
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200/70 dark:border-slate-800">
                <p className="text-slate-500">Overall Accuracy</p>
                <p className="text-lg font-bold text-blue-600 dark:text-blue-400">{perf.overall_score}%</p>
              </div>
            </div>
          </Card>
        </section>

        {/* 4. Verified Skills & Proficiency */}
        <section id="sec-skills" className="space-y-4 scroll-mt-32">
          <Card className="p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-bold flex items-center gap-2">
                <Award className="h-5 w-5 text-emerald-500" /> 4. Verified Skills &amp; Proficiency
              </h2>
              <div className="flex flex-wrap gap-1.5">
                {Object.entries(snapshot.verified_skills?.distribution || {}).map(([lvl, cnt]) => (
                  <Badge key={lvl} variant="neutral">
                    {lvl}: {cnt}
                  </Badge>
                ))}
              </div>
            </div>

            {chartSkills.length > 0 && (
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartSkills} margin={{ top: 8, right: 12, left: -16, bottom: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
                    <XAxis dataKey="skill_name" tick={{ fontSize: 11 }} angle={-15} textAnchor="end" interval={0} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="proficiency_score" name="Proficiency %" fill="#2563EB" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="confidence_score" name="Confidence %" fill="#7C3AED" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </Card>
        </section>

        {/* 5. Skill-wise Assessment Results */}
        <section id="sec-skill-results" className="space-y-4 scroll-mt-32">
          <Card className="p-6 space-y-4">
            <h2 className="text-lg font-bold">5. Skill-wise Assessment Results</h2>
            {snapshot.skill_results.length === 0 ? (
              <p className="text-sm text-slate-500">
                No completed skill assessment results attached to this report.
              </p>
            ) : (
              <div className="space-y-3">
                {snapshot.skill_results.map((sr) => {
                  const open = Boolean(expandedSkills[sr.skill_name]);
                  return (
                    <div
                      key={sr.skill_name}
                      className="rounded-xl border border-slate-200 dark:border-slate-800 overflow-hidden"
                    >
                      <button
                        type="button"
                        onClick={() =>
                          setExpandedSkills((p) => ({ ...p, [sr.skill_name]: !p[sr.skill_name] }))
                        }
                        className="w-full p-4 flex flex-wrap items-center justify-between gap-3 text-left hover:bg-slate-50 dark:hover:bg-navy-800/40 transition"
                      >
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-bold text-sm">{sr.skill_name}</span>
                          <Badge variant="blue">{sr.proficiency_level}</Badge>
                          <Badge variant="violet">
                            {sr.confidence_label} ({sr.confidence_score}%)
                          </Badge>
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
                              {sr.evidence_sufficiency} Evidence
                            </Badge>
                          )}
                        </div>
                        <div className="flex items-center gap-3 text-xs text-slate-500">
                          <span>
                            {sr.correct_count}/{sr.questions_asked} ({sr.raw_accuracy}%)
                          </span>
                          <ChevronDown
                            className={`h-4 w-4 transition-transform ${open ? 'rotate-180' : ''}`}
                          />
                        </div>
                      </button>
                      <AnimatePresence initial={false}>
                        {open && (
                          <motion.div
                            initial={{ height: 0, opacity: 0 }}
                            animate={{ height: 'auto', opacity: 1 }}
                            exit={{ height: 0, opacity: 0 }}
                            transition={{ duration: 0.2 }}
                            className="overflow-hidden border-t border-slate-200/70 dark:border-slate-800 bg-slate-50/50 dark:bg-navy-950/50"
                          >
                            <div className="px-4 pb-4 pt-3 space-y-2 text-xs">
                              <p>
                                Difficulty-Weighted Score: <strong>{sr.proficiency_score}%</strong>
                              </p>
                              {sr.topic_breakdown && Object.keys(sr.topic_breakdown).length > 0 && (
                                <div className="flex flex-wrap gap-1.5">
                                  {Object.entries(sr.topic_breakdown).map(([tp, st]) => (
                                    <span
                                      key={tp}
                                      className="px-2 py-0.5 rounded bg-white dark:bg-navy-900 border border-slate-200 dark:border-slate-800"
                                    >
                                      {tp}: {st.correct}/{st.total} ({st.accuracy}%)
                                    </span>
                                  ))}
                                </div>
                              )}
                              {sr.recommendation && (
                                <p className="text-slate-600 dark:text-slate-400">{sr.recommendation}</p>
                              )}
                            </div>
                          </motion.div>
                        )}
                      </AnimatePresence>
                    </div>
                  );
                })}
              </div>
            )}
          </Card>
        </section>

        {/* 6. Career Recommendations */}
        <section id="sec-careers" className="space-y-4 scroll-mt-32">
          <Card className="p-6 space-y-4">
            <h2 className="text-lg font-bold flex items-center gap-2">
              <Compass className="h-5 w-5 text-violet-500" /> Career Recommendations
            </h2>
            <div className="grid md:grid-cols-2 gap-4">
              {snapshot.career_recommendations.map((rec) => (
                <div
                  key={rec.career_id}
                  className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2"
                >
                  <div className="flex items-center justify-between">
                    <h3 className="font-bold text-sm">{rec.title}</h3>
                    <div className="flex items-center gap-2">
                      <Badge variant={rec.stage === 'verified' ? 'green' : 'amber'}>
                        {rec.stage}
                      </Badge>
                      <span className="font-extrabold text-blue-600 dark:text-blue-400">
                        {rec.compatibility_score}%
                      </span>
                    </div>
                  </div>
                  <ProgressBar value={rec.compatibility_score} />
                  <p className="text-xs text-slate-500 dark:text-slate-400">{rec.explanation}</p>
                </div>
              ))}
            </div>
          </Card>
        </section>

        {/* 7. Skill Gap Analysis */}
        <section id="sec-gaps" className="space-y-4 scroll-mt-32">
          <Card className="p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-bold flex items-center gap-2">
                <GitCompare className="h-5 w-5 text-blue-500" /> Skill Gap Analysis —{' '}
                {snapshot.skill_gaps.career_title}
              </h2>
              <div className="flex flex-wrap gap-1.5">
                <Badge variant="green">{snapshot.skill_gaps.summary.matched} Matched</Badge>
                <Badge variant="blue">{snapshot.skill_gaps.summary.partial} Partial</Badge>
                <Badge variant="violet">{snapshot.skill_gaps.summary.provisional ?? 0} Provisional</Badge>
                <Badge variant="amber">{snapshot.skill_gaps.summary.unverified} Unverified</Badge>
                <Badge variant="red">{snapshot.skill_gaps.summary.missing} Missing</Badge>
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-100 dark:bg-navy-950 uppercase text-slate-500">
                  <tr>
                    <th className="px-4 py-2.5">Skill</th>
                    <th className="px-4 py-2.5">Status</th>
                    <th className="px-4 py-2.5">Current</th>
                    <th className="px-4 py-2.5">Required</th>
                    <th className="px-4 py-2.5">Priority</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {snapshot.skill_gaps.gaps.map((g) => (
                    <tr key={g.skill_name}>
                      <td className="px-4 py-2.5 font-semibold">{g.skill_name}</td>
                      <td className="px-4 py-2.5">
                        <Badge
                          variant={
                            g.gap_category === 'matched'
                              ? 'green'
                              : g.gap_category === 'partial'
                              ? 'blue'
                              : g.gap_category === 'provisional'
                              ? 'violet'
                              : g.gap_category === 'unverified'
                              ? 'amber'
                              : 'red'
                          }
                        >
                          {g.gap_category.toUpperCase()}
                        </Badge>
                      </td>
                      <td className="px-4 py-2.5">{g.current_proficiency}</td>
                      <td className="px-4 py-2.5">{g.required_proficiency}</td>
                      <td className="px-4 py-2.5">{g.learning_priority}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </section>

        {/* 8. Personalized Learning Roadmap */}
        <section id="sec-roadmap" className="space-y-4 scroll-mt-32">
          <Card className="p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-bold flex items-center gap-2">
                <Map className="h-5 w-5 text-emerald-500" /> Learning Roadmap Snapshot (
                {snapshot.learning_roadmap.completion_pct}%)
              </h2>
              <span className="text-xs text-slate-500">
                ~{snapshot.learning_roadmap.total_hours} estimated hours
              </span>
            </div>
            <div className="space-y-2.5">
              {snapshot.learning_roadmap.tasks.map((t) => {
                const isOpen = Boolean(expandedRoadmap[t.skill_name]);
                return (
                  <div
                    key={t.skill_name}
                    className="rounded-xl border border-slate-200 dark:border-slate-800 overflow-hidden"
                  >
                    <button
                      type="button"
                      onClick={() =>
                        setExpandedRoadmap((p) => ({ ...p, [t.skill_name]: !p[t.skill_name] }))
                      }
                      className="w-full p-3.5 flex items-center justify-between gap-2 text-left hover:bg-slate-50 dark:hover:bg-navy-800/40"
                    >
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-sm">{t.skill_name}</span>
                        <Badge variant="neutral">
                          {t.current_level} → {t.target_level}
                        </Badge>
                        <Badge
                          variant={
                            t.status === 'completed'
                              ? 'green'
                              : t.status === 'in_progress'
                              ? 'blue'
                              : 'neutral'
                          }
                        >
                          {t.status.replace('_', ' ').toUpperCase()}
                        </Badge>
                      </div>
                      <ChevronDown
                        className={`h-4 w-4 text-slate-400 transition-transform ${
                          isOpen ? 'rotate-180' : ''
                        }`}
                      />
                    </button>
                    {isOpen && t.stages && (
                      <div className="px-4 pb-4 pt-2 border-t border-slate-200/70 dark:border-slate-800 space-y-2 text-xs">
                        {t.stages.map((st) => (
                          <div key={st.stage_key}>
                            <p className="font-semibold text-blue-600 dark:text-blue-400">
                              {st.title}
                            </p>
                            <ul className="list-disc pl-4 text-slate-600 dark:text-slate-300">
                              {st.items.map((it) => (
                                <li key={it.id}>{it.title}</li>
                              ))}
                            </ul>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </Card>
        </section>

        {/* 9. Improvement Recommendations */}
        <section id="sec-actions" className="space-y-4 scroll-mt-32">
          <Card className="p-6 space-y-3">
            <h2 className="text-lg font-bold flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-amber-500" /> Improvement Recommendations
            </h2>
            {snapshot.improvement_recommendations.length === 0 ? (
              <p className="text-sm text-slate-500">
                All core requirements are in strong standing. Continue building applied portfolio projects.
              </p>
            ) : (
              <div className="space-y-2">
                {snapshot.improvement_recommendations.map((rec, i) => (
                  <div
                    key={i}
                    className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex items-start gap-3 text-xs"
                  >
                    <CheckCircle2 className="h-4 w-4 text-blue-500 shrink-0 mt-0.5" />
                    <div>
                      <span className="font-bold">{rec.area}</span>{' '}
                      <Badge variant={rec.priority === 'High' ? 'red' : 'amber'}>
                        {rec.priority}
                      </Badge>
                      <p className="text-slate-600 dark:text-slate-300 mt-1">{rec.action}</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </section>
      </div>
    );
  }

  // Report History & Generator View
  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Career Intelligence Reports</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Generate immutable Career Intelligence report snapshots, inspect interactive breakdowns, and download formatted PDFs.
          </p>
        </div>
      </div>

      {error && (
        <Card className="p-4 border-rose-300 dark:border-rose-500/30 text-sm text-rose-600 dark:text-rose-400 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </Card>
      )}

      {/* Generate New Report Snapshot Card */}
      <Card className="p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-blue-500/20">
        <div className="space-y-1">
          <h2 className="font-bold text-base">Generate New Report Snapshot</h2>
          <p className="text-xs text-slate-500">
            Snapshots lock in your assessment results, verified skills, career matches, skill gaps, and roadmap at this point in time.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          {completedSessions.length > 0 && (
            <select
              value={selectedSessionId}
              onChange={(e) => setSelectedSessionId(e.target.value)}
              className="h-10 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 px-3 text-sm"
            >
              {completedSessions.map((s) => (
                <option key={s.id} value={s.id}>
                  Session #{s.id} ({s.overall_score}%)
                </option>
              ))}
              <option value="">Overall Career Profile</option>
            </select>
          )}
          <Button onClick={handleGenerate} disabled={generating}>
            {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
            Generate Report
          </Button>
        </div>
      </Card>

      {/* Saved Reports History */}
      {reports.length === 0 && completedSessions.length === 0 ? (
        <Card className="p-10 text-center space-y-3">
          <FileBarChart className="h-9 w-9 mx-auto text-slate-400" />
          <p className="text-sm text-slate-500">
            No reports generated yet. Complete an adaptive assessment or click Generate Report above.
          </p>
          <Link to="/app/assessment">
            <Button size="sm">Start Assessment</Button>
          </Link>
        </Card>
      ) : reports.length === 0 ? (
        <Card className="p-8 text-center space-y-2">
          <FileBarChart className="h-8 w-8 mx-auto text-blue-500" />
          <p className="text-sm font-medium">
            You have {completedSessions.length} completed assessment(s) ready for reporting.
          </p>
          <p className="text-xs text-slate-500">
            Click <strong>Generate Report</strong> above to create and view your interactive Career Intelligence Report.
          </p>
        </Card>
      ) : (
        <div className="space-y-4">
          {/* Search & Session Filter */}
          <Card className="p-3.5 flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
            <div className="relative flex-1">
              <Search className="h-4 w-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                placeholder="Search by report title, target role, or snapshot #..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full h-9 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 pl-9 pr-3 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/60"
              />
            </div>
            <div className="flex items-center gap-2.5">
              <select
                value={sessionFilter}
                onChange={(e) => setSessionFilter(e.target.value)}
                className="h-9 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 px-3 text-xs font-medium"
              >
                <option value="all">All Sessions ({reports.length})</option>
                {sessionOptions.map((sid) => (
                  <option key={sid} value={String(sid)}>
                    Assessment Session #{sid}
                  </option>
                ))}
              </select>
              <span className="text-xs text-slate-500 whitespace-nowrap">
                {filteredReports.length} shown
              </span>
            </div>
          </Card>

          {filteredReports.length === 0 ? (
            <Card className="p-8 text-center space-y-2">
              <p className="text-sm text-slate-500">No saved reports match your current filter.</p>
              <Button
                size="sm"
                variant="outline"
                onClick={() => {
                  setSearchQuery('');
                  setSessionFilter('all');
                }}
              >
                Clear Filters
              </Button>
            </Card>
          ) : (
            <div className="grid md:grid-cols-2 gap-4">
              {filteredReports.map((r) => (
                <Card
                  key={r.id}
                  className="p-5 flex flex-col justify-between gap-4 hover:border-blue-500/40 transition-colors"
                >
                  <div className="space-y-3">
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge variant="violet">Snapshot #{r.id}</Badge>
                        {r.session_id != null ? (
                          <Badge variant="blue">Session #{r.session_id}</Badge>
                        ) : (
                          <Badge variant="neutral">Overall Profile</Badge>
                        )}
                        <Badge variant="neutral" className="capitalize">
                          {r.report_type}
                        </Badge>
                      </div>
                      <span className="text-lg font-extrabold text-emerald-600 dark:text-emerald-400 shrink-0">
                        {r.overall_score.toFixed(1)}%
                      </span>
                    </div>

                    <div>
                      <h3 className="font-bold text-base leading-snug">{r.title}</h3>
                      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 mt-1.5 text-xs text-slate-500 dark:text-slate-400">
                        <span className="inline-flex items-center gap-1">
                          <Target className="h-3.5 w-3.5 text-blue-500" />
                          {r.target_career_title || 'General Profile'}
                        </span>
                        <span className="inline-flex items-center gap-1">
                          <Layers className="h-3.5 w-3.5 text-emerald-500" />
                          {r.verified_skills_count} verified skill{r.verified_skills_count === 1 ? '' : 's'}
                        </span>
                      </div>
                    </div>

                    <p className="text-[11px] text-slate-400 flex items-center gap-1.5">
                      <Calendar className="h-3.5 w-3.5" />
                      Generated {new Date(r.created_at).toLocaleString()}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2 pt-3 border-t border-slate-200/70 dark:border-slate-800">
                    <Button
                      size="sm"
                      variant="outline"
                      className="flex-1 sm:flex-none"
                      onClick={() => handleOpenReport(r.id)}
                      disabled={openingId === r.id}
                    >
                      {openingId === r.id ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Eye className="h-3.5 w-3.5" />
                      )}
                      View Report
                    </Button>
                    <Button
                      size="sm"
                      className="flex-1 sm:flex-none"
                      onClick={() => handleDownloadPdf(r.id)}
                      disabled={downloadingId === r.id}
                    >
                      {downloadingId === r.id ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Download className="h-3.5 w-3.5" />
                      )}
                      Download PDF
                    </Button>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
