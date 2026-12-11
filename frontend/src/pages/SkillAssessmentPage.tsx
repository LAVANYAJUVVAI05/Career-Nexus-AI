import { useEffect, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import {
  AlertTriangle,
  BrainCircuit,
  CheckCircle2,
  Download,
  Loader2,
  Play,
  XCircle,
} from 'lucide-react';
import { api } from '@/services/api';
import { AssessmentQuestion, AssessmentResultsResponse, UserSkill } from '@/types';
import { Badge, Button, Card, ProgressBar } from '@/components/ui/primitives';

export function SkillAssessmentPage() {
  const [userSkills, setUserSkills] = useState<UserSkill[]>([]);
  const [assessableSkills, setAssessableSkills] = useState<string[]>([]);
  const [skillQuestionCounts, setSkillQuestionCounts] = useState<Record<string, number>>({});
  const [selectedSkills, setSelectedSkills] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);

  // Active assessment state
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [deferredSkills, setDeferredSkills] = useState<string[]>([]);
  const [currentQ, setCurrentQ] = useState<AssessmentQuestion | null>(null);
  const [selectedOption, setSelectedOption] = useState<string>('');
  const [progress, setProgress] = useState({ answered: 0, max: 40 });
  const [submitting, setSubmitting] = useState(false);
  const [showExitConfirm, setShowExitConfirm] = useState(false);

  // Completed results
  const [results, setResults] = useState<AssessmentResultsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getSkills(), api.getActiveAssessment()])
      .then(async ([res, activeRes]) => {
        const list: UserSkill[] = res.skills || [];
        const assessable: string[] = res.assessable_skills || [];
        setUserSkills(list);
        setAssessableSkills(assessable);
        setSkillQuestionCounts(res.skill_question_counts || {});

        if (activeRes?.has_active && activeRes.session) {
          const s = activeRes.session;
          setSessionId(s.session_id);
          setDeferredSkills(s.deferred_skills || []);
          setProgress({ answered: s.questions_answered, max: s.max_questions });
          await fetchNextQuestion(s.session_id);
          return;
        }

        // Pre-select up to 3 priority or unverified assessable skills
        const pre = list
          .filter((s) => assessable.includes(s.skill_name))
          .sort((a, b) => Number(b.is_priority) - Number(a.is_priority))
          .slice(0, 3)
          .map((s) => s.skill_name);
        setSelectedSkills(pre.length ? pre : assessable.slice(0, 2));
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const toggleSkill = (name: string) => {
    setSelectedSkills((prev) =>
      prev.includes(name) ? prev.filter((s) => s !== name) : [...prev, name]
    );
  };

  const handleStart = async () => {
    if (selectedSkills.length === 0) {
      setError('Select at least one skill to begin.');
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      const startRes = await api.startAssessment(selectedSkills, 40);
      setSessionId(startRes.session_id);
      setDeferredSkills(startRes.deferred_skills || []);
      setProgress({ answered: 0, max: startRes.max_questions });
      await fetchNextQuestion(startRes.session_id);
    } catch (err: any) {
      setError(err.message || 'Could not start assessment.');
    } finally {
      setSubmitting(false);
    }
  };

  const fetchNextQuestion = async (sid: number) => {
    const res = await api.getNextQuestion(sid);
    setProgress({ answered: res.questions_answered, max: res.max_questions });
    if (res.completed || !res.question) {
      const compRes = await api.completeAssessment(sid);
      setResults(compRes);
      setCurrentQ(null);
    } else {
      setCurrentQ(res.question);
      setSelectedOption('');
    }
  };

  const handleSubmitAnswer = async () => {
    if (!sessionId || !currentQ || !selectedOption) return;
    setSubmitting(true);
    setError(null);
    try {
      const ansRes = await api.submitAnswer(sessionId, currentQ.id, selectedOption);
      if (!ansRes.has_next) {
        const compRes = await api.completeAssessment(sessionId);
        setResults(compRes);
        setCurrentQ(null);
      } else {
        await fetchNextQuestion(sessionId);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleReset = () => {
    setSessionId(null);
    setCurrentQ(null);
    setResults(null);
    setShowExitConfirm(false);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-7 w-7 animate-spin text-blue-600" />
      </div>
    );
  }

  // 3. Results View
  if (results) {
    return (
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <Badge variant="green" className="mb-2">Assessment Completed</Badge>
            <h1 className="text-2xl font-bold tracking-tight">
              Session #{results.session.id} Results
            </h1>
            <p className="text-sm text-slate-500">
              {results.session.correct_answers} correct out of {results.session.questions_answered} questions ({results.session.overall_score}%)
            </p>
          </div>
          <div className="flex gap-2.5">
            <Button
              variant="outline"
              onClick={() => api.downloadAssessmentPdf(results.session.id)}
            >
              <Download className="h-4 w-4" /> Download PDF Report
            </Button>
            <Button onClick={handleReset}>Start Another Session</Button>
          </div>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {results.skill_results.map((sr) => (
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
                      {sr.evidence_sufficiency} Evidence
                    </Badge>
                  )}
                </div>
              </div>
              <div className="text-xs text-slate-500 space-y-1">
                <p>
                  Answers: <strong className="text-emerald-600 dark:text-emerald-400">{sr.correct_count} correct</strong>
                  {' • '}
                  <strong className="text-rose-600 dark:text-rose-400">{sr.incorrect_count ?? (sr.questions_asked - sr.correct_count)} incorrect</strong>
                  {' '}({sr.raw_accuracy}%)
                </p>
                <p>Difficulty-Weighted Score: <strong className="text-slate-800 dark:text-slate-100">{sr.proficiency_score}%</strong></p>
                <p>Evidence Confidence: <strong className="text-violet-600 dark:text-violet-400">{sr.confidence_label} ({sr.confidence_score}%)</strong></p>
              </div>
              {sr.topic_breakdown && Object.keys(sr.topic_breakdown).length > 0 && (
                <div className="pt-1 flex flex-wrap gap-1.5">
                  {Object.entries(sr.topic_breakdown).map(([topic, stats]) => (
                    <span
                      key={topic}
                      className="text-[11px] px-2 py-0.5 rounded-md bg-slate-100 dark:bg-navy-950 text-slate-600 dark:text-slate-300"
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
                  Focus Areas: {sr.improvements.join(', ')}
                </p>
              )}
              {sr.recommendation && (
                <p className="text-[11px] text-slate-500 dark:text-slate-400 pt-1 border-t border-slate-200/60 dark:border-slate-800">
                  {sr.recommendation}
                </p>
              )}
            </Card>
          ))}
        </div>

        <Card className="p-6 space-y-4">
          <h2 className="font-bold text-lg">Question Review &amp; Explanations</h2>
          <div className="space-y-3">
            {results.question_review.map((qr, i) => (
              <div key={qr.question_id} className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-500">
                    Q{i + 1} • {qr.skill_name} • {qr.topic} ({qr.difficulty})
                  </span>
                  {qr.is_correct ? (
                    <Badge variant="green"><CheckCircle2 className="h-3 w-3" /> Correct</Badge>
                  ) : (
                    <Badge variant="red"><XCircle className="h-3 w-3" /> Incorrect</Badge>
                  )}
                </div>
                <p className="text-sm font-medium">{qr.question_text}</p>
                <p className="text-xs text-slate-500">
                  Your answer: <span className="font-medium text-slate-800 dark:text-slate-200">{qr.selected_answer}</span>
                  {!qr.is_correct && (
                    <> • Correct: <span className="font-medium text-emerald-600 dark:text-emerald-400">{qr.correct_answer}</span></>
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

  // 2. Active Assessment View
  if (sessionId && currentQ) {
    const pct = Math.round((progress.answered / progress.max) * 100);
    return (
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Adaptive Assessment • Session #{sessionId}
            </p>
            <h1 className="text-xl font-bold">
              Question {progress.answered + 1} of up to {progress.max}
            </h1>
          </div>
          <Button variant="outline" size="sm" onClick={() => setShowExitConfirm(true)}>
            Exit Assessment
          </Button>
        </div>

        <ProgressBar value={pct} />

        {deferredSkills.length > 0 && (
          <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-500/10 border border-amber-200 dark:border-amber-500/30 text-xs text-amber-700 dark:text-amber-300">
            Deferred to next session to stay within the 5-skill / {progress.max}-question session limit: {deferredSkills.join(', ')}
          </div>
        )}

        <AnimatePresence mode="wait">
          <motion.div
            key={currentQ.id}
            initial={{ opacity: 0, x: 16 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -16 }}
            transition={{ duration: 0.2 }}
          >
            <Card className="p-6 sm:p-8 space-y-6">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="blue">{currentQ.skill_name}</Badge>
                <Badge variant="violet">{currentQ.topic}</Badge>
                <Badge
                  variant={
                    currentQ.difficulty === 'Advanced'
                      ? 'red'
                      : currentQ.difficulty === 'Intermediate'
                      ? 'amber'
                      : 'green'
                  }
                >
                  {currentQ.difficulty}
                </Badge>
              </div>

              <h2 className="text-lg sm:text-xl font-semibold leading-snug">
                {currentQ.question_text}
              </h2>

              <div className="space-y-3">
                {currentQ.options.map((opt) => {
                  const isSelected = selectedOption === opt.text;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => setSelectedOption(opt.text)}
                      className={`w-full text-left p-4 rounded-xl border text-sm transition flex items-center gap-3 ${
                        isSelected
                          ? 'border-blue-600 bg-blue-600/10 text-blue-700 dark:text-blue-300 font-medium'
                          : 'border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700'
                      }`}
                    >
                      <span
                        className={`h-4 w-4 rounded-full border shrink-0 ${
                          isSelected ? 'border-4 border-blue-600' : 'border-slate-400'
                        }`}
                      />
                      <span>{opt.text}</span>
                    </button>
                  );
                })}
              </div>

              {error && <p className="text-xs text-rose-500">{error}</p>}

              <div className="flex justify-end pt-2">
                <Button
                  size="lg"
                  disabled={!selectedOption || submitting}
                  onClick={handleSubmitAnswer}
                >
                  {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Submit & Next'}
                </Button>
              </div>
            </Card>
          </motion.div>
        </AnimatePresence>

        {showExitConfirm && (
          <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-sm flex items-center justify-center p-4">
            <Card className="max-w-md w-full p-6 space-y-4">
              <div className="flex items-center gap-2 text-amber-500 font-bold">
                <AlertTriangle className="h-5 w-5" /> Exit Assessment?
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-300">
                Exiting now will discard uncompleted progress for this session.
              </p>
              <div className="flex justify-end gap-2">
                <Button variant="outline" onClick={() => setShowExitConfirm(false)}>Continue Quiz</Button>
                <Button variant="danger" onClick={handleReset}>Exit Session</Button>
              </div>
            </Card>
          </div>
        )}
      </div>
    );
  }

  // 1. Setup / Skill Selection View
  const resumeSkillNames = new Set(userSkills.map((s) => s.skill_name));
  const activePreviewSkills = selectedSkills.slice(0, 5);
  const dynamicInitialQuestions = Math.min(
    40,
    activePreviewSkills.reduce(
      (sum, sk) => sum + Math.min(skillQuestionCounts[sk] ?? 0, 5),
      0
    )
  );
  const dynamicMaxQuestions = Math.min(
    40,
    activePreviewSkills.reduce(
      (sum, sk) => sum + Math.min(skillQuestionCounts[sk] ?? 0, 8),
      0
    )
  );
  const dynamicFollowupQuestions = Math.max(0, dynamicMaxQuestions - dynamicInitialQuestions);
  const lowCoverageSelected = activePreviewSkills.filter(
    (sk) => (skillQuestionCounts[sk] ?? 0) > 0 && (skillQuestionCounts[sk] ?? 0) < 5
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Intelligent Adaptive Skill Assessment</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Select up to 5 skills per session (up to 5 initial topic-diverse questions + up to 3 adaptive follow-ups per skill, max 40 questions subject to question-bank availability).
        </p>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-500/10 border border-rose-200 dark:border-rose-500/30 text-sm text-rose-600">
          {error}
        </div>
      )}

      {selectedSkills.length > 5 && (
        <div className="p-3.5 rounded-xl bg-amber-50 dark:bg-amber-500/10 border border-amber-200 dark:border-amber-500/30 text-xs text-amber-700 dark:text-amber-300">
          You selected {selectedSkills.length} skills. To keep the assessment focused (up to 5 skills / 40 questions max), the first 5 will be assessed now and the remaining {selectedSkills.length - 5} will be deferred for your next session.
        </div>
      )}

      {lowCoverageSelected.length > 0 && (
        <div className="p-3.5 rounded-xl bg-blue-50 dark:bg-blue-500/10 border border-blue-200 dark:border-blue-500/30 text-xs text-blue-700 dark:text-blue-300">
          Limited question-bank coverage for: {lowCoverageSelected.map((s) => `${s} (${skillQuestionCounts[s]} available)`).join(', ')}. The session will adapt to available questions.
        </div>
      )}

      <Card className="p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-bold text-base flex items-center gap-2">
            <BrainCircuit className="h-5 w-5 text-blue-500" /> Choose Skills to Verify
          </h2>
          <div className="flex items-center gap-2">
            <Badge variant="violet">
              {selectedSkills.length > 0
                ? `${dynamicInitialQuestions} initial${dynamicFollowupQuestions > 0 ? ` + up to ${dynamicFollowupQuestions} follow-up` : ''} (max ${dynamicMaxQuestions})`
                : '0 questions'}
            </Badge>
            <Badge variant="blue">{selectedSkills.length} Selected</Badge>
          </div>
        </div>

        <div className="grid sm:grid-cols-2 md:grid-cols-3 gap-3">
          {assessableSkills.map((skill) => {
            const isSelected = selectedSkills.includes(skill);
            const inProfile = resumeSkillNames.has(skill);
            const qCount = skillQuestionCounts[skill] ?? 0;
            return (
              <button
                key={skill}
                type="button"
                onClick={() => toggleSkill(skill)}
                className={`p-3.5 rounded-xl border text-left transition flex items-center justify-between ${
                  isSelected
                    ? 'border-blue-600 bg-blue-600/10'
                    : 'border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700'
                }`}
              >
                <div>
                  <p className="font-semibold text-sm">{skill}</p>
                  <p className="text-[11px] text-slate-500">
                    {inProfile ? 'In your skill profile' : 'Question bank'} • {qCount} question{qCount === 1 ? '' : 's'}
                  </p>
                </div>
                {isSelected && <CheckCircle2 className="h-4 w-4 text-blue-600 shrink-0" />}
              </button>
            );
          })}
        </div>

        <div className="flex justify-end pt-2">
          <Button size="lg" onClick={handleStart} disabled={submitting || selectedSkills.length === 0}>
            {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            Start Adaptive Assessment
          </Button>
        </div>
      </Card>
    </div>
  );
}
