const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

function getToken(): string | null {
  return localStorage.getItem('cnai_token');
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> || {}),
  };

  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errData = await res.json();
      if (typeof errData.detail === 'string') {
        message = errData.detail;
      } else if (Array.isArray(errData.detail) && errData.detail[0]?.msg) {
        message = errData.detail[0].msg;
      }
    } catch {
      // ignore json parse failure
    }
    throw new ApiError(message, res.status);
  }

  return res.json() as Promise<T>;
}

export const api = {
  // Auth
  register: (data: any) =>
    request<{ access_token: string; user: any }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  login: (data: any) =>
    request<{ access_token: string; user: any }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  me: () => request<{ user: any; profile: any }>('/auth/me'),
  updateProfile: (data: any) =>
    request<{ user: any; profile: any }>('/auth/profile', {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),
  updatePassword: (data: any) =>
    request<{ message: string }>('/auth/password', {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  // Resume
  uploadResume: (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return request<any>('/resume/upload', { method: 'POST', body: fd });
  },
  getResume: () => request<{ has_resume: boolean; resume: any }>('/resume'),
  reanalyzeResume: () => request<any>('/resume/analyze', { method: 'POST' }),
  patchResumeSkills: (skills: any[]) =>
    request<any>('/resume/skills', {
      method: 'PATCH',
      body: JSON.stringify({ skills }),
    }),

  // Skills
  getSkills: () => request<any>('/skills'),
  patchSkills: (items: any[]) =>
    request<any>('/skills', { method: 'PATCH', body: JSON.stringify({ items }) }),

  // Assessment
  startAssessment: (selected_skills: string[], max_questions = 40) =>
    request<any>('/assessment/start', {
      method: 'POST',
      body: JSON.stringify({ selected_skills, max_questions }),
    }),
  getActiveAssessment: () => request<any>('/assessment/active'),
  getNextQuestion: (sessionId: number) => request<any>(`/assessment/${sessionId}/next`),
  submitAnswer: (sessionId: number, question_id: number, selected_answer: string) =>
    request<any>(`/assessment/${sessionId}/answer`, {
      method: 'POST',
      body: JSON.stringify({ question_id, selected_answer }),
    }),
  completeAssessment: (sessionId: number) =>
    request<any>(`/assessment/${sessionId}/complete`, { method: 'POST' }),
  getAssessmentHistory: () => request<{ sessions: any[] }>('/assessment/history'),
  getAssessmentResults: (sessionId: number) => request<any>(`/assessment/${sessionId}/results`),

  // Careers & Skill Gaps
  getCareers: () => request<{ careers: any[]; target_career_id: number | null }>('/careers'),
  getCareerRecommendations: () => request<any>('/careers/recommendations'),
  getCareerDetail: (careerId: number) => request<any>(`/careers/${careerId}`),
  getSkillGaps: (careerId: number) => request<any>(`/skill-gaps/${careerId}`),

  // Roadmap
  generateRoadmap: (career_id: number) =>
    request<any>('/roadmap/generate', {
      method: 'POST',
      body: JSON.stringify({ career_id }),
    }),
  getRoadmap: () => request<{ has_roadmap: boolean; roadmap: any }>('/roadmap'),
  updateRoadmapTask: (
    taskId: number,
    payload: string | { status?: string; toggle_item_id?: string; completed_item_ids?: string[] }
  ) =>
    request<any>(`/roadmap/tasks/${taskId}`, {
      method: 'PATCH',
      body: JSON.stringify(typeof payload === 'string' ? { status: payload } : payload),
    }),

  // Dashboard
  getDashboardSummary: () => request<any>('/dashboard/summary'),
  getDashboardAnalytics: () => request<any>('/dashboard/analytics'),

  // Reports
  getReports: () => request<{ reports: any[]; completed_sessions: any[] }>('/reports'),
  generateReport: (session_id?: number, report_type: 'assessment' | 'career' = 'assessment') =>
    request<{ report: any; snapshot: any }>('/reports/generate', {
      method: 'POST',
      body: JSON.stringify({ session_id: session_id ?? null, report_type }),
    }),
  getReportDetail: (reportId: number) =>
    request<{ report: any; snapshot: any }>(`/reports/${reportId}`),
  downloadSavedReportPdf: async (reportId: number) => {
    const token = getToken();
    const res = await fetch(`${API_BASE}/reports/${reportId}/pdf`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      throw new ApiError('Failed to download PDF report', res.status);
    }
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `career_nexus_report_${reportId}.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  },
  downloadAssessmentPdf: async (sessionId: number) => {
    const token = getToken();
    const res = await fetch(`${API_BASE}/reports/assessment/${sessionId}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      throw new ApiError('Failed to download PDF report', res.status);
    }
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `career_nexus_report_session_${sessionId}.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  },
};
