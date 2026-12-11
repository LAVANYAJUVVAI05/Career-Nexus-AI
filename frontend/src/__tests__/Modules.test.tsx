import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { api } from '@/services/api';
import { SkillAssessmentPage } from '@/pages/SkillAssessmentPage';
import { LearningRoadmapPage } from '@/pages/LearningRoadmapPage';
import { ReportsPage } from '@/pages/ReportsPage';
import { SkillGapPage } from '@/pages/SkillGapPage';
import { AssessmentHistoryPage } from '@/pages/AssessmentHistoryPage';
import { AssessmentDetailsPage } from '@/pages/AssessmentDetailsPage';

describe('Enhanced Core Module UIs', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('SkillAssessmentPage displays initial vs follow-up question counts dynamically', async () => {
    vi.spyOn(api, 'getSkills').mockResolvedValue({
      skills: [{ id: 1, skill_name: 'Python', is_priority: true }],
      assessable_skills: ['Python', 'Communication'],
      skill_question_counts: { Python: 10, Communication: 3 },
    });
    vi.spyOn(api, 'getActiveAssessment').mockResolvedValue({ has_active: false });

    render(
      <MemoryRouter>
        <SkillAssessmentPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/5 initial \+ up to 3 follow-up \(max 8\)/i)).toBeInTheDocument();
    });
  });

  it('LearningRoadmapPage renders expandable stages and interactive task checkboxes', async () => {
    const mockRoadmap = {
      id: 1,
      career_id: 1,
      career_title: 'Machine Learning Engineer',
      created_at: new Date().toISOString(),
      total_estimated_hours: 10,
      progress: {
        total: 1,
        completed: 0,
        in_progress: 0,
        not_started: 1,
        total_items: 1,
        completed_items: 0,
        percentage: 0,
      },
      tasks: [
        {
          id: 10,
          skill_name: 'Python',
          current_level: 'Beginner',
          target_level: 'Advanced',
          priority: 'High',
          topics: ['Decorators'],
          practice_tasks: ['Build CLI'],
          estimated_hours: 10,
          resources: [],
          stages: [
            {
              stage_key: 'core',
              title: 'Core Concepts',
              items: [
                { id: 'python:core:decorators', title: 'Decorators & Closures', type: 'topic', weak_topic: true },
              ],
            },
          ],
          completed_item_ids: [],
          item_progress: { total: 1, completed: 0, percentage: 0 },
          status: 'not_started',
        },
      ],
    };

    vi.spyOn(api, 'getRoadmap').mockResolvedValue({ has_roadmap: true, roadmap: mockRoadmap });
    const updateSpy = vi.spyOn(api, 'updateRoadmapTask').mockResolvedValue({
      has_roadmap: true,
      roadmap: {
        ...mockRoadmap,
        progress: { ...mockRoadmap.progress, completed: 1, completed_items: 1, percentage: 100 },
        tasks: [{ ...mockRoadmap.tasks[0], completed_item_ids: ['python:core:decorators'], status: 'completed', item_progress: { total: 1, completed: 1, percentage: 100 } }],
      },
    });

    render(
      <MemoryRouter>
        <LearningRoadmapPage />
      </MemoryRouter>
    );

    const itemBtn = await screen.findByText(/Decorators & Closures/i);
    expect(screen.getByText(/Focus Area/i)).toBeInTheDocument();
    fireEvent.click(itemBtn);

    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith(10, { toggle_item_id: 'python:core:decorators' });
      expect(screen.getAllByText(/100%/i).length).toBeGreaterThan(0);
    });
  });

  it('ReportsPage lists saved snapshots and opens interactive report viewer', async () => {
    const summary = {
      id: 5,
      session_id: 2,
      title: 'Assessment #2 Career Intelligence Report',
      report_type: 'assessment',
      overall_score: 85,
      skills_assessed_count: 2,
      verified_skills_count: 2,
      target_career_title: 'ML Engineer',
      created_at: new Date().toISOString(),
    };
    const snapshot = {
      overview: {
        report_title: 'Assessment #2 Career Intelligence Report',
        report_type: 'assessment',
        generated_at: new Date().toISOString(),
        student: { full_name: 'Aarav', email: 'aarav@example.com', college_name: 'ABC' },
        session_id: 2,
        overall_score: 85,
        skills_assessed_count: 2,
        verified_skills_count: 2,
        provisional_skills_count: 0,
        unverified_skills_count: 0,
        target_career_title: 'ML Engineer',
        roadmap_completion_pct: 50,
      },
      executive_summary: 'Aarav demonstrated strong verified proficiency.',
      assessment_performance: {
        session_id: 2,
        status: 'completed',
        questions_answered: 10,
        correct_answers: 8,
        incorrect_answers: 2,
        overall_score: 80,
        selected_skills: ['Python'],
      },
      skill_results: [],
      verified_skills: { distribution: { Advanced: 1, Intermediate: 1, Beginner: 0, Unverified: 0 }, skills: [] },
      career_recommendations: [],
      skill_gaps: { career_title: 'ML Engineer', summary: { matched: 1, partial: 0, provisional: 0, unverified: 0, missing: 1 }, gaps: [] },
      learning_roadmap: { career_title: 'ML Engineer', completion_pct: 50, total_hours: 12, tasks: [] },
      improvement_recommendations: [],
    };

    vi.spyOn(api, 'getReports').mockResolvedValue({ reports: [summary], completed_sessions: [] });
    vi.spyOn(api, 'getReportDetail').mockResolvedValue({ report: summary, snapshot });

    render(
      <MemoryRouter>
        <ReportsPage />
      </MemoryRouter>
    );

    const viewBtn = await screen.findByRole('button', { name: /View Report/i });
    expect(screen.getByText(/Snapshot #5/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Session #2/i).length).toBeGreaterThan(0);
    fireEvent.click(viewBtn);

    await waitFor(() => {
      expect(screen.getByText(/Aarav demonstrated strong verified proficiency\./i)).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Print Preview/i })).toBeInTheDocument();
    });
  });

  it('SkillGapPage renders priority groups, readiness summary, and expandable skill details', async () => {
    vi.spyOn(api, 'getCareers').mockResolvedValue({
      careers: [{ id: 1, title: 'AI Engineer' }],
      target_career_id: 1,
    });
    vi.spyOn(api, 'getSkillGaps').mockResolvedValue({
      career_id: 1,
      career_title: 'AI Engineer',
      summary: { matched: 1, partial: 1, provisional: 0, unverified: 0, missing: 1 },
      readiness_summary: {
        required_matched: 1,
        required_total: 3,
        preferred_matched: 0,
        preferred_total: 0,
        explanation: 'You have verified 1 of 3 required skills for AI Engineer.',
      },
      gaps: [
        {
          skill_name: 'FastAPI',
          requirement_type: 'required',
          gap_category: 'missing',
          verification_status: 'missing',
          confidence_label: 'None',
          required_proficiency: 'Intermediate',
          current_proficiency: 'None',
          gap_magnitude: 2,
          learning_priority: 'High',
          status_reason: 'FastAPI was not found in your confirmed skills.',
          improvement_needed: 'Learn FastAPI fundamentals up to Intermediate level.',
        },
        {
          skill_name: 'Python',
          requirement_type: 'required',
          gap_category: 'partial',
          verification_status: 'verified',
          confidence_label: 'High confidence',
          required_proficiency: 'Advanced',
          current_proficiency: 'Intermediate',
          gap_magnitude: 1,
          learning_priority: 'Medium',
          status_reason: 'Verified at Intermediate, below Advanced.',
          improvement_needed: 'Bridge from Intermediate to Advanced.',
        },
        {
          skill_name: 'NLP',
          requirement_type: 'required',
          gap_category: 'matched',
          verification_status: 'verified',
          confidence_label: 'High confidence',
          required_proficiency: 'Intermediate',
          current_proficiency: 'Advanced',
          gap_magnitude: 0,
          learning_priority: 'None',
          status_reason: 'Verified Advanced meets Intermediate requirement.',
          improvement_needed: 'No gap — maintain proficiency.',
        },
      ],
    });

    render(
      <MemoryRouter>
        <SkillGapPage />
      </MemoryRouter>
    );

    expect(await screen.findByText(/You have verified 1 of 3 required skills for AI Engineer\./i)).toBeInTheDocument();
    expect(screen.getByText(/High-Priority Missing Skills/i)).toBeInTheDocument();

    fireEvent.click(screen.getByText('FastAPI'));
    await waitFor(() => {
      expect(screen.getByText(/FastAPI was not found in your confirmed skills\./i)).toBeInTheDocument();
      expect(screen.getByText(/Learn FastAPI fundamentals up to Intermediate level\./i)).toBeInTheDocument();
    });
  });

  it('AssessmentHistoryPage Details button navigates to AssessmentDetailsPage for the selected session', async () => {
    vi.spyOn(api, 'getAssessmentHistory').mockResolvedValue({
      sessions: [
        {
          id: 7,
          status: 'completed',
          selected_skills: ['Python', 'NLP'],
          questions_answered: 10,
          overall_score: 80,
          started_at: new Date().toISOString(),
          skill_results: [],
        },
      ],
    });
    const detailSpy = vi.spyOn(api, 'getAssessmentResults').mockResolvedValue({
      session: {
        id: 7,
        status: 'completed',
        selected_skills: ['Python', 'NLP'],
        deferred_skills: [],
        questions_answered: 10,
        initial_questions_answered: 8,
        followup_questions_answered: 2,
        correct_answers: 8,
        incorrect_answers: 2,
        overall_score: 80,
        started_at: new Date().toISOString(),
        completed_at: new Date().toISOString(),
      },
      skill_results: [
        {
          skill_name: 'Python',
          questions_asked: 5,
          correct_count: 4,
          incorrect_count: 1,
          raw_accuracy: 80,
          proficiency_score: 76,
          proficiency_level: 'Intermediate',
          confidence_score: 75,
          confidence_label: 'High confidence',
          evidence_sufficiency: 'Sufficient',
          topic_breakdown: {},
          strengths: ['Functions'],
          improvements: ['Decorators'],
        },
      ],
      question_review: [
        {
          question_id: 1,
          skill_name: 'Python',
          topic: 'Functions',
          difficulty: 'Beginner',
          question_text: 'What does a function without return yield?',
          selected_answer: 'None',
          correct_answer: 'None',
          is_correct: true,
          explanation: 'Functions without return implicitly return None.',
        },
      ],
    });

    render(
      <MemoryRouter initialEntries={['/app/history']}>
        <Routes>
          <Route path="/app/history" element={<AssessmentHistoryPage />} />
          <Route path="/app/history/:sessionId" element={<AssessmentDetailsPage />} />
        </Routes>
      </MemoryRouter>
    );

    const detailsBtn = await screen.findByRole('button', { name: /Details/i });
    fireEvent.click(detailsBtn);

    await waitFor(() => {
      expect(detailSpy).toHaveBeenCalledWith(7);
      expect(screen.getByText(/Assessment Session #7 Details/i)).toBeInTheDocument();
      expect(screen.getByText(/8 initial \+ 2 adaptive follow-up/i)).toBeInTheDocument();
      expect(screen.getByText(/Functions without return implicitly return None\./i)).toBeInTheDocument();
    });
  });
});
