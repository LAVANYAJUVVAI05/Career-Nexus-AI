import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  BrainCircuit,
  CheckCircle2,
  FileText,
  Loader2,
  Plus,
  RefreshCw,
  UploadCloud,
} from 'lucide-react';
import { api } from '@/services/api';
import { ResumeData } from '@/types';
import { Badge, Button, Card, Input } from '@/components/ui/primitives';

export function ResumeAnalyzerPage() {
  const [resume, setResume] = useState<ResumeData | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [reanalyzing, setReanalyzing] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [newSkill, setNewSkill] = useState('');
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; msg: string } | null>(null);

  const loadResume = async () => {
    setLoading(true);
    try {
      const res = await api.getResume();
      setResume(res.has_resume ? res.resume : null);
    } catch (err: any) {
      setFeedback({ type: 'error', msg: err.message });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadResume();
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const ext = file.name.split('.').pop()?.toLowerCase();
    if (ext !== 'pdf' && ext !== 'docx') {
      setFeedback({ type: 'error', msg: 'Only PDF and DOCX files are supported.' });
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setFeedback({ type: 'error', msg: 'File size must be under 10 MB.' });
      return;
    }
    setFeedback(null);
    setSelectedFile(file);
  };

  const handleUpload = async () => {
    if (!selectedFile) return;
    setUploading(true);
    setFeedback(null);
    try {
      const data = await api.uploadResume(selectedFile);
      setResume(data);
      setSelectedFile(null);
      setFeedback({
        type: 'success',
        msg: `Analyzed "${data.filename}" and extracted ${data.extracted_skills.length} skills. Note: skills remain Unverified until assessed.`,
      });
    } catch (err: any) {
      setFeedback({ type: 'error', msg: err.message || 'Resume upload failed.' });
    } finally {
      setUploading(false);
    }
  };

  const handleReanalyze = async () => {
    setReanalyzing(true);
    setFeedback(null);
    try {
      const data = await api.reanalyzeResume();
      setResume(data);
      setFeedback({ type: 'success', msg: 'Resume re-analyzed successfully.' });
    } catch (err: any) {
      setFeedback({ type: 'error', msg: err.message });
    } finally {
      setReanalyzing(false);
    }
  };

  const handleToggleSkill = async (skillName: string, currentConfirmed: boolean) => {
    try {
      const updated = await api.patchResumeSkills([
        { skill_name: skillName, is_confirmed: !currentConfirmed },
      ]);
      setResume(updated);
    } catch (err: any) {
      setFeedback({ type: 'error', msg: err.message });
    }
  };

  const handleAddManualSkill = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSkill.trim()) return;
    try {
      const updated = await api.patchResumeSkills([
        { skill_name: newSkill.trim(), is_confirmed: true },
      ]);
      setResume(updated);
      setNewSkill('');
      setFeedback({ type: 'success', msg: `Added "${newSkill.trim()}" to your confirmed resume skills.` });
    } catch (err: any) {
      setFeedback({ type: 'error', msg: err.message });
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
          <h1 className="text-2xl font-bold tracking-tight">Smart Resume Analyzer</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Upload your PDF or DOCX resume to extract structured sections and normalized skills.
          </p>
        </div>
        {resume && (
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={handleReanalyze} disabled={reanalyzing}>
              {reanalyzing ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
              Re-analyze
            </Button>
            <Link to="/app/assessment">
              <Button size="sm">
                <BrainCircuit className="h-4 w-4" /> Verify Skills
              </Button>
            </Link>
          </div>
        )}
      </div>

      {feedback && (
        <div
          className={`p-3.5 rounded-xl border text-sm flex items-center gap-2.5 ${
            feedback.type === 'success'
              ? 'bg-emerald-50 dark:bg-emerald-500/10 border-emerald-200 dark:border-emerald-500/30 text-emerald-700 dark:text-emerald-300'
              : 'bg-rose-50 dark:bg-rose-500/10 border-rose-200 dark:border-rose-500/30 text-rose-700 dark:text-rose-300'
          }`}
        >
          {feedback.type === 'success' ? <CheckCircle2 className="h-4 w-4 shrink-0" /> : <AlertCircle className="h-4 w-4 shrink-0" />}
          <span>{feedback.msg}</span>
        </div>
      )}

      {/* Upload Box */}
      <Card className="p-6">
        <div className="border-2 border-dashed border-slate-300 dark:border-slate-700 rounded-2xl p-8 text-center space-y-4">
          <div className="h-12 w-12 rounded-2xl bg-blue-600/10 text-blue-600 dark:text-blue-400 flex items-center justify-center mx-auto">
            <UploadCloud className="h-6 w-6" />
          </div>
          <div>
            <p className="font-semibold">Upload PDF or DOCX Resume</p>
            <p className="text-xs text-slate-500 mt-1">Maximum file size: 10 MB • Text-based PDF or Word document</p>
          </div>
          <div className="flex flex-col sm:flex-row items-center justify-center gap-3">
            <label className="cursor-pointer">
              <input type="file" accept=".pdf,.docx" onChange={handleFileChange} className="hidden" />
              <span className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 text-sm font-medium hover:bg-slate-50 dark:hover:bg-navy-800">
                <FileText className="h-4 w-4" /> Choose File
              </span>
            </label>
            {selectedFile && (
              <div className="flex items-center gap-3">
                <span className="text-xs text-slate-600 dark:text-slate-300">
                  {selectedFile.name} ({(selectedFile.size / 1024).toFixed(1)} KB)
                </span>
                <Button size="sm" onClick={handleUpload} disabled={uploading}>
                  {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Upload & Analyze'}
                </Button>
              </div>
            )}
          </div>
        </div>
      </Card>

      {/* Extracted Details */}
      {resume && (
        <div className="grid lg:grid-cols-12 gap-6">
          {/* Skills Column */}
          <Card className="lg:col-span-7 p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="font-bold text-lg">Extracted &amp; Confirmed Skills</h2>
                <p className="text-xs text-slate-500">
                  Click a skill to confirm/unconfirm. Resume-listed skills are marked{' '}
                  <span className="font-semibold text-amber-500">Unverified</span> until assessed.
                </p>
              </div>
              <Badge variant="blue">{resume.extracted_skills.filter((s) => s.is_confirmed).length} Confirmed</Badge>
            </div>

            <form onSubmit={handleAddManualSkill} className="flex gap-2">
              <Input
                placeholder="Add a missing skill (e.g., PyTorch, Docker, SQL)..."
                value={newSkill}
                onChange={(e) => setNewSkill(e.target.value)}
              />
              <Button type="submit" size="md">
                <Plus className="h-4 w-4" /> Add
              </Button>
            </form>

            <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
              {resume.extracted_skills.map((s) => (
                <div
                  key={s.id}
                  onClick={() => handleToggleSkill(s.skill_name, s.is_confirmed)}
                  className={`p-3 rounded-xl border cursor-pointer transition flex items-start justify-between gap-3 ${
                    s.is_confirmed
                      ? 'border-blue-500/30 bg-blue-500/5'
                      : 'border-slate-200 dark:border-slate-800 opacity-60'
                  }`}
                >
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-sm">{s.skill_name}</span>
                      <Badge variant="neutral">{s.category}</Badge>
                      <Badge variant="amber">Resume-Listed</Badge>
                    </div>
                    {s.evidence_snippet && (
                      <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-1">
                        Evidence: {s.evidence_snippet}
                      </p>
                    )}
                  </div>
                  <Badge variant={s.is_confirmed ? 'green' : 'neutral'}>
                    {s.is_confirmed ? 'Confirmed' : 'Excluded'}
                  </Badge>
                </div>
              ))}
            </div>
          </Card>

          {/* Structured Sections Column */}
          <div className="lg:col-span-5 space-y-4">
            <Card className="p-5 space-y-2">
              <h3 className="font-bold text-base">Education</h3>
              {resume.education.length ? (
                resume.education.map((e) => (
                  <div key={e.id} className="text-xs border-l-2 border-blue-500 pl-3 py-1">
                    <p className="font-semibold">{e.institution}</p>
                    <p className="text-slate-500">{e.degree || e.details}</p>
                    {e.year_range && <p className="text-slate-400">{e.year_range}</p>}
                  </div>
                ))
              ) : (
                <p className="text-xs text-slate-500">No education section detected.</p>
              )}
            </Card>

            <Card className="p-5 space-y-2">
              <h3 className="font-bold text-base">Projects</h3>
              {resume.projects.length ? (
                resume.projects.map((p) => (
                  <div key={p.id} className="text-xs border-l-2 border-violet-500 pl-3 py-1 space-y-1">
                    <p className="font-semibold">{p.title}</p>
                    <p className="text-slate-500 line-clamp-2">{p.description}</p>
                    {p.technologies.length > 0 && (
                      <div className="flex flex-wrap gap-1">
                        {p.technologies.map((t) => (
                          <Badge key={t} variant="neutral">{t}</Badge>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              ) : (
                <p className="text-xs text-slate-500">No projects detected.</p>
              )}
            </Card>

            <Card className="p-5 space-y-2">
              <h3 className="font-bold text-base">Experience &amp; Certifications</h3>
              {resume.experience.map((ex) => (
                <div key={ex.id} className="text-xs border-l-2 border-emerald-500 pl-3 py-1">
                  <p className="font-semibold">{ex.role}</p>
                  <p className="text-slate-500 line-clamp-2">{ex.description}</p>
                </div>
              ))}
              {resume.certifications.map((c) => (
                <div key={c.id} className="text-xs flex items-center justify-between py-1">
                  <span className="font-medium">{c.name}</span>
                  {c.issuer && <span className="text-slate-400">{c.issuer}</span>}
                </div>
              ))}
              {!resume.experience.length && !resume.certifications.length && (
                <p className="text-xs text-slate-500">No experience or certifications detected.</p>
              )}
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
