import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  BrainCircuit,
  CheckCircle2,
  Compass,
  FileSearch,
  GitCompare,
  Layers,
  Map,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from 'lucide-react';
import { ThemeToggle } from '@/components/ThemeToggle';
import { Badge, Button, Card } from '@/components/ui/primitives';

export function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-navy-950 text-slate-900 dark:text-slate-100">
      {/* 1. Professional Navigation Bar */}
      <header className="sticky top-0 z-40 border-b border-slate-200/80 dark:border-slate-800/80 bg-white/80 dark:bg-navy-950/80 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-blue-600 to-violet-600 flex items-center justify-center text-white shadow-sm">
              <Sparkles className="h-5 w-5" />
            </div>
            <span className="font-bold text-base tracking-tight">Career Nexus AI</span>
          </Link>

          <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-slate-600 dark:text-slate-300">
            <a href="#how-it-works" className="hover:text-blue-600 dark:hover:text-blue-400 transition">How It Works</a>
            <a href="#features" className="hover:text-blue-600 dark:hover:text-blue-400 transition">Features</a>
            <a href="#adaptive" className="hover:text-blue-600 dark:hover:text-blue-400 transition">Adaptive Engine</a>
            <a href="#careers" className="hover:text-blue-600 dark:hover:text-blue-400 transition">Career Preview</a>
          </nav>

          <div className="flex items-center gap-3">
            <ThemeToggle />
            <Link to="/login">
              <Button variant="ghost" size="sm">Sign In</Button>
            </Link>
            <Link to="/register">
              <Button size="sm">
                Get Started <ArrowRight className="h-3.5 w-3.5" />
              </Button>
            </Link>
          </div>
        </div>
      </header>

      {/* 2-5. Hero Section, Headline, Description, Get Started CTA */}
      <section className="relative overflow-hidden pt-16 pb-24 lg:pt-24 lg:pb-32">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid lg:grid-cols-12 gap-12 items-center">
            <motion.div
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5 }}
              className="lg:col-span-7 space-y-6"
            >
              <Badge variant="blue" className="px-3 py-1 text-xs">
                <Sparkles className="h-3.5 w-3.5" />
                AI-Powered Career Intelligence Platform
              </Badge>

              <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight leading-[1.1]">
                Your Skills. Your Potential.{' '}
                <span className="bg-gradient-to-r from-blue-600 to-violet-600 bg-clip-text text-transparent">
                  Your Career.
                </span>
              </h1>

              <p className="text-lg text-slate-600 dark:text-slate-300 max-w-2xl leading-relaxed">
                Resumes only show what you claim. Career Nexus AI analyzes your resume with NLP,
                verifies your real proficiency through short adaptive skill assessments, and delivers
                evidence-based career recommendations, skill gap diagnostics, and personalized learning roadmaps.
              </p>

              <div className="flex flex-wrap items-center gap-4 pt-2">
                <Link to="/register">
                  <Button size="lg">
                    Get Started Free <ArrowRight className="h-4 w-4" />
                  </Button>
                </Link>
                <a href="#how-it-works">
                  <Button variant="outline" size="lg">
                    Explore Workflow
                  </Button>
                </a>
              </div>

              <div className="grid grid-cols-3 gap-4 pt-6 max-w-lg border-t border-slate-200 dark:border-slate-800">
                <div>
                  <p className="text-2xl font-bold text-blue-600 dark:text-blue-400">NLP</p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">Resume & Skill Extraction</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-violet-600 dark:text-violet-400">Adaptive</p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">Dynamic Difficulty Engine</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-emerald-600 dark:text-emerald-400">Explainable</p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">Evidence-Based Matching</p>
                </div>
              </div>
            </motion.div>

            {/* Interactive Preview Card */}
            <motion.div
              initial={{ opacity: 0, scale: 0.97 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.5, delay: 0.1 }}
              className="lg:col-span-5"
            >
              <Card className="p-6 space-y-5 shadow-xl border-slate-200 dark:border-slate-800">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Career Readiness Snapshot
                    </p>
                    <h3 className="text-lg font-bold mt-0.5">Evidence-Verified Profile</h3>
                  </div>
                  <Badge variant="green">Stage 2 Verified</Badge>
                </div>

                <div className="space-y-3">
                  {[
                    { skill: 'Python', level: 'Advanced', conf: 'High Confidence', pct: 86, color: 'bg-blue-600' },
                    { skill: 'Machine Learning', level: 'Intermediate', conf: 'High Confidence', pct: 72, color: 'bg-violet-600' },
                    { skill: 'SQL', level: 'Intermediate', conf: 'Moderate Confidence', pct: 64, color: 'bg-emerald-500' },
                  ].map((item) => (
                    <div key={item.skill} className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200/70 dark:border-slate-800">
                      <div className="flex items-center justify-between text-sm font-medium mb-1.5">
                        <span>{item.skill}</span>
                        <span className="text-xs text-slate-500 dark:text-slate-400">
                          {item.level} • {item.conf}
                        </span>
                      </div>
                      <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                        <div className={`h-full rounded-full ${item.color}`} style={{ width: `${item.pct}%` }} />
                      </div>
                    </div>
                  ))}
                </div>

                <div className="p-3.5 rounded-xl bg-blue-50 dark:bg-blue-500/10 border border-blue-200/70 dark:border-blue-500/20 flex items-center justify-between">
                  <div>
                    <p className="text-xs text-blue-700 dark:text-blue-300 font-medium">Top Recommended Role</p>
                    <p className="text-sm font-bold">Machine Learning Engineer</p>
                  </div>
                  <span className="text-lg font-extrabold text-blue-600 dark:text-blue-400">84%</span>
                </div>
              </Card>
            </motion.div>
          </div>
        </div>
      </section>

      {/* 6. How Career Nexus AI Works */}
      <section id="how-it-works" className="py-20 border-t border-slate-200/80 dark:border-slate-800/80 bg-white dark:bg-navy-900/40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <Badge variant="violet" className="mb-3">Continuous Intelligence Loop</Badge>
            <h2 className="text-3xl font-bold tracking-tight">How Career Nexus AI Works</h2>
            <p className="text-slate-600 dark:text-slate-400 mt-3">
              From raw resume upload to verified skill evidence and actionable career preparation in four connected stages.
            </p>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {[
              {
                step: '01',
                title: 'Upload & Parse Resume',
                desc: 'PyMuPDF and python-docx extract text, sections, projects, and normalized skills using NLP.',
                icon: FileSearch,
              },
              {
                step: '02',
                title: 'Adaptive Assessment',
                desc: 'Short, non-repetitive assessments dynamically adjust difficulty based on your live answers.',
                icon: BrainCircuit,
              },
              {
                step: '03',
                title: 'Proficiency & Confidence',
                desc: 'Difficulty-weighted scoring separates raw accuracy from evidence confidence.',
                icon: ShieldCheck,
              },
              {
                step: '04',
                title: 'Careers & Roadmap',
                desc: 'Explainable role matching, skill gap diagnostics, and a trackable learning roadmap.',
                icon: Map,
              },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <Card key={item.step} className="p-6 hover:border-blue-500/40 transition-colors">
                  <div className="flex items-center justify-between mb-4">
                    <div className="h-10 w-10 rounded-xl bg-blue-600/10 text-blue-600 dark:text-blue-400 flex items-center justify-center">
                      <Icon className="h-5 w-5" />
                    </div>
                    <span className="text-xs font-bold text-slate-400">{item.step}</span>
                  </div>
                  <h3 className="font-bold text-base mb-2">{item.title}</h3>
                  <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">{item.desc}</p>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      {/* 7. Core Feature Showcase */}
      <section id="features" className="py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl mb-12">
            <Badge variant="blue" className="mb-3">Platform Capabilities</Badge>
            <h2 className="text-3xl font-bold tracking-tight">Built for Real Skill Discovery</h2>
          </div>

          <div className="grid md:grid-cols-3 gap-6">
            {[
              {
                title: 'Smart Resume Analyzer',
                desc: 'Distinguishes resume-listed, user-confirmed, and assessment-verified skills—never blindly trusting keywords.',
                icon: Layers,
              },
              {
                title: 'Interactive Skill Gap Matrix',
                desc: 'Compares your verified profile against target role expectations across Matched, Partial, Missing, and Unverified categories.',
                icon: GitCompare,
              },
              {
                title: 'Downloadable PDF Reports',
                desc: 'Export real, session-backed PDF career intelligence reports for academic reviews, mentors, and placement prep.',
                icon: TrendingUp,
              },
            ].map((f) => {
              const Icon = f.icon;
              return (
                <Card key={f.title} className="p-6 space-y-3">
                  <div className="h-10 w-10 rounded-xl bg-violet-600/10 text-violet-600 dark:text-violet-400 flex items-center justify-center">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="font-bold text-lg">{f.title}</h3>
                  <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">{f.desc}</p>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      {/* 8. Adaptive Assessment Explanation */}
      <section id="adaptive" className="py-20 border-t border-slate-200/80 dark:border-slate-800/80 bg-white dark:bg-navy-900/40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-2 gap-12 items-center">
          <div className="space-y-4">
            <Badge variant="violet">Core AIML Innovation</Badge>
            <h2 className="text-3xl font-bold tracking-tight">
              Intelligent Adaptive Skill Assessment
            </h2>
            <p className="text-slate-600 dark:text-slate-400 leading-relaxed">
              Instead of long, static quizzes, our adaptive engine selects 3 initial topic-diverse questions per skill
              and up to 2 targeted follow-ups only when evidence is inconclusive—capped at 15 questions per session.
            </p>
            <ul className="space-y-2.5 text-sm text-slate-700 dark:text-slate-300 pt-2">
              <li className="flex items-center gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-500 shrink-0" />
                Beginner correct answers step up to Intermediate and Advanced.
              </li>
              <li className="flex items-center gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-500 shrink-0" />
                Incorrect answers adaptively calibrate downward to pinpoint true level.
              </li>
              <li className="flex items-center gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-500 shrink-0" />
                Ceiling guards prevent easy-question streaks from inflating proficiency.
              </li>
            </ul>
          </div>

          <Card className="p-6 space-y-4">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Live Difficulty Adaptation Path
            </p>
            <div className="space-y-3">
              {[
                { q: 'Q1 • Fundamentals', diff: 'Beginner', outcome: 'Correct → Step Up', badge: 'green' as const },
                { q: 'Q2 • Data Structures', diff: 'Intermediate', outcome: 'Correct → Step Up', badge: 'blue' as const },
                { q: 'Q3 • Practical Programming', diff: 'Advanced', outcome: 'Incorrect → Targeted Follow-up', badge: 'amber' as const },
                { q: 'Q4 • OOP & Decorators', diff: 'Intermediate', outcome: 'Correct → Evidence Sufficient', badge: 'violet' as const },
              ].map((step) => (
                <div key={step.q} className="flex items-center justify-between p-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-navy-950">
                  <div>
                    <p className="text-sm font-semibold">{step.q}</p>
                    <p className="text-xs text-slate-500">{step.diff}</p>
                  </div>
                  <Badge variant={step.badge}>{step.outcome}</Badge>
                </div>
              ))}
            </div>
          </Card>
        </div>
      </section>

      {/* 9. Career Recommendation Preview */}
      <section id="careers" className="py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <Badge variant="blue" className="mb-3">Explainable Recommendations</Badge>
            <h2 className="text-3xl font-bold tracking-tight">Discover Roles Backed by Evidence</h2>
          </div>
          <div className="grid md:grid-cols-3 gap-6">
            {[
              { role: 'Machine Learning Engineer', match: '84%', skills: ['Python', 'Machine Learning', 'SQL'] },
              { role: 'Data Scientist', match: '78%', skills: ['Python', 'Data Analysis', 'Statistics'] },
              { role: 'AI / NLP Engineer', match: '74%', skills: ['Python', 'NLP', 'FastAPI'] },
            ].map((c) => (
              <Card key={c.role} className="p-6 space-y-4">
                <div className="flex items-center justify-between">
                  <Compass className="h-5 w-5 text-blue-600 dark:text-blue-400" />
                  <span className="text-xl font-extrabold text-blue-600 dark:text-blue-400">{c.match}</span>
                </div>
                <h3 className="font-bold text-lg">{c.role}</h3>
                <div className="flex flex-wrap gap-1.5">
                  {c.skills.map((s) => (
                    <Badge key={s} variant="neutral">{s}</Badge>
                  ))}
                </div>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* 10. Why Career Nexus AI */}
      <section className="py-16 border-t border-slate-200/80 dark:border-slate-800/80 bg-white dark:bg-navy-900/40">
        <div className="max-w-4xl mx-auto px-4 text-center space-y-6">
          <h2 className="text-3xl font-bold tracking-tight">Ready to Measure Your Real Potential?</h2>
          <p className="text-slate-600 dark:text-slate-400">
            Stop guessing which skills to put on your resume. Verify your proficiency, uncover skill gaps, and follow a personalized roadmap.
          </p>
          <Link to="/register" className="inline-block">
            <Button size="lg">
              Create Your Student Account <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
        </div>
      </section>

      {/* 11. Footer */}
      <footer className="border-t border-slate-200 dark:border-slate-800 py-8 text-center text-xs text-slate-500 dark:text-slate-400">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-2">
          <span>© {new Date().getFullYear()} Career Nexus AI — B.Tech AI & ML Final-Year Project</span>
          <span>Your Skills. Your Potential. Your Career.</span>
        </div>
      </footer>
    </div>
  );
}
