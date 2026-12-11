import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  AlertCircle,
  Award,
  BarChart3,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  Circle,
  Clock,
  Cloud,
  Code2,
  Cpu,
  Database,
  ExternalLink,
  Flag,
  Flame,
  GitBranch,
  Loader2,
  Map,
  RefreshCw,
  Sparkles,
  Target,
  TrendingUp,
  Trophy,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '@/services/api';
import { LearningRoadmapData, RoadmapTask } from '@/types';
import { Badge, Button, Card, ProgressBar } from '@/components/ui/primitives';

function getSkillIcon(skillName: string) {
  const s = skillName.toLowerCase();
  if (s.includes('sql') || s.includes('postgres') || s.includes('mongo')) return Database;
  if (s.includes('cloud') || s.includes('devops') || s.includes('docker')) return Cloud;
  if (s.includes('git')) return GitBranch;
  if (s.includes('machine') || s.includes('deep') || s.includes('nlp')) return Cpu;
  if (s.includes('data') || s.includes('stat') || s.includes('visual')) return BarChart3;
  if (s.includes('python') || s.includes('react') || s.includes('java') || s.includes('fast')) return Code2;
  return BookOpen;
}

const DONUT_COLORS = ['#10B981', '#2563EB', '#475569'];

export function LearningRoadmapPage() {
  const [roadmap, setRoadmap] = useState<LearningRoadmapData | null>(null);
  const [loading, setLoading] = useState(true);
  const [regenerating, setRegenerating] = useState(false);
  const [updatingItem, setUpdatingItem] = useState<string | null>(null);
  const [expandedIds, setExpandedIds] = useState<Record<number, boolean>>({});
  const [celebrationMsg, setCelebrationMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadRoadmap = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getRoadmap();
      const rm: LearningRoadmapData | null = res.has_roadmap ? res.roadmap : null;
      setRoadmap(rm);
      if (rm?.tasks?.length) {
        const firstActive = rm.tasks.find((t) => t.status !== 'completed') || rm.tasks[0];
        setExpandedIds({ [firstActive.id]: true });
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load learning roadmap.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRoadmap();
  }, []);

  const toggleExpand = (taskId: number) => {
    setExpandedIds((prev) => ({ ...prev, [taskId]: !prev[taskId] }));
  };

  const checkMilestoneCelebration = (prevRm: LearningRoadmapData | null, nextRm: LearningRoadmapData) => {
    if (!prevRm) return;
    if (nextRm.progress.percentage >= 100 && prevRm.progress.percentage < 100) {
      setCelebrationMsg('Milestone Unlocked: 100% of your Career Learning Roadmap is complete!');
    } else if (nextRm.progress.completed > prevRm.progress.completed) {
      setCelebrationMsg(`Module Completed! You now have ${nextRm.progress.completed} of ${nextRm.progress.total} modules done.`);
    }
  };

  const handleToggleItem = async (taskId: number, itemId: string) => {
    setUpdatingItem(itemId);
    setError(null);
    try {
      const res = await api.updateRoadmapTask(taskId, { toggle_item_id: itemId });
      checkMilestoneCelebration(roadmap, res.roadmap);
      setRoadmap(res.roadmap);
    } catch (err: any) {
      setError(err.message || 'Failed to save task progress.');
    } finally {
      setUpdatingItem(null);
    }
  };

  const handleMarkAllStatus = async (task: RoadmapTask, status: 'not_started' | 'completed') => {
    setUpdatingItem(`task-${task.id}`);
    setError(null);
    try {
      const res = await api.updateRoadmapTask(task.id, { status });
      checkMilestoneCelebration(roadmap, res.roadmap);
      setRoadmap(res.roadmap);
    } catch (err: any) {
      setError(err.message || 'Failed to update module status.');
    } finally {
      setUpdatingItem(null);
    }
  };

  const handleRegenerate = async () => {
    if (!roadmap) return;
    setRegenerating(true);
    setError(null);
    try {
      const res = await api.generateRoadmap(roadmap.career_id);
      setRoadmap(res.roadmap);
    } catch (err: any) {
      setError(err.message || 'Failed to regenerate roadmap.');
    } finally {
      setRegenerating(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-7 w-7 animate-spin text-blue-600" />
      </div>
    );
  }

  if (!roadmap) {
    return (
      <Card className="p-10 text-center space-y-4">
        <Map className="h-10 w-10 mx-auto text-blue-500" />
        <h2 className="text-xl font-bold">No Active Learning Roadmap</h2>
        <p className="text-sm text-slate-500 max-w-md mx-auto">
          Select a target career in Skill Gap Analysis and generate a personalized learning roadmap tailored to your assessment results and gaps.
        </p>
        <Link to="/app/skill-gaps">
          <Button>Go to Skill Gap Analysis</Button>
        </Link>
      </Card>
    );
  }

  const totalHours =
    roadmap.total_estimated_hours ??
    roadmap.tasks.reduce((sum, t) => sum + (t.estimated_hours || 0), 0);
  const hoursCompleted = roadmap.hours_completed ?? 0;
  const hoursRemaining = roadmap.hours_remaining ?? Math.max(0, totalHours - hoursCompleted);

  const statusDonutData = [
    { name: 'Completed', value: roadmap.progress.completed },
    { name: 'In Progress', value: roadmap.progress.in_progress },
    { name: 'Upcoming', value: roadmap.progress.not_started },
  ].filter((d) => d.value > 0);

  const skillComparison = roadmap.analytics?.skill_comparison || [];
  const strongestSkills = roadmap.analytics?.strongest_skills || [];
  const skillsNeedingImprovement = roadmap.analytics?.skills_needing_improvement || [];
  const streakDays = roadmap.motivation?.streak_days ?? 0;
  const achievements = roadmap.motivation?.achievements || [];
  const recentActivity = roadmap.motivation?.recent_activity || [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <Badge variant="violet" className="mb-1.5">
            Target Role: {roadmap.career_title}
          </Badge>
          <h1 className="text-2xl font-bold tracking-tight">Personalized Learning Roadmap</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Interactive learning dashboard tailored to your verified proficiency &amp; weak topics. Completing tasks tracks study progress; take an adaptive assessment to verify skill mastery.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={handleRegenerate}
            disabled={regenerating}
            title="Regenerate roadmap from latest assessment results while preserving completed tasks"
          >
            {regenerating ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
            Refresh Roadmap
          </Button>
          <Link to="/app/skill-gaps">
            <Button variant="outline" size="sm">Change Target Role</Button>
          </Link>
        </div>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-50 dark:bg-rose-500/10 border border-rose-200 dark:border-rose-500/30 text-sm text-rose-700 dark:text-rose-300 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <AnimatePresence>
        {celebrationMsg && (
          <motion.div
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            className="p-4 rounded-xl bg-emerald-50 dark:bg-emerald-500/10 border border-emerald-200 dark:border-emerald-500/30 text-sm text-emerald-700 dark:text-emerald-300 flex items-center justify-between gap-3"
          >
            <div className="flex items-center gap-2.5">
              <Trophy className="h-5 w-5 text-emerald-500 shrink-0" />
              <span className="font-medium">{celebrationMsg}</span>
            </div>
            <button
              type="button"
              onClick={() => setCelebrationMsg(null)}
              className="text-xs underline opacity-80 hover:opacity-100"
            >
              Dismiss
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* A. Learning Progress Overview + Donut Chart */}
      <div className="grid lg:grid-cols-12 gap-5">
        <Card className="lg:col-span-8 p-5 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <h2 className="font-bold text-base">Learning Progress Overview</h2>
              <p className="text-xs text-slate-500">
                {roadmap.progress.completed_items !== undefined && roadmap.progress.total_items
                  ? `${roadmap.progress.completed_items} of ${roadmap.progress.total_items} learning tasks completed`
                  : `${roadmap.progress.completed} of ${roadmap.progress.total} modules completed`}
              </p>
            </div>
            <span className="text-2xl font-extrabold text-blue-600 dark:text-blue-400">
              {roadmap.progress.percentage}%
            </span>
          </div>

          <ProgressBar value={roadmap.progress.percentage} />

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 pt-1">
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200/70 dark:border-slate-800">
              <p className="text-[11px] text-slate-500">Completed</p>
              <p className="text-lg font-bold text-emerald-600 dark:text-emerald-400">
                {roadmap.progress.completed}
              </p>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200/70 dark:border-slate-800">
              <p className="text-[11px] text-slate-500">In Progress</p>
              <p className="text-lg font-bold text-blue-600 dark:text-blue-400">
                {roadmap.progress.in_progress}
              </p>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200/70 dark:border-slate-800">
              <p className="text-[11px] text-slate-500">Upcoming</p>
              <p className="text-lg font-bold">{roadmap.progress.not_started}</p>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200/70 dark:border-slate-800">
              <p className="text-[11px] text-slate-500">Total Hours</p>
              <p className="text-lg font-bold">{totalHours}h</p>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200/70 dark:border-slate-800">
              <p className="text-[11px] text-slate-500">Hours Done</p>
              <p className="text-lg font-bold text-violet-600 dark:text-violet-400">
                {hoursCompleted}h
              </p>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200/70 dark:border-slate-800">
              <p className="text-[11px] text-slate-500">Remaining</p>
              <p className="text-lg font-bold text-amber-600 dark:text-amber-400">
                {hoursRemaining}h
              </p>
            </div>
          </div>
        </Card>

        <Card className="lg:col-span-4 p-5 flex flex-col justify-between">
          <div>
            <h2 className="font-bold text-base">Module Status Split</h2>
            <p className="text-xs text-slate-500">Real-time completion breakdown</p>
          </div>
          {statusDonutData.length > 0 ? (
            <div className="h-44">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={statusDonutData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={42}
                    outerRadius={66}
                    paddingAngle={3}
                  >
                    {statusDonutData.map((entry, idx) => (
                      <Cell
                        key={entry.name}
                        fill={
                          entry.name === 'Completed'
                            ? DONUT_COLORS[0]
                            : entry.name === 'In Progress'
                            ? DONUT_COLORS[1]
                            : DONUT_COLORS[2]
                        }
                      />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-xs text-slate-500 py-10 text-center">No modules in roadmap.</p>
          )}
        </Card>
      </div>

      {/* B. Skill Development Analytics (Recharts Radar + Progress Bar + Strongest/Focus) */}
      {skillComparison.length > 0 && (
        <div className="grid lg:grid-cols-12 gap-5">
          <Card className="lg:col-span-6 p-5 space-y-2">
            <div>
              <h2 className="font-bold text-base">Current vs. Target Proficiency Radar</h2>
              <p className="text-xs text-slate-500">Scale: 0 (Unverified/None) → 1 (Beginner) → 2 (Intermediate) → 3 (Advanced)</p>
            </div>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart data={skillComparison.slice(0, 7)}>
                  <PolarGrid stroke="#334155" opacity={0.3} />
                  <PolarAngleAxis dataKey="skill" tick={{ fontSize: 10 }} />
                  <PolarRadiusAxis domain={[0, 3]} tickCount={4} tick={{ fontSize: 10 }} />
                  <Radar name="Current Level" dataKey="current_rank" stroke="#2563EB" fill="#2563EB" fillOpacity={0.35} />
                  <Radar name="Target Level" dataKey="target_rank" stroke="#7C3AED" fill="#7C3AED" fillOpacity={0.2} />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Tooltip />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          <Card className="lg:col-span-6 p-5 space-y-4">
            <div>
              <h2 className="font-bold text-base">Skill-wise Learning Progress</h2>
              <p className="text-xs text-slate-500">Task completion percentage per roadmap skill</p>
            </div>
            <div className="h-48">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={skillComparison.slice(0, 7)} margin={{ top: 4, right: 12, left: -18, bottom: 18 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
                  <XAxis dataKey="skill" tick={{ fontSize: 10 }} angle={-15} textAnchor="end" interval={0} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Bar dataKey="progress_pct" name="Completion %" fill="#10B981" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="grid sm:grid-cols-2 gap-3 pt-1 text-xs">
              <div className="p-3 rounded-xl bg-emerald-500/5 border border-emerald-500/20 space-y-1">
                <p className="font-semibold text-emerald-600 dark:text-emerald-400 flex items-center gap-1.5">
                  <Award className="h-3.5 w-3.5" /> Strongest Verified Skills
                </p>
                {strongestSkills.length > 0 ? (
                  strongestSkills.map((s) => (
                    <p key={s.skill_name} className="text-slate-600 dark:text-slate-300">
                      • {s.skill_name}: {s.proficiency_level} ({s.proficiency_score}%)
                    </p>
                  ))
                ) : (
                  <p className="text-slate-500">Complete an assessment to verify strengths.</p>
                )}
              </div>

              <div className="p-3 rounded-xl bg-amber-500/5 border border-amber-500/20 space-y-1">
                <p className="font-semibold text-amber-600 dark:text-amber-400 flex items-center gap-1.5">
                  <TrendingUp className="h-3.5 w-3.5" /> Priority Focus Skills
                </p>
                {skillsNeedingImprovement.length > 0 ? (
                  skillsNeedingImprovement.map((s) => (
                    <p key={s.skill_name} className="text-slate-600 dark:text-slate-300">
                      • {s.skill_name} ({s.priority})
                    </p>
                  ))
                ) : (
                  <p className="text-slate-500">All roadmap skills completed!</p>
                )}
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* E. Learning Motivation (Real Streak, Achievements, Activity History) */}
      <div className="grid lg:grid-cols-12 gap-5">
        <Card className="lg:col-span-7 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-base flex items-center gap-2">
              <Trophy className="h-4 w-4 text-amber-500" /> Milestones &amp; Achievements
            </h2>
            <Badge variant={streakDays > 0 ? 'green' : 'neutral'}>
              <Flame className="h-3.5 w-3.5" /> {streakDays} day learning streak
            </Badge>
          </div>
          <div className="grid sm:grid-cols-2 gap-3">
            {achievements.map((ach) => (
              <div
                key={ach.key}
                className={`p-3 rounded-xl border flex items-start gap-3 transition ${
                  ach.earned
                    ? 'border-emerald-500/30 bg-emerald-500/5'
                    : 'border-slate-200/70 dark:border-slate-800 opacity-60'
                }`}
              >
                <Award
                  className={`h-5 w-5 shrink-0 mt-0.5 ${
                    ach.earned ? 'text-emerald-500' : 'text-slate-400'
                  }`}
                />
                <div>
                  <p className="font-semibold text-xs">{ach.title}</p>
                  <p className="text-[11px] text-slate-500">{ach.description}</p>
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card className="lg:col-span-5 p-5 space-y-3">
          <h2 className="font-bold text-base flex items-center gap-2">
            <Clock className="h-4 w-4 text-blue-500" /> Learning Activity History
          </h2>
          {recentActivity.length > 0 ? (
            <div className="space-y-2 max-h-40 overflow-y-auto pr-1">
              {recentActivity.map((act) => (
                <div key={act.id} className="text-xs border-l-2 border-blue-500 pl-3 py-0.5">
                  <p className="font-medium text-slate-800 dark:text-slate-200">{act.description}</p>
                  <p className="text-[11px] text-slate-400">
                    {new Date(act.created_at).toLocaleString()}
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-500 py-6 text-center">
              Complete a learning task below to record your study activity.
            </p>
          )}
        </Card>
      </div>

      {/* C & D. Interactive Learning Journey Timeline + Enhanced Module Cards */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold flex items-center gap-2">
            <Target className="h-5 w-5 text-violet-500" /> Interactive Learning Journey
          </h2>
          <span className="text-xs text-slate-500">{roadmap.tasks.length} Skill Stages</span>
        </div>

        <div className="relative space-y-4 sm:pl-6 sm:border-l-2 sm:border-slate-200 dark:sm:border-slate-800">
          {roadmap.tasks.map((task, idx) => {
            const isExpanded = Boolean(expandedIds[task.id]);
            const stages = task.stages || [];
            const completedSet = new Set(task.completed_item_ids || []);
            const itemPct = task.item_progress?.percentage ?? (task.status === 'completed' ? 100 : 0);
            const itemDone = task.item_progress?.completed ?? 0;
            const itemTotal = task.item_progress?.total ?? 0;
            const SkillIcon = getSkillIcon(task.skill_name);

            const statusBadge =
              task.status === 'completed'
                ? { label: 'Completed', variant: 'green' as const }
                : task.status === 'in_progress'
                ? { label: 'In Progress', variant: 'blue' as const }
                : { label: 'Upcoming', variant: 'neutral' as const };

            return (
              <div key={task.id} className="relative">
                {/* Timeline Milestone Dot */}
                <div
                  className={`hidden sm:flex absolute -left-[33px] top-6 h-4 w-4 rounded-full border-2 items-center justify-center ${
                    task.status === 'completed'
                      ? 'bg-emerald-500 border-emerald-300'
                      : task.status === 'in_progress'
                      ? 'bg-blue-600 border-blue-300'
                      : 'bg-slate-300 dark:bg-slate-700 border-slate-400 dark:border-slate-600'
                  }`}
                />

                <Card
                  className={`overflow-hidden transition-colors ${
                    task.status === 'completed' ? 'border-emerald-500/30' : ''
                  }`}
                >
                  {/* Card Header */}
                  <div
                    role="button"
                    tabIndex={0}
                    onClick={() => toggleExpand(task.id)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        toggleExpand(task.id);
                      }
                    }}
                    className="p-5 cursor-pointer hover:bg-slate-50/70 dark:hover:bg-navy-800/40 transition-colors"
                  >
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                      <div className="flex items-start gap-3.5">
                        <div className="h-10 w-10 rounded-xl bg-blue-600/10 text-blue-600 dark:text-blue-400 flex items-center justify-center shrink-0">
                          <SkillIcon className="h-5 w-5" />
                        </div>
                        <div className="space-y-1.5">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="text-xs font-bold text-slate-400">
                              Stage {String(idx + 1).padStart(2, '0')}
                            </span>
                            <h3 className="text-lg font-bold">{task.skill_name}</h3>
                            <Badge variant={statusBadge.variant}>{statusBadge.label}</Badge>
                            <Badge variant={task.priority === 'High' ? 'red' : 'amber'}>
                              {task.priority} Priority
                            </Badge>
                            <Badge variant="violet">
                              {task.current_level} → {task.target_level}
                            </Badge>
                          </div>
                          <p className="text-xs text-slate-500">
                            Objective: Build {task.skill_name} competency from {task.current_level} to {task.target_level} level.
                          </p>
                          <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500">
                            <span className="inline-flex items-center gap-1">
                              <Clock className="h-3.5 w-3.5" /> ~{task.estimated_hours} hrs
                              {task.hours_completed ? ` (${task.hours_completed}h done)` : ''}
                            </span>
                            {itemTotal > 0 && (
                              <span className="inline-flex items-center gap-1">
                                <Flag className="h-3.5 w-3.5 text-violet-500" />
                                {itemDone}/{itemTotal} tasks ({itemPct}%)
                              </span>
                            )}
                          </div>
                        </div>
                      </div>

                      <div className="flex items-center gap-3 self-end sm:self-center">
                        <div className="w-28 hidden sm:block">
                          <ProgressBar value={itemPct} />
                        </div>
                        <ChevronDown
                          className={`h-5 w-5 text-slate-400 transition-transform duration-200 ${
                            isExpanded ? 'rotate-180' : ''
                          }`}
                        />
                      </div>
                    </div>
                  </div>

                  {/* Expandable Body */}
                  <AnimatePresence initial={false}>
                    {isExpanded && (
                      <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: 'auto', opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.22, ease: 'easeInOut' }}
                        className="overflow-hidden border-t border-slate-200/80 dark:border-slate-800/80"
                      >
                        <div className="p-5 space-y-5 bg-slate-50/40 dark:bg-navy-950/40">
                          {stages.length > 0 ? (
                            <div className="space-y-4">
                              {stages.map((stage) => {
                                const stageDoneCount = stage.items.filter((it) =>
                                  completedSet.has(it.id)
                                ).length;
                                const stageComplete =
                                  stage.items.length > 0 && stageDoneCount === stage.items.length;

                                return (
                                  <div
                                    key={stage.stage_key}
                                    className="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-navy-900 p-4 space-y-3"
                                  >
                                    <div className="flex items-center justify-between">
                                      <div className="flex items-center gap-2">
                                        <span className="text-xs font-bold uppercase tracking-wider text-blue-600 dark:text-blue-400">
                                          {stage.title}
                                        </span>
                                        {stageComplete && (
                                          <Badge variant="green">
                                            <Sparkles className="h-3 w-3" /> Stage Done
                                          </Badge>
                                        )}
                                      </div>
                                      <span className="text-[11px] text-slate-500">
                                        {stageDoneCount}/{stage.items.length}
                                      </span>
                                    </div>

                                    <div className="space-y-2">
                                      {stage.items.map((item) => {
                                        const checked = completedSet.has(item.id);
                                        const busy = updatingItem === item.id;
                                        return (
                                          <button
                                            key={item.id}
                                            type="button"
                                            disabled={busy}
                                            onClick={() => handleToggleItem(task.id, item.id)}
                                            className={`w-full text-left flex items-start gap-3 p-2.5 rounded-xl border transition ${
                                              checked
                                                ? 'border-emerald-500/30 bg-emerald-500/5 text-slate-500 dark:text-slate-400'
                                                : 'border-slate-200/70 dark:border-slate-800 hover:border-blue-500/40'
                                            }`}
                                          >
                                            {busy ? (
                                              <Loader2 className="h-4 w-4 mt-0.5 shrink-0 animate-spin text-blue-500" />
                                            ) : checked ? (
                                              <motion.span
                                                initial={{ scale: 0.8 }}
                                                animate={{ scale: 1 }}
                                                className="mt-0.5 shrink-0 text-emerald-500"
                                              >
                                                <CheckCircle2 className="h-4 w-4" />
                                              </motion.span>
                                            ) : (
                                              <Circle className="h-4 w-4 mt-0.5 shrink-0 text-slate-400" />
                                            )}
                                            <div className="flex-1 flex flex-wrap items-center justify-between gap-2">
                                              <span
                                                className={`text-xs sm:text-sm ${
                                                  checked
                                                    ? 'line-through'
                                                    : 'font-medium text-slate-800 dark:text-slate-200'
                                                }`}
                                              >
                                                {item.title}
                                              </span>
                                              {item.weak_topic && (
                                                <Badge variant="amber">Focus Area</Badge>
                                              )}
                                            </div>
                                          </button>
                                        );
                                      })}
                                    </div>
                                  </div>
                                );
                              })}
                            </div>
                          ) : (
                            <div className="grid md:grid-cols-2 gap-4 text-xs">
                              <div className="space-y-1.5">
                                <p className="font-semibold uppercase tracking-wider text-slate-500">
                                  Learning Topics
                                </p>
                                <ul className="list-disc pl-4 space-y-1 text-slate-600 dark:text-slate-300">
                                  {task.topics.map((tp, i) => (
                                    <li key={i}>{tp}</li>
                                  ))}
                                </ul>
                              </div>
                              <div className="space-y-1.5">
                                <p className="font-semibold uppercase tracking-wider text-slate-500">
                                  Practice Tasks
                                </p>
                                <ul className="list-disc pl-4 space-y-1 text-slate-600 dark:text-slate-300">
                                  {task.practice_tasks.map((pt, i) => (
                                    <li key={i}>{pt}</li>
                                  ))}
                                </ul>
                              </div>
                            </div>
                          )}

                          {/* Resources & Quick Actions */}
                          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-2">
                            <div className="flex flex-wrap gap-2">
                              {task.resources.map((r) => (
                                <a
                                  key={r.url}
                                  href={r.url}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="inline-flex items-center gap-1.5 text-xs text-blue-600 dark:text-blue-400 hover:underline bg-blue-500/10 px-2.5 py-1 rounded-lg"
                                >
                                  {r.title} <ExternalLink className="h-3 w-3" />
                                </a>
                              ))}
                            </div>

                            <div className="flex items-center gap-2 shrink-0">
                              {task.status !== 'completed' ? (
                                <Button
                                  size="sm"
                                  variant="outline"
                                  disabled={updatingItem === `task-${task.id}`}
                                  onClick={() => handleMarkAllStatus(task, 'completed')}
                                >
                                  Mark Module Complete
                                </Button>
                              ) : (
                                <Button
                                  size="sm"
                                  variant="ghost"
                                  disabled={updatingItem === `task-${task.id}`}
                                  onClick={() => handleMarkAllStatus(task, 'not_started')}
                                >
                                  Reset Module
                                </Button>
                              )}
                            </div>
                          </div>
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </Card>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
