export interface User {
  id: number;
  full_name: string;
  email: string;
  college_name?: string | null;
  created_at: string;
}

export interface UserProfile {
  headline?: string | null;
  bio?: string | null;
  target_career_id?: number | null;
  career_interests: string[];
  graduation_year?: number | null;
  branch?: string | null;
  preferred_theme: 'light' | 'dark';
}

export interface ExtractedSkill {
  id: number;
  skill_name: string;
  category: string;
  skill_type: 'technical' | 'soft';
  evidence_snippet?: string | null;
  is_confirmed: boolean;
}

export interface ResumeData {
  id: number;
  filename: string;
  file_type: string;
  file_size_bytes: number;
  analysis_status: string;
  analyzed_at?: string | null;
  created_at: string;
  sections: Record<string, string>;
  extracted_skills: ExtractedSkill[];
  education: Array<{ id: number; institution?: string; degree?: string; year_range?: string; details?: string }>;
  projects: Array<{ id: number; title: string; description?: string; technologies: string[] }>;
  experience: Array<{ id: number; role: string; organization?: string; duration?: string; description?: string }>;
  certifications: Array<{ id: number; name: string; issuer?: string }>;
}

export interface UserSkill {
  id: number;
  skill_name: string;
  category: string;
  source: 'resume' | 'manual';
  resume_evidence?: string | null;
  is_confirmed: boolean;
  is_priority: boolean;
  verification_status: 'unverified' | 'provisional' | 'verified';
  proficiency_level: 'Unverified' | 'Beginner' | 'Intermediate' | 'Advanced';
  proficiency_score: number;
  confidence_score: number;
  confidence_label: string;
  last_assessed_at?: string | null;
  can_assess: boolean;
}

export interface AssessmentQuestion {
  id: number;
  skill_name: string;
  topic: string;
  difficulty: 'Beginner' | 'Intermediate' | 'Advanced';
  question_text: string;
  question_format: string;
  concept?: string | null;
  marks: number;
  options: Array<{ id: number; text: string }>;
}

export interface SkillAssessmentResultItem {
  skill_name: string;
  questions_asked: number;
  correct_count: number;
  incorrect_count?: number;
  raw_accuracy: number;
  proficiency_score: number;
  proficiency_level: string;
  confidence_score: number;
  confidence_label: string;
  evidence_sufficiency?: 'Sufficient' | 'Limited' | 'Insufficient' | string;
  verification_status?: string;
  recommendation?: string;
  topic_breakdown: Record<string, { correct: number; total: number; accuracy: number }>;
  strengths: string[];
  improvements: string[];
}

export interface AssessmentResultsResponse {
  session: {
    id: number;
    status: string;
    selected_skills: string[];
    deferred_skills: string[];
    questions_answered: number;
    initial_questions_answered?: number;
    followup_questions_answered?: number;
    max_questions?: number;
    correct_answers: number;
    incorrect_answers: number;
    overall_score: number;
    started_at: string;
    completed_at?: string | null;
  };
  skill_results: SkillAssessmentResultItem[];
  question_review: Array<{
    question_id: number;
    skill_name: string;
    topic: string;
    difficulty: string;
    question_text: string;
    selected_answer: string;
    correct_answer: string;
    is_correct: boolean;
    explanation: string;
  }>;
}

export interface CareerRecommendationItem {
  career_id: number;
  slug: string;
  title: string;
  category: string;
  description: string;
  stage: 'preliminary' | 'verified';
  compatibility_score: number;
  matching_skills: string[];
  partial_skills: string[];
  missing_skills: string[];
  explanation: string;
  next_steps: string[];
}

export interface CareerRoleItem {
  id: number;
  slug: string;
  title: string;
  category: string;
  description: string;
  responsibilities: string[];
  relevant_tools: string[];
  educational_background?: string | null;
  compatibility_score: number;
  matching_skills: string[];
  missing_skills: string[];
  is_target: boolean;
  requirements: Array<{
    skill_name: string;
    requirement_type: 'required' | 'preferred';
    expected_proficiency: string;
    weight: number;
  }>;
}

export interface SkillGapItem {
  skill_name: string;
  requirement_type: 'required' | 'preferred';
  gap_category: 'matched' | 'partial' | 'provisional' | 'missing' | 'unverified';
  verification_status?: string;
  confidence_label?: string;
  required_proficiency: string;
  current_proficiency: string;
  gap_magnitude: number;
  learning_priority: 'High' | 'Medium' | 'Low' | 'None';
  status_reason?: string;
  improvement_needed?: string;
}

export interface RoadmapStageItem {
  id: string;
  title: string;
  type: 'topic' | 'exercise' | 'project';
  weak_topic?: boolean;
}

export interface RoadmapStage {
  stage_key: string;
  title: string;
  items: RoadmapStageItem[];
}

export interface RoadmapTask {
  id: number;
  skill_name: string;
  current_level: string;
  target_level: string;
  priority: string;
  topics: string[];
  practice_tasks: string[];
  mini_project?: string | null;
  estimated_hours: number;
  hours_completed?: number;
  resources: Array<{ title: string; url: string }>;
  stages?: RoadmapStage[];
  completed_item_ids?: string[];
  item_progress?: { total: number; completed: number; percentage: number };
  status: 'not_started' | 'in_progress' | 'completed';
}

export interface LearningRoadmapData {
  id: number;
  career_id: number;
  career_title: string;
  created_at: string;
  total_estimated_hours?: number;
  hours_completed?: number;
  hours_remaining?: number;
  progress: {
    total: number;
    completed: number;
    in_progress: number;
    not_started: number;
    total_items?: number;
    completed_items?: number;
    percentage: number;
  };
  analytics?: {
    skill_comparison: Array<{
      skill: string;
      current_rank: number;
      target_rank: number;
      current_label: string;
      target_label: string;
      progress_pct: number;
      proficiency_score: number;
    }>;
    strongest_skills: Array<{
      skill_name: string;
      proficiency_level: string;
      proficiency_score: number;
    }>;
    skills_needing_improvement: Array<{
      skill_name: string;
      priority: string;
      current_level: string;
      target_level: string;
    }>;
  };
  motivation?: {
    streak_days: number;
    achievements: Array<{
      key: string;
      title: string;
      description: string;
      earned: boolean;
    }>;
    recent_activity: Array<{
      id: number;
      action_type: string;
      description: string;
      created_at: string;
    }>;
  };
  tasks: RoadmapTask[];
}

export interface CareerReportSummary {
  id: number;
  session_id?: number | null;
  title: string;
  report_type: string;
  overall_score: number;
  skills_assessed_count: number;
  verified_skills_count: number;
  target_career_title?: string | null;
  created_at: string;
}

export interface CareerReportSnapshot {
  overview: {
    report_title: string;
    report_type: string;
    generated_at: string;
    student: { full_name: string; email: string; college_name: string };
    session_id?: number | null;
    assessment_date?: string | null;
    overall_score: number;
    skills_assessed_count: number;
    verified_skills_count: number;
    provisional_skills_count: number;
    unverified_skills_count: number;
    target_career_title: string;
    career_readiness?: number;
    roadmap_completion_pct: number;
  };
  executive_summary: string;
  assessment_performance: {
    session_id?: number | null;
    status: string;
    questions_answered: number;
    initial_questions_answered?: number;
    followup_questions_answered?: number;
    correct_answers: number;
    incorrect_answers: number;
    overall_score: number;
    selected_skills: string[];
  };
  skill_results: SkillAssessmentResultItem[];
  verified_skills: {
    distribution: Record<string, number>;
    skills: Array<{
      skill_name: string;
      category: string;
      verification_status: string;
      proficiency_level: string;
      proficiency_score: number;
      confidence_score: number;
      confidence_label: string;
    }>;
  };
  career_recommendations: CareerRecommendationItem[];
  skill_gaps: {
    career_id?: number | null;
    career_title: string;
    summary: { matched: number; partial: number; provisional: number; unverified: number; missing: number };
    gaps: SkillGapItem[];
  };
  learning_roadmap: {
    career_title: string;
    completion_pct: number;
    total_hours: number;
    tasks: Array<{
      skill_name: string;
      current_level: string;
      target_level: string;
      priority: string;
      estimated_hours: number;
      status: string;
      stages?: RoadmapStage[];
      completed_item_ids?: string[];
    }>;
  };
  improvement_recommendations: Array<{
    area: string;
    priority: string;
    action: string;
  }>;
}
