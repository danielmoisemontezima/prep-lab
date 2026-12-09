import { Suspense, lazy, type ReactNode } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { isStaff, useAuth } from "./auth";
import Layout from "./components/Layout";
import { PageLoader } from "./components/ui";
import AdminPage from "./pages/AdminPage";
import DashboardPage from "./pages/DashboardPage";
import LeaderboardPage from "./pages/LeaderboardPage";
import LearnPage from "./pages/LearnPage";
import LoginPage from "./pages/LoginPage";
import ProfilePage from "./pages/ProfilePage";
import TeacherLayout from "./pages/teacher/TeacherLayout";
import TeacherOverview from "./pages/teacher/TeacherOverview";
import TeacherStudents from "./pages/teacher/TeacherStudents";
import StudentDetail from "./pages/teacher/StudentDetail";
import TeacherSubmissions from "./pages/teacher/TeacherSubmissions";
import TeacherExercises from "./pages/teacher/TeacherExercises";
import TeacherAnalytics from "./pages/teacher/TeacherAnalytics";

const ExercisePage = lazy(() => import("./pages/ExercisePage"));
const SubmissionReview = lazy(() => import("./pages/teacher/SubmissionReview"));
const ExerciseEditor = lazy(() => import("./pages/teacher/ExerciseEditor"));
function RequireAuth({ children, staff, admin }: { children: ReactNode; staff?: boolean; admin?: boolean }) {
  const { user, loading } = useAuth();
  const loc = useLocation();
  if (loading) return <PageLoader />;
  if (!user) return <Navigate to="/login" replace state={{ from: loc.pathname }} />;
  if (staff && !isStaff(user)) return <Navigate to="/" replace />;
  if (admin && user.role !== "admin") return <Navigate to="/" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Suspense fallback={<PageLoader />}>
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        element={
          <RequireAuth>
            <Layout />
          </RequireAuth>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="learn" element={<LearnPage />} />
        <Route path="exercise/:id" element={<ExercisePage />} />
        <Route path="leaderboard" element={<LeaderboardPage />} />
        <Route path="profile" element={<ProfilePage />} />
        <Route
          path="teacher"
          element={
            <RequireAuth staff>
              <TeacherLayout />
            </RequireAuth>
          }
        >
          <Route index element={<TeacherOverview />} />
          <Route path="students" element={<TeacherStudents />} />
          <Route path="students/:id" element={<StudentDetail />} />
          <Route path="submissions" element={<TeacherSubmissions />} />
          <Route path="submissions/:id" element={<SubmissionReview />} />
          <Route path="exercises" element={<TeacherExercises />} />
          <Route path="exercises/new" element={<ExerciseEditor />} />
          <Route path="exercises/:id" element={<ExerciseEditor />} />
          <Route path="analytics" element={<TeacherAnalytics />} />
        </Route>
        <Route
          path="admin"
          element={
            <RequireAuth admin>
              <AdminPage />
            </RequireAuth>
          }
        />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
    </Suspense>
  );
}
