import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, Compass, GitCompare, Loader2, Search, Target } from 'lucide-react';
import { api } from '@/services/api';
import { CareerRecommendationItem, CareerRoleItem } from '@/types';
import { Badge, Button, Card, Input, ProgressBar } from '@/components/ui/primitives';

export function CareerExplorerPage() {
  const navigate = useNavigate();
  const [careers, setCareers] = useState<CareerRoleItem[]>([]);
  const [recs, setRecs] = useState<CareerRecommendationItem[]>([]);
  const [stage, setStage] = useState<'preliminary' | 'verified'>('preliminary');
  const [selectedCareer, setSelectedCareer] = useState<CareerRoleItem | null>(null);
  const [search, setSearch] = useState('');
  const [catFilter, setCatFilter] = useState('All');
  const [loading, setLoading] = useState(true);
  const [settingTarget, setSettingTarget] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [cRes, rRes] = await Promise.all([api.getCareers(), api.getCareerRecommendations()]);
      setCareers(cRes.careers || []);
      setRecs(rRes.top_recommendations || []);
      setStage(rRes.stage || 'preliminary');
      if (cRes.careers?.length) {
        const target = cRes.careers.find((c: CareerRoleItem) => c.is_target) || cRes.careers[0];
        setSelectedCareer(target);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const categories = useMemo(
    () => ['All', ...Array.from(new Set(careers.map((c) => c.category)))],
    [careers]
  );

  const filtered = useMemo(() => {
    return careers.filter((c) => {
      const mSearch =
        c.title.toLowerCase().includes(search.toLowerCase()) ||
        c.description.toLowerCase().includes(search.toLowerCase());
      const mCat = catFilter === 'All' || c.category === catFilter;
      return mSearch && mCat;
    });
  }, [careers, search, catFilter]);

  const handleSetTarget = async (careerId: number) => {
    setSettingTarget(true);
    try {
      await api.updateProfile({ target_career_id: careerId });
      await loadData();
    } finally {
      setSettingTarget(false);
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
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Career Explorer &amp; Recommendations</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Showing <strong className="text-blue-600 dark:text-blue-400">{stage === 'verified' ? 'Stage 2 (Verified)' : 'Stage 1 (Preliminary)'}</strong> compatibility scores.
          </p>
        </div>
      </div>

      {/* Top Recommendations Strip */}
      {recs.length > 0 && (
        <div className="grid md:grid-cols-3 gap-4">
          {recs.slice(0, 3).map((r) => (
            <Card key={r.career_id} className="p-5 space-y-3 border-blue-500/20">
              <div className="flex items-center justify-between">
                <Badge variant={r.stage === 'verified' ? 'green' : 'amber'}>
                  {r.stage === 'verified' ? 'Verified Match' : 'Preliminary'}
                </Badge>
                <span className="text-xl font-extrabold text-blue-600 dark:text-blue-400">
                  {r.compatibility_score}%
                </span>
              </div>
              <h3 className="font-bold text-base">{r.title}</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">{r.explanation}</p>
              <div className="flex gap-2 pt-1">
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => {
                    const found = careers.find((c) => c.id === r.career_id);
                    if (found) setSelectedCareer(found);
                  }}
                >
                  Inspect Role
                </Button>
                <Button
                  size="sm"
                  onClick={() => navigate(`/app/skill-gaps?careerId=${r.career_id}`)}
                >
                  <GitCompare className="h-3.5 w-3.5" /> Skill Gaps
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Search & Filter */}
      <Card className="p-4 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <Input
            placeholder="Search career roles..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9"
          />
        </div>
        <select
          value={catFilter}
          onChange={(e) => setCatFilter(e.target.value)}
          className="h-10 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 px-3 text-sm"
        >
          {categories.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
      </Card>

      {/* Catalogue + Detail Split */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 space-y-3">
          {filtered.map((c) => (
            <Card
              key={c.id}
              onClick={() => setSelectedCareer(c)}
              className={`p-4 cursor-pointer transition ${
                selectedCareer?.id === c.id
                  ? 'border-blue-600 ring-1 ring-blue-600/40'
                  : 'hover:border-slate-300 dark:hover:border-slate-700'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="font-bold text-sm">{c.title}</h3>
                    {c.is_target && <Badge variant="green">Target</Badge>}
                  </div>
                  <p className="text-xs text-slate-500">{c.category}</p>
                </div>
                <span className="text-sm font-bold text-blue-600 dark:text-blue-400">
                  {c.compatibility_score}%
                </span>
              </div>
              <ProgressBar value={c.compatibility_score} className="mt-3" />
            </Card>
          ))}
        </div>

        <div className="lg:col-span-7">
          {selectedCareer ? (
            <Card className="p-6 space-y-5 sticky top-20">
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
                <div>
                  <Badge variant="violet" className="mb-2">{selectedCareer.category}</Badge>
                  <h2 className="text-2xl font-bold">{selectedCareer.title}</h2>
                  <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
                    {selectedCareer.description}
                  </p>
                </div>
                <div className="text-right shrink-0">
                  <p className="text-xs text-slate-500">Compatibility</p>
                  <p className="text-3xl font-extrabold text-blue-600 dark:text-blue-400">
                    {selectedCareer.compatibility_score}%
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap gap-2.5">
                <Button
                  size="sm"
                  disabled={selectedCareer.is_target || settingTarget}
                  onClick={() => handleSetTarget(selectedCareer.id)}
                >
                  {selectedCareer.is_target ? (
                    <>
                      <CheckCircle2 className="h-4 w-4" /> Current Target Career
                    </>
                  ) : (
                    <>
                      <Target className="h-4 w-4" /> Set as Target Career
                    </>
                  )}
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => navigate(`/app/skill-gaps?careerId=${selectedCareer.id}`)}
                >
                  <GitCompare className="h-4 w-4" /> View Skill Gaps
                </Button>
              </div>

              <div className="space-y-2">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Required &amp; Preferred Skills
                </h4>
                <div className="grid sm:grid-cols-2 gap-2">
                  {selectedCareer.requirements.map((req) => (
                    <div
                      key={req.skill_name}
                      className="p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs"
                    >
                      <span className="font-medium">{req.skill_name}</span>
                      <div className="flex items-center gap-1.5">
                        <Badge variant={req.requirement_type === 'required' ? 'blue' : 'neutral'}>
                          {req.expected_proficiency}
                        </Badge>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="space-y-2">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Key Responsibilities
                </h4>
                <ul className="space-y-1.5 text-sm text-slate-600 dark:text-slate-300 list-disc pl-5">
                  {selectedCareer.responsibilities.map((resp, idx) => (
                    <li key={idx}>{resp}</li>
                  ))}
                </ul>
              </div>

              <div className="space-y-2">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Relevant Tools &amp; Background
                </h4>
                <div className="flex flex-wrap gap-1.5">
                  {selectedCareer.relevant_tools.map((t) => (
                    <Badge key={t} variant="neutral">{t}</Badge>
                  ))}
                </div>
                {selectedCareer.educational_background && (
                  <p className="text-xs text-slate-500 pt-1">{selectedCareer.educational_background}</p>
                )}
              </div>
            </Card>
          ) : (
            <Card className="p-8 text-center text-sm text-slate-500">
              <Compass className="h-8 w-8 mx-auto mb-2 text-slate-400" />
              Select a career role to inspect details.
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
