import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from '@/context/AuthContext';
import { ThemeProvider } from '@/context/ThemeContext';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { AppLayout } from '@/layouts/AppLayout';
import { LandingPage } from '@/pages/LandingPage';
import { LoginPage } from '@/pages/LoginPage';
import { RegisterPage } from '@/pages/RegisterPage';
import { OverviewPage } from '@/pages/OverviewPage';
import { ResumeAnalyzerPage } from '@/pages/ResumeAnalyzerPage';
import { MySkillsPage } from '@/pages/MySkillsPage';
import { SkillAssessmentPage } from '@/pages/SkillAssessmentPage';
import { CareerExplorerPage } from '@/pages/CareerExplorerPage';
import { SkillGapPage } from '@/pages/SkillGapPage';
import { LearningRoadmapPage } from '@/pages/LearningRoadmapPage';
import { AssessmentHistoryPage } from '@/pages/AssessmentHistoryPage';
import { AssessmentDetailsPage } from '@/pages/AssessmentDetailsPage';
import { ReportsPage } from '@/pages/ReportsPage';
import { ProfilePage } from '@/pages/ProfilePage';
import { SettingsPage } from '@/pages/SettingsPage';

export function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            <Route element={<ProtectedRoute />}>
              <Route path="/app" element={<AppLayout />}>
                <Route index element={<Navigate to="/app/overview" replace />} />
                <Route path="overview" element={<OverviewPage />} />
                <Route path="resume" element={<ResumeAnalyzerPage />} />
                <Route path="skills" element={<MySkillsPage />} />
                <Route path="assessment" element={<SkillAssessmentPage />} />
                <Route path="careers" element={<CareerExplorerPage />} />
                <Route path="skill-gaps" element={<SkillGapPage />} />
                <Route path="roadmap" element={<LearningRoadmapPage />} />
                <Route path="history" element={<AssessmentHistoryPage />} />
                <Route path="history/:sessionId" element={<AssessmentDetailsPage />} />
                <Route path="reports" element={<ReportsPage />} />
                <Route path="profile" element={<ProfilePage />} />
                <Route path="settings" element={<SettingsPage />} />
              </Route>
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
