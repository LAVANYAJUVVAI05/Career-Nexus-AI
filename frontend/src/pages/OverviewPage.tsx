import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Award,
  BrainCircuit,
  CheckCircle2,
  Compass,
  FileText,
  Layers,
  Loader2,
  Map,
  Rocket,
  Sparkles,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '@/services/api';
import { Badge, Button, Card, ProgressBar } from '@/components/ui/primitives';

const PIE_COLORS = ['#2563EB', '#7C3AED', '#10B981', '#F59E0B', '#EC4899', '#06B6D4'];

export function OverviewPage() {
  const [summary, setSummary] = useState<any>(null);
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([api.getDashboardSummary(), api.getDashboardAnalytics()])
      .then(([sumRes, anaRes]) => {
        if (!active) return;
        setSummary(sumRes);
        setAnalytics(anaRes);
      })
      .catch((err) => {
        if (active) setError(err.message || 'Failed to load dashboard.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-7 w-7 animate-spin text-blue-600" />
      </div>
    );
  }

  if (error) {
    return (
      <Card className="p-6 border-rose-300 dark:border-rose-500/30">
        <p className="text-sm text-rose-600 dark:text-rose-400">{error}</p>
      </Card>
    );
  }

  const cards = summary?.cards || {};
  const isNewUser = summary?.is_new_user;

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">
            Welcome, {summary?.user?.full_name}
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            {isNewUser
              ? 'Let’s build your evidence-verified career profile in 3 simple steps.'
              : 'Your real-time career intelligence overview based on resume & adaptive assessments.'}
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link to="/app/resume">
            <Button variant="outline" size="sm">
              <FileText className="h-4 w-4" /> {cards.resume_filename ? 'Update Resume' : 'Upload Resume'}
            </Button>
          </Link>
          <Link to="/app/assessment">
            <Button size="sm">
              <BrainCircuit className="h-4 w-4" /> Start Adaptive Assessment
            </Button>
          </Link>
        </div>
      </div>

      {/* Top 5 Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <Card className="p-4 space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>Resume Status</span>
            <FileText className="h-4 w-4 text-blue-500" />
          </div>
          <p className="text-lg font-bold truncate">{cards.resume_status}</p>
          <p className="text-[11px] text-slate-400 truncate">
            {cards.resume_filename || 'No file uploaded yet'}
          </p>
        </Card>

        <Card className="p-4 space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>Extracted Skills</span>
            <Layers className="h-4 w-4 text-violet-500" />
          </div>
          <p className="text-2xl font-bold">{cards.extracted_skills_count ?? 0}</p>
          <p className="text-[11px] text-slate-400">Confirmed in profile</p>
        </Card>

        <Card className="p-4 space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>Verified Skills</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-500" />
          </div>
          <p className="text-2xl font-bold">{cards.verified_skills_count ?? 0}</p>
          <p className="text-[11px] text-slate-400">
            {cards.provisional_skills_count ? `${cards.provisional_skills_count} provisional • ` : ''}
            {cards.unverified_skills_count ?? 0} unverified
          </p>
        </Card>

        <Card className="p-4 space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>Assessment Completion</span>
            <BrainCircuit className="h-4 w-4 text-blue-500" />
          </div>
          <p className="text-2xl font-bold">{cards.assessment_completion ?? 0}%</p>
          <ProgressBar value={cards.assessment_completion ?? 0} className="mt-1" />
        </Card>

        <Card className="p-4 space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>Career Readiness</span>
            <Award className="h-4 w-4 text-amber-500" />
          </div>
          <p className="text-2xl font-bold">{cards.career_readiness ?? 0}%</p>
          <p className="text-[11px] text-slate-400">
            {cards.completed_assessments_count ?? 0} assessments completed
          </p>
        </Card>
      </div>

      {/* New User Onboarding Cards */}
      {isNewUser && (
        <Card className="p-6 border-blue-500/30 bg-gradient-to-br from-blue-600/5 to-violet-600/5">
          <div className="flex items-center gap-2 mb-4">
            <Rocket className="h-5 w-5 text-blue-600 dark:text-blue-400" />
            <h2 className="text-lg font-bold">Get Started with Career Nexus AI</h2>
          </div>
          <div className="grid md:grid-cols-3 gap-4">
            <div className="p-4 rounded-xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-slate-800 space-y-3">
              <Badge variant="blue">Step 1</Badge>
              <h3 className="font-semibold">Upload Your Resume</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Upload a PDF or DOCX resume to extract your skills, projects, and education automatically.
              </p>
              <Link to="/app/resume">
                <Button size="sm" className="w-full">
                  Go to Resume Analyzer <ArrowRight className="h-3.5 w-3.5" />
                </Button>
              </Link>
            </div>
            <div className="p-4 rounded-xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-slate-800 space-y-3">
              <Badge variant="violet">Step 2</Badge>
              <h3 className="font-semibold">Verify with Adaptive Quiz</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Take an adaptive skill assessment to prove your real proficiency &amp; evidence confidence.
              </p>
              <Link to="/app/assessment">
                <Button size="sm" variant="outline" className="w-full">
                  Open Assessment <ArrowRight className="h-3.5 w-3.5" />
                </Button>
              </Link>
            </div>
            <div className="p-4 rounded-xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-slate-800 space-y-3">
              <Badge variant="green">Step 3</Badge>
              <h3 className="font-semibold">Explore Careers &amp; Roadmap</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Inspect role compatibility, skill gaps, and a personalized learning roadmap.
              </p>
              <Link to="/app/careers">
                <Button size="sm" variant="outline" className="w-full">
                  Career Explorer <ArrowRight className="h-3.5 w-3.5" />
                </Button>
              </Link>
            </div>
          </div>
        </Card>
      )}

      {/* Charts Grid */}
      {!isNewUser && (
        <div className="grid lg:grid-cols-2 gap-6">
          {/* 1. Skill Proficiency Bar Chart */}
          <Card className="p-5">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="font-bold text-base">Skill Proficiency Overview</h3>
                <p className="text-xs text-slate-500">Difficulty-weighted score (0–100)</p>
              </div>
              <Link to="/app/skills" className="text-xs text-blue-600 dark:text-blue-400 hover:underline">
                View all
              </Link>
            </div>
            {analytics?.skill_proficiency?.length ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics.skill_proficiency} margin={{ top: 8, right: 12, left: -16, bottom: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
                    <XAxis dataKey="skill" tick={{ fontSize: 11 }} angle={-20} textAnchor="end" interval={0} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="proficiency_score" name="Proficiency" fill="#2563EB" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="confidence_score" name="Confidence" fill="#7C3AED" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="text-sm text-slate-500 py-16 text-center">No skills recorded yet.</p>
            )}
          </Card>

          {/* 2. Skill Category Distribution */}
          <Card className="p-5">
            <div className="mb-4">
              <h3 className="font-bold text-base">Skill Category Distribution</h3>
              <p className="text-xs text-slate-500">Breakdown across technical &amp; soft domains</p>
            </div>
            {analytics?.category_distribution?.length ? (
              <div className="h-64 flex items-center">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={analytics.category_distribution}
                      dataKey="count"
                      nameKey="category"
                      cx="50%"
                      cy="50%"
                      innerRadius={55}
                      outerRadius={88}
                      paddingAngle={3}
                    >
                      {analytics.category_distribution.map((_: any, idx: number) => (
                        <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="text-sm text-slate-500 py-16 text-center">No categories to display yet.</p>
            )}
          </Card>

          {/* 3. Career Compatibility */}
          <Card className="p-5">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="font-bold text-base">Career Compatibility</h3>
                <p className="text-xs text-slate-500">Explainable match score across top roles</p>
              </div>
              <Link to="/app/careers" className="text-xs text-blue-600 dark:text-blue-400 hover:underline">
                Explore roles
              </Link>
            </div>
            {analytics?.career_compatibility?.length ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={analytics.career_compatibility}
                    layout="vertical"
                    margin={{ top: 4, right: 20, left: 30, bottom: 4 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
                    <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <YAxis dataKey="career" type="category" width={130} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="score" name="Compatibility %" fill="#10B981" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="text-sm text-slate-500 py-16 text-center">Add skills to compute compatibility.</p>
            )}
          </Card>

          {/* 4. Assessment Performance Trend */}
          <Card className="p-5">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="font-bold text-base">Assessment Performance Trend</h3>
                <p className="text-xs text-slate-500">Overall accuracy across completed sessions</p>
              </div>
              <Link to="/app/history" className="text-xs text-blue-600 dark:text-blue-400 hover:underline">
                History
              </Link>
            </div>
            {analytics?.assessment_trend?.length ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={analytics.assessment_trend} margin={{ top: 8, right: 16, left: -16, bottom: 8 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
                    <XAxis dataKey="session" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line
                      type="monotone"
                      dataKey="score"
                      name="Score %"
                      stroke="#7C3AED"
                      strokeWidth={2.5}
                      dot={{ r: 4 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="h-64 flex flex-col items-center justify-center text-center gap-3">
                <p className="text-sm text-slate-500">Complete your first adaptive assessment to see your trend.</p>
                <Link to="/app/assessment">
                  <Button size="sm">Start Assessment</Button>
                </Link>
              </div>
            )}
          </Card>
        </div>
      )}

      {/* Bottom Row: Top Careers + Roadmap + Recent Activity */}
      <div className="grid lg:grid-cols-3 gap-6">
        <Card className="p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-base flex items-center gap-2">
              <Compass className="h-4 w-4 text-blue-500" /> Top Recommended Careers
            </h3>
            <Link to="/app/careers" className="text-xs text-blue-600 hover:underline">All</Link>
          </div>
          <div className="space-y-3">
            {(summary?.top_careers || []).slice(0, 3).map((c: any) => (
              <div key={c.career_id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-sm">{c.title}</span>
                  <Badge variant={c.stage === 'verified' ? 'green' : 'amber'}>
                    {c.compatibility_score}%
                  </Badge>
                </div>
                <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2">{c.explanation}</p>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-base flex items-center gap-2">
              <Map className="h-4 w-4 text-violet-500" /> Learning Roadmap
            </h3>
            <Link to="/app/roadmap" className="text-xs text-blue-600 hover:underline">Open</Link>
          </div>
          {summary?.roadmap_progress?.total > 0 ? (
            <div className="space-y-3">
              <p className="text-sm font-medium">{summary.roadmap_progress.career_title}</p>
              <ProgressBar value={summary.roadmap_progress.percentage} />
              <p className="text-xs text-slate-500">
                {summary.roadmap_progress.total_items > 0
                  ? `${summary.roadmap_progress.completed_items} of ${summary.roadmap_progress.total_items} tasks completed (${summary.roadmap_progress.percentage}%)`
                  : `${summary.roadmap_progress.completed} of ${summary.roadmap_progress.total} modules completed (${summary.roadmap_progress.percentage}%)`}
              </p>
              {summary?.skill_gap_overview && (
                <div className="flex flex-wrap gap-1.5 pt-1">
                  <Badge variant="green">{summary.skill_gap_overview.summary.matched} matched</Badge>
                  <Badge variant="amber">{summary.skill_gap_overview.summary.unverified} unverified</Badge>
                  <Badge variant="red">{summary.skill_gap_overview.summary.missing} missing</Badge>
                </div>
              )}
              <Link to="/app/roadmap">
                <Button size="sm" variant="outline" className="w-full mt-2">Continue Learning</Button>
              </Link>
            </div>
          ) : (
            <div className="py-6 text-center space-y-3">
              <p className="text-xs text-slate-500">No active roadmap generated yet.</p>
              <Link to="/app/skill-gaps">
                <Button size="sm" variant="outline">Analyze Skill Gaps</Button>
              </Link>
            </div>
          )}
        </Card>

        <Card className="p-5 space-y-4">
          <h3 className="font-bold text-base flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-emerald-500" /> Recent Activity
          </h3>
          {summary?.recent_activity?.length ? (
            <div className="space-y-2.5">
              {summary.recent_activity.slice(0, 5).map((act: any) => (
                <div key={act.id} className="text-xs border-l-2 border-blue-500 pl-3 py-0.5">
                  <p className="font-medium text-slate-800 dark:text-slate-200">{act.description}</p>
                  <p className="text-[11px] text-slate-400">
                    {new Date(act.created_at).toLocaleString()}
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-500 py-6 text-center">No activity recorded yet.</p>
          )}
        </Card>
      </div>
    </div>
  );
}
