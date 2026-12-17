import React, { Suspense, lazy, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { UIProvider } from './context/UIContext';
import { PageLoader } from './components/LoadingSpinner';
import LoadError from './components/LoadError';

// Lazy load pages
const LandingPage = lazy(() => import('./pages/landing/LandingPage'));
const DemoPage = lazy(() => import('./pages/demo/DemoPage'));
const LoginPage = lazy(() => import('./pages/auth/LoginPage'));
const RegisterPage = lazy(() => import('./pages/auth/RegisterPage'));

const CitizenLayout = lazy(() => import('./layouts/CitizenLayout'));
const CitizenDashboard = lazy(() => import('./pages/citizen/CitizenDashboard'));
const NewComplaintPage = lazy(() => import('./pages/citizen/NewComplaintPage'));
const MyComplaintsPage = lazy(() => import('./pages/citizen/MyComplaintsPage'));
const ComplaintDetailPage = lazy(() => import('./pages/citizen/ComplaintDetailPage'));
const CitizenChatBot = lazy(() => import('./pages/citizen/CitizenChatBot'));

const AdminLayout = lazy(() => import('./layouts/AdminLayout'));
const AdminDashboard = lazy(() => import('./pages/admin/AdminDashboard'));
const AdminComplaintsPage = lazy(() => import('./pages/admin/AdminComplaintsPage'));
const AdminMapPage = lazy(() => import('./pages/admin/AdminMapPage'));
const AdminWorkersPage = lazy(() => import('./pages/admin/AdminWorkersPage'));
const AdminAnalyticsPage = lazy(() => import('./pages/admin/AdminAnalyticsPage'));
const AdminRoutesPage = lazy(() => import('./pages/admin/AdminRoutesPage'));
const AdminAlertsPage = lazy(() => import('./pages/admin/AdminAlertsPage'));

const WorkerLayout = lazy(() => import('./layouts/WorkerLayout'));
const WorkerDashboard = lazy(() => import('./pages/worker/WorkerDashboard'));
const WorkerTasksPage = lazy(() => import('./pages/worker/WorkerTasksPage'));
const WorkerTaskDetailPage = lazy(() => import('./pages/worker/WorkerTaskDetailPage'));
const WorkerPerformancePage = lazy(() => import('./pages/worker/WorkerPerformancePage'));

const homeOf = (user) => `/${user.role}/dashboard`;

function ProtectedRoute({ children, role }) {
  const { user, loading, offline, retry } = useAuth();
  const location = useLocation();
  if (loading) return <PageLoader />;
  if (offline) return <LoadError message="Cannot reach the server. Check that it is running and you are online." onRetry={retry} />;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  if (role && user.role !== role) return <Navigate to={homeOf(user)} replace />;
  return children;
}

/** Sign-in and sign-up make no sense for someone who is already signed in. */
function GuestRoute({ children }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <PageLoader />;
  if (!user) return children;
  const from = location.state?.from;
  return <Navigate to={from?.startsWith(`/${user.role}/`) ? from : homeOf(user)} replace />;
}

function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => { window.scrollTo(0, 0); }, [pathname]);
  return null;
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <UIProvider>
        <ScrollToTop />
        <Suspense fallback={<PageLoader />}>
          <Routes>
            {/* Public */}
            <Route path="/" element={<LandingPage />} />
            <Route path="/demo" element={<DemoPage />} />
            <Route path="/login" element={<GuestRoute><LoginPage /></GuestRoute>} />
            <Route path="/register" element={<GuestRoute><RegisterPage /></GuestRoute>} />

            {/* Citizen */}
            <Route path="/citizen" element={
              <ProtectedRoute role="citizen">
                <CitizenLayout />
              </ProtectedRoute>
            }>
              <Route index element={<Navigate to="dashboard" replace />} />
              <Route path="dashboard" element={<CitizenDashboard />} />
              <Route path="complaints" element={<MyComplaintsPage />} />
              <Route path="complaints/new" element={<NewComplaintPage />} />
              <Route path="complaints/:id" element={<ComplaintDetailPage />} />
              <Route path="chatbot" element={<CitizenChatBot />} />
            </Route>

            {/* Admin */}
            <Route path="/admin" element={
              <ProtectedRoute role="admin">
                <AdminLayout />
              </ProtectedRoute>
            }>
              <Route index element={<Navigate to="dashboard" replace />} />
              <Route path="dashboard" element={<AdminDashboard />} />
              <Route path="complaints" element={<AdminComplaintsPage />} />
              <Route path="map" element={<AdminMapPage />} />
              <Route path="workers" element={<AdminWorkersPage />} />
              <Route path="analytics" element={<AdminAnalyticsPage />} />
              <Route path="routes" element={<AdminRoutesPage />} />
              <Route path="alerts" element={<AdminAlertsPage />} />
            </Route>

            {/* Worker */}
            <Route path="/worker" element={
              <ProtectedRoute role="worker">
                <WorkerLayout />
              </ProtectedRoute>
            }>
              <Route index element={<Navigate to="dashboard" replace />} />
              <Route path="dashboard" element={<WorkerDashboard />} />
              <Route path="tasks" element={<WorkerTasksPage />} />
              <Route path="tasks/:id" element={<WorkerTaskDetailPage />} />
              <Route path="performance" element={<WorkerPerformancePage />} />
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Suspense>
        </UIProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}
