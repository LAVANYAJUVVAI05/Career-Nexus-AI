import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  AlertCircle,
  AlertTriangle,
  BrainCircuit,
  CheckCircle2,
  ChevronDown,
  Compass,
  HelpCircle,
  Loader2,
  Map,
  TrendingUp,
  XCircle,
} from 'lucide-react';
import { api } from '@/services/api';
import { CareerRoleItem, SkillGapItem } from '@/types';
import { Badge, Button, Card } from '@/components/ui/primitives';

const LEVEL_RANK: Record<string, number> = {
  None: 0,
  'Unverified (Resume)': 0,
  Unverified: 0,
  Beginner: 1,
  Intermediate: 2,
  Advanced: 3,
};

function getLevelRank(proficiency: string): number {
  for (const key of Object.keys(LEVEL_RANK)) {
    if (proficiency.startsWith(key)) return LEVEL_RANK[key];
  }
  return 0;
}

export function SkillGapPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [careers, setCareers] = useState<CareerRoleItem[]>([]);
  const [selectedCareerId, setSelectedCareerId] = useState<number | null>(null);
  const [gapData, setGapData] = useState<{
    career_title: string;
    summary: { matched: number; partial: number; provisional?: number; missing: number; unverified: number };
    readiness_summary?: {
      required_matched: number;
      required_total: number;
      preferred_matched: number;
      preferred_total: number;
      explanation: string;
    };
    gaps: SkillGapItem[];
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [gapLoading, setGapLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [expandedSkills, setExpandedSkills] = useState<Record<string, boolean>>({});
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getCareers()
      .then((res) => {
        const list: CareerRoleItem[] = res.careers || [];
        setCareers(list);
        const paramId = Number(searchParams.get('careerId'));
        const initialId = paramId || res.target_career_id || list[0]?.id || null;
        setSelectedCareerId(initialId);
      })
      .catch((err) => setError(err.message || 'Failed to load careers.'))
      .finally(() => setLoading(false));
  }, [searchParams]);

  useEffect(() => {
    if (!selectedCareerId) return;
    setGapLoading(true);
    setError(null);
    setExpandedSkills({});
    api
      .getSkillGaps(selectedCareerId)
      .then(setGapData)
      .catch((err) => setError(err.message || 'Failed to compute skill gaps.'))
      .finally(() => setGapLoading(false));
  }, [selectedCareerId]);

  const handleGenerateRoadmap = async () => {
    if (!selectedCareerId) return;
    setGenerating(true);
    setError(null);
    try {
      await api.generateRoadmap(selectedCareerId);
      navigate('/app/roadmap');
    } catch (err: any) {
      setError(err.message || 'Failed to generate roadmap.');
    } finally {
      setGenerating(false);
    }
  };

  const toggleSkill = (name: string) => {
    setExpandedSkills((prev) => ({ ...prev, [name]: !prev[name] }));
  };

  const groupedSections = useMemo(() => {
    const gaps = (gapData?.gaps || []).filter(
      (g) => statusFilter === 'all' || g.gap_category === statusFilter
    );
    const highMissing = gaps.filter(
      (g) => g.gap_category === 'missing' && g.learning_priority === 'High'
    );
    const partialAndProvisional = gaps.filter(
      (g) => g.gap_category === 'partial' || g.gap_category === 'provisional'
    );
    const unverifiedAndOtherMissing = gaps.filter(
      (g) =>
        g.gap_category === 'unverified' ||
        (g.gap_category === 'missing' && g.learning_priority !== 'High')
    );
    const matched = gaps.filter((g) => g.gap_category === 'matched');

    return [
      {
        key: 'high-missing',
        title: 'High-Priority Missing Skills',
        subtitle: 'Required role competencies not yet in your profile',
        accent: 'border-rose-500/30',
        items: highMissing,
      },
      {
        key: 'partial-prov',
        title: 'Partially Matched & Provisional Skills',
        subtitle: 'Skills needing deeper proficiency or higher assessment confidence',
        accent: 'border-blue-500/30',
        items: partialAndProvisional,
      },
      {
        key: 'unverified',
        title: 'Unverified & Preferred Gaps',
        subtitle: 'Resume-listed skills awaiting adaptive verification or preferred additions',
        accent: 'border-amber-500/30',
        items: unverifiedAndOtherMissing,
      },
      {
        key: 'matched',
        title: 'Fully Matched (Verified)',
        subtitle: 'Assessment-verified skills meeting or exceeding target role expectations',
        accent: 'border-emerald-500/30',
        items: matched,
      },
    ].filter((sec) => sec.items.length > 0);
  }, [gapData, statusFilter]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-7 w-7 animate-spin text-blue-600" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header & Target Role Selector */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Skill Gap Analysis</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Compare your assessment-verified proficiency against target role requirements.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            value={selectedCareerId || ''}
            onChange={(e) => setSelectedCareerId(Number(e.target.value))}
            aria-label="Target career role"
            className="h-10 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-900 px-3 text-sm font-medium"
          >
            {careers.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title}
              </option>
            ))}
          </select>
          <Button onClick={handleGenerateRoadmap} disabled={generating || !selectedCareerId}>
            {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Map className="h-4 w-4" />}
            Generate Learning Roadmap
          </Button>
        </div>
      </div>

      {error && (
        <Card className="p-4 border-rose-300 dark:border-rose-500/30 text-sm text-rose-600 dark:text-rose-400 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </Card>
      )}

      {gapLoading ? (
        <div className="flex items-center justify-center h-40">
          <Loader2 className="h-6 w-6 animate-spin text-blue-600" />
        </div>
      ) : !gapData ? (
        <Card className="p-10 text-center space-y-3">
          <Compass className="h-9 w-9 mx-auto text-slate-400" />
          <p className="text-sm text-slate-500">Select a target career role to analyze your skill gaps.</p>
        </Card>
      ) : (
        <>
          {/* A. Skill Overview Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
            <Card
              onClick={() => setStatusFilter(statusFilter === 'matched' ? 'all' : 'matched')}
              className={`p-4 cursor-pointer transition border-t-2 border-t-emerald-500 ${
                statusFilter === 'matched' ? 'ring-2 ring-emerald-500/40' : ''
              }`}
            >
              <div className="flex items-center justify-between text-xs text-slate-500">
                <span>Matched (Verified)</span>
                <CheckCircle2 className="h-4 w-4 text-emerald-500" />
              </div>
              <p className="text-2xl font-bold text-emerald-600 dark:text-emerald-400 mt-1">
                {gapData.summary.matched}
              </p>
            </Card>

            <Card
              onClick={() => setStatusFilter(statusFilter === 'partial' ? 'all' : 'partial')}
              className={`p-4 cursor-pointer transition border-t-2 border-t-blue-500 ${
                statusFilter === 'partial' ? 'ring-2 ring-blue-500/40' : ''
              }`}
            >
              <div className="flex items-center justify-between text-xs text-slate-500">
                <span>Partially Matched</span>
                <TrendingUp className="h-4 w-4 text-blue-500" />
              </div>
              <p className="text-2xl font-bold text-blue-600 dark:text-blue-400 mt-1">
                {gapData.summary.partial}
              </p>
            </Card>

            <Card
              onClick={() => setStatusFilter(statusFilter === 'provisional' ? 'all' : 'provisional')}
              className={`p-4 cursor-pointer transition border-t-2 border-t-violet-500 ${
                statusFilter === 'provisional' ? 'ring-2 ring-violet-500/40' : ''
              }`}
            >
              <div className="flex items-center justify-between text-xs text-slate-500">
                <span>Provisional</span>
                <HelpCircle className="h-4 w-4 text-violet-500" />
              </div>
              <p className="text-2xl font-bold text-violet-600 dark:text-violet-400 mt-1">
                {gapData.summary.provisional ?? 0}
              </p>
            </Card>

            <Card
              onClick={() => setStatusFilter(statusFilter === 'unverified' ? 'all' : 'unverified')}
              className={`p-4 cursor-pointer transition border-t-2 border-t-amber-500 ${
                statusFilter === 'unverified' ? 'ring-2 ring-amber-500/40' : ''
              }`}
            >
              <div className="flex items-center justify-between text-xs text-slate-500">
                <span>Unverified (Resume)</span>
                <AlertTriangle className="h-4 w-4 text-amber-500" />
              </div>
              <p className="text-2xl font-bold text-amber-600 dark:text-amber-400 mt-1">
                {gapData.summary.unverified}
              </p>
            </Card>

            <Card
              onClick={() => setStatusFilter(statusFilter === 'missing' ? 'all' : 'missing')}
              className={`p-4 cursor-pointer transition border-t-2 border-t-rose-500 ${
                statusFilter === 'missing' ? 'ring-2 ring-rose-500/40' : ''
              }`}
            >
              <div className="flex items-center justify-between text-xs text-slate-500">
                <span>Missing Skills</span>
                <XCircle className="h-4 w-4 text-rose-500" />
              </div>
              <p className="text-2xl font-bold text-rose-600 dark:text-rose-400 mt-1">
                {gapData.summary.missing}
              </p>
            </Card>
          </div>

          {/* E. Career Readiness Summary Banner */}
          {gapData.readiness_summary && (
            <Card className="p-5 bg-gradient-to-br from-blue-600/5 to-violet-600/5 border-blue-500/20 flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant="violet">Target: {gapData.career_title}</Badge>
                  <Badge variant="green">
                    {gapData.readiness_summary.required_matched}/{gapData.readiness_summary.required_total} Required Matched
                  </Badge>
                  <Badge variant="blue">
                    {gapData.readiness_summary.preferred_matched}/{gapData.readiness_summary.preferred_total} Preferred Matched
                  </Badge>
                </div>
                <p className="text-sm text-slate-700 dark:text-slate-300 pt-1">
                  {gapData.readiness_summary.explanation}
                </p>
              </div>
              <div className="flex flex-wrap gap-2 shrink-0">
                {(gapData.summary.unverified > 0 || (gapData.summary.provisional ?? 0) > 0) && (
                  <Link to="/app/assessment">
                    <Button size="sm" variant="outline">
                      <BrainCircuit className="h-4 w-4" /> Verify Skills
                    </Button>
                  </Link>
                )}
                {statusFilter !== 'all' && (
                  <Button size="sm" variant="ghost" onClick={() => setStatusFilter('all')}>
                    Show All
                  </Button>
                )}
              </div>
            </Card>
          )}

          {/* B, C, D. Priority-Grouped Interactive Comparison */}
          {groupedSections.length === 0 ? (
            <Card className="p-8 text-center text-sm text-slate-500">
              No skills match the selected status filter.
            </Card>
          ) : (
            <div className="space-y-5">
              {groupedSections.map((section) => (
                <Card key={section.key} className={`overflow-hidden ${section.accent}`}>
                  <div className="px-5 py-3.5 bg-slate-100/80 dark:bg-navy-950/70 border-b border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-1">
                    <div>
                      <h2 className="font-bold text-sm">{section.title}</h2>
                      <p className="text-xs text-slate-500">{section.subtitle}</p>
                    </div>
                    <Badge variant="neutral">{section.items.length} skill{section.items.length === 1 ? '' : 's'}</Badge>
                  </div>

                  <div className="divide-y divide-slate-200 dark:divide-slate-800">
                    {section.items.map((g) => {
                      const isOpen = Boolean(expandedSkills[g.skill_name]);
                      const currRank = getLevelRank(g.current_proficiency);
                      const reqRank = Math.max(1, getLevelRank(g.required_proficiency));
                      const fillPct = Math.min(100, Math.round((currRank / reqRank) * 100));
                      const isHigh = g.learning_priority === 'High';

                      return (
                        <div
                          key={g.skill_name}
                          className={isHigh ? 'border-l-4 border-l-rose-500' : ''}
                        >
                          <button
                            type="button"
                            onClick={() => toggleSkill(g.skill_name)}
                            className="w-full px-5 py-4 text-left hover:bg-slate-50 dark:hover:bg-navy-800/40 transition grid grid-cols-1 md:grid-cols-12 gap-3 items-center"
                          >
                            {/* Skill & Type */}
                            <div className="md:col-span-4 flex items-center gap-2.5">
                              <div>
                                <div className="flex flex-wrap items-center gap-2">
                                  <span className="font-semibold text-sm">{g.skill_name}</span>
                                  <Badge variant="neutral" className="capitalize">
                                    {g.requirement_type}
                                  </Badge>
                                </div>
                              </div>
                            </div>

                            {/* Status & Priority */}
                            <div className="md:col-span-3 flex flex-wrap items-center gap-1.5">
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
                              {g.learning_priority !== 'None' && (
                                <Badge variant={isHigh ? 'red' : 'amber'}>
                                  {g.learning_priority} Priority
                                </Badge>
                              )}
                            </div>

                            {/* Proficiency Comparison Bar */}
                            <div className="md:col-span-4 space-y-1">
                              <div className="flex justify-between text-xs">
                                <span className="text-slate-600 dark:text-slate-300 font-medium">
                                  {g.current_proficiency}
                                </span>
                                <span className="text-slate-400">
                                  Target: <strong className="text-slate-700 dark:text-slate-200">{g.required_proficiency}</strong>
                                </span>
                              </div>
                              <div className="w-full h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                                <div
                                  className={`h-full rounded-full transition-all duration-300 ${
                                    g.gap_category === 'matched'
                                      ? 'bg-emerald-500'
                                      : g.gap_category === 'partial'
                                      ? 'bg-blue-500'
                                      : g.gap_category === 'provisional'
                                      ? 'bg-violet-500'
                                      : 'bg-amber-500'
                                  }`}
                                  style={{ width: `${fillPct}%` }}
                                />
                              </div>
                            </div>

                            {/* Expand Chevron */}
                            <div className="md:col-span-1 flex justify-end">
                              <ChevronDown
                                className={`h-4 w-4 text-slate-400 transition-transform duration-200 ${
                                  isOpen ? 'rotate-180' : ''
                                }`}
                              />
                            </div>
                          </button>

                          {/* Expandable Skill Detail Area */}
                          <AnimatePresence initial={false}>
                            {isOpen && (
                              <motion.div
                                initial={{ height: 0, opacity: 0 }}
                                animate={{ height: 'auto', opacity: 1 }}
                                exit={{ height: 0, opacity: 0 }}
                                transition={{ duration: 0.2 }}
                                className="overflow-hidden bg-slate-50/70 dark:bg-navy-950/60 border-t border-slate-200/70 dark:border-slate-800/70"
                              >
                                <div className="px-5 py-4 grid sm:grid-cols-2 gap-4 text-xs">
                                  <div className="space-y-1.5">
                                    <p className="font-semibold uppercase tracking-wider text-slate-500">
                                      Why This Status
                                    </p>
                                    <p className="text-slate-700 dark:text-slate-300 leading-relaxed">
                                      {g.status_reason ||
                                        `Current: ${g.current_proficiency} vs Required: ${g.required_proficiency}.`}
                                    </p>
                                    {g.confidence_label && g.confidence_label !== 'None' && (
                                      <p className="text-slate-500">
                                        Verification: <strong className="capitalize">{g.verification_status}</strong> ({g.confidence_label})
                                      </p>
                                    )}
                                  </div>
                                  <div className="space-y-1.5">
                                    <p className="font-semibold uppercase tracking-wider text-slate-500">
                                      Improvement Needed
                                    </p>
                                    <p className="text-slate-700 dark:text-slate-300 leading-relaxed">
                                      {g.improvement_needed || 'Focus on bridging the proficiency gap.'}
                                    </p>
                                    <div className="pt-1 flex flex-wrap gap-2">
                                      {(g.gap_category === 'unverified' || g.gap_category === 'provisional') && (
                                        <Link to="/app/assessment">
                                          <Button size="sm" variant="outline">
                                            <BrainCircuit className="h-3.5 w-3.5" /> Verify in Assessment
                                          </Button>
                                        </Link>
                                      )}
                                      {g.gap_category !== 'matched' && (
                                        <Link to="/app/roadmap">
                                          <Button size="sm" variant="ghost">
                                            <Map className="h-3.5 w-3.5" /> Open Roadmap
                                          </Button>
                                        </Link>
                                      )}
                                    </div>
                                  </div>
                                </div>
                              </motion.div>
                            )}
                          </AnimatePresence>
                        </div>
                      );
                    })}
                  </div>
                </Card>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
