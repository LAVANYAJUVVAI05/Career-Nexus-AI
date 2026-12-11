import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { BrainCircuit, Loader2, Plus, Search, Star, Trash2 } from 'lucide-react';
import { api } from '@/services/api';
import { UserSkill } from '@/types';
import { Badge, Button, Card, Input, ProgressBar } from '@/components/ui/primitives';

export function MySkillsPage() {
  const [skills, setSkills] = useState<UserSkill[]>([]);
  const [categories, setCategories] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [catFilter, setCatFilter] = useState('All');
  const [statusFilter, setStatusFilter] = useState('all');
  const [newSkillName, setNewSkillName] = useState('');
  const [newSkillCat, setNewSkillCat] = useState('Programming Languages');
  const [feedback, setFeedback] = useState<string | null>(null);

  const loadSkills = async () => {
    setLoading(true);
    try {
      const res = await api.getSkills();
      setSkills(res.skills || []);
      setCategories(res.categories || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSkills();
  }, []);

  const filtered = useMemo(() => {
    return skills.filter((s) => {
      const matchesSearch = s.skill_name.toLowerCase().includes(search.toLowerCase());
      const matchesCat = catFilter === 'All' || s.category === catFilter;
      const matchesStatus = statusFilter === 'all' || s.verification_status === statusFilter;
      return matchesSearch && matchesCat && matchesStatus;
    });
  }, [skills, search, catFilter, statusFilter]);

  const handleTogglePriority = async (skill: UserSkill) => {
    const res = await api.patchSkills([
      { skill_name: skill.skill_name, is_priority: !skill.is_priority, action: 'upsert' },
    ]);
    setSkills(res.skills);
  };

  const handleDelete = async (skillName: string) => {
    const res = await api.patchSkills([{ skill_name: skillName, action: 'delete' }]);
    setSkills(res.skills);
  };

  const handleAddSkill = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSkillName.trim()) return;
    const res = await api.patchSkills([
      { skill_name: newSkillName.trim(), category: newSkillCat, action: 'upsert' },
    ]);
    setSkills(res.skills);
    setFeedback(`Added "${newSkillName.trim()}" as unverified. Take an assessment to verify.`);
    setNewSkillName('');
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
          <h1 className="text-2xl font-bold tracking-tight">My Skills Profile</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Proficiency and evidence confidence are tracked separately. Star priority skills for your next assessment.
          </p>
        </div>
        <Link to="/app/assessment">
          <Button size="sm">
            <BrainCircuit className="h-4 w-4" /> Assess Priority Skills
          </Button>
        </Link>
      </div>

      {feedback && (
        <div className="p-3 rounded-xl bg-blue-50 dark:bg-blue-500/10 border border-blue-200 dark:border-blue-500/30 text-sm text-blue-700 dark:text-blue-300">
          {feedback}
        </div>
      )}

      {/* Add & Filter Controls */}
      <Card className="p-4 space-y-4">
        <form onSubmit={handleAddSkill} className="flex flex-col sm:flex-row gap-2.5">
          <Input
            placeholder="Add a skill manually (e.g., Python, SQL, PyTorch)..."
            value={newSkillName}
            onChange={(e) => setNewSkillName(e.target.value)}
            className="flex-1"
          />
          <select
            value={newSkillCat}
            onChange={(e) => setNewSkillCat(e.target.value)}
            className="h-10 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 px-3 text-sm"
          >
            {categories.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
          <Button type="submit">
            <Plus className="h-4 w-4" /> Add Skill
          </Button>
        </form>

        <div className="flex flex-col md:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="h-4 w-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <Input
              placeholder="Filter skills by name..."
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
            <option value="All">All Categories</option>
            {categories.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="h-10 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 px-3 text-sm"
          >
            <option value="all">All Statuses</option>
            <option value="verified">Verified</option>
            <option value="provisional">Provisional</option>
            <option value="unverified">Unverified</option>
          </select>
        </div>
      </Card>

      {/* Skills Grid */}
      {filtered.length === 0 ? (
        <Card className="p-10 text-center space-y-3">
          <p className="text-sm text-slate-500">No skills match your filters. Upload a resume or add skills above.</p>
          <Link to="/app/resume">
            <Button size="sm" variant="outline">Upload Resume</Button>
          </Link>
        </Card>
      ) : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filtered.map((s) => (
            <Card key={s.id} className="p-5 flex flex-col justify-between space-y-4">
              <div className="space-y-2.5">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-bold text-base">{s.skill_name}</h3>
                    <p className="text-xs text-slate-500">{s.category}</p>
                  </div>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => handleTogglePriority(s)}
                      title="Toggle priority for assessment"
                      className={`p-1.5 rounded-lg transition ${
                        s.is_priority ? 'text-amber-500 bg-amber-500/10' : 'text-slate-400 hover:bg-slate-100 dark:hover:bg-navy-800'
                      }`}
                    >
                      <Star className="h-4 w-4" fill={s.is_priority ? 'currentColor' : 'none'} />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(s.skill_name)}
                      title="Remove skill"
                      className="p-1.5 rounded-lg text-slate-400 hover:text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-500/10"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                <div className="flex flex-wrap gap-1.5">
                  <Badge
                    variant={
                      s.verification_status === 'verified'
                        ? 'green'
                        : s.verification_status === 'provisional'
                        ? 'blue'
                        : 'amber'
                    }
                  >
                    {s.verification_status.toUpperCase()}
                  </Badge>
                  <Badge variant="violet">{s.proficiency_level}</Badge>
                  <Badge variant="neutral">{s.confidence_label}</Badge>
                </div>

                {s.resume_evidence && (
                  <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2">
                    Evidence: {s.resume_evidence}
                  </p>
                )}
              </div>

              <div className="space-y-2 pt-2 border-t border-slate-200/70 dark:border-slate-800">
                <div className="flex justify-between text-xs">
                  <span className="text-slate-500">Proficiency Score</span>
                  <span className="font-semibold">{s.proficiency_score.toFixed(1)}%</span>
                </div>
                <ProgressBar value={s.proficiency_score} />
                <div className="flex justify-between text-[11px] text-slate-400">
                  <span>Confidence: {s.confidence_score.toFixed(0)}%</span>
                  <span>
                    {s.last_assessed_at
                      ? `Assessed ${new Date(s.last_assessed_at).toLocaleDateString()}`
                      : 'Not yet assessed'}
                  </span>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
