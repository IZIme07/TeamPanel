import { Routes, Route, Navigate } from 'react-router-dom';
import { MainLayout } from './components/layout/MainLayout';
import { Compensations } from './modules/compensations/Compensations';
import Tasks from './modules/tasks/Tasks';
import Reports from './modules/reports/Reports';
import ReportsAnalytics from './modules/reports/Analytics';
import Login from './modules/auth/Login';

const isAuthenticated = () => Boolean(localStorage.getItem('authToken'));

const ProtectedPage = ({ children }: { children: JSX.Element }) => {
  if (!isAuthenticated()) {
    return <Navigate to="/login" replace />;
  }
  return <MainLayout>{children}</MainLayout>;
};

function App() {
  return (
    <Routes>
      <Route
        path="/"
        element={<Navigate to={isAuthenticated() ? '/compensations' : '/login'} replace />}
      />
      <Route
        path="/login"
        element={isAuthenticated() ? <Navigate to="/compensations" replace /> : <Login />}
      />
      <Route
        path="/compensations"
        element={
          <ProtectedPage>
            <Compensations />
          </ProtectedPage>
        }
      />
      <Route
        path="/reports"
        element={
          <ProtectedPage>
            <Reports />
          </ProtectedPage>
        }
      />
      <Route
        path="/tasks"
        element={
          <ProtectedPage>
            <Tasks />
          </ProtectedPage>
        }
      />
      <Route
        path="/analytics"
        element={
          <ProtectedPage>
            <ReportsAnalytics />
          </ProtectedPage>
        }
      />
      <Route path="*" element={<Navigate to={isAuthenticated() ? '/compensations' : '/login'} replace />} />
    </Routes>
  );
}

export default App;
