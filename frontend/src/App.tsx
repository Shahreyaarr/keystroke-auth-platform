import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from '@/components/ui/sonner';
import { AuthProvider } from '@/contexts/AuthContext';
import { ThemeProvider } from '@/contexts/ThemeContext';

// Layouts
import DashboardLayout from '@/layouts/DashboardLayout';
import AuthLayout from '@/layouts/AuthLayout';

// Pages
import Login from '@/pages/auth/Login';
import Register from '@/pages/auth/Register';
import Dashboard from '@/pages/Dashboard';
import Users from '@/pages/Users';
import UserDetail from '@/pages/UserDetail';
import KeystrokeEnroll from '@/pages/KeystrokeEnroll';
import KeystrokeVerify from '@/pages/KeystrokeVerify';
import AuthLogs from '@/pages/AuthLogs';
import Subscriptions from '@/pages/Subscriptions';
import Plans from '@/pages/Plans';
import Invoices from '@/pages/Invoices';
import APIKeys from '@/pages/APIKeys';
import Webhooks from '@/pages/Webhooks';
import Settings from '@/pages/Settings';
import Profile from '@/pages/Profile';
import Tenants from '@/pages/Tenants';
import SecurityEvents from '@/pages/SecurityEvents';
import Analytics from '@/pages/Analytics';
import NotFound from '@/pages/NotFound';

// Create Query Client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000, // 5 minutes
      retry: 1,
    },
  },
});

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider defaultTheme="light" storageKey="keystroke-theme">
        <AuthProvider>
          <Router>
            <Routes>
              {/* Auth Routes */}
              <Route element={<AuthLayout />}>
                <Route path="/login" element={<Login />} />
                <Route path="/register" element={<Register />} />
              </Route>

              {/* Dashboard Routes */}
              <Route element={<DashboardLayout />}>
                <Route path="/" element={<Navigate to="/dashboard" replace />} />
                <Route path="/dashboard" element={<Dashboard />} />
                
                {/* User Management */}
                <Route path="/users" element={<Users />} />
                <Route path="/users/:id" element={<UserDetail />} />
                
                {/* Keystroke Dynamics */}
                <Route path="/keystroke/enroll" element={<KeystrokeEnroll />} />
                <Route path="/keystroke/verify" element={<KeystrokeVerify />} />
                
                {/* Security */}
                <Route path="/auth-logs" element={<AuthLogs />} />
                <Route path="/security-events" element={<SecurityEvents />} />
                
                {/* Billing */}
                <Route path="/subscriptions" element={<Subscriptions />} />
                <Route path="/plans" element={<Plans />} />
                <Route path="/invoices" element={<Invoices />} />
                
                {/* Developer */}
                <Route path="/api-keys" element={<APIKeys />} />
                <Route path="/webhooks" element={<Webhooks />} />
                
                {/* Analytics */}
                <Route path="/analytics" element={<Analytics />} />
                
                {/* Admin */}
                <Route path="/tenants" element={<Tenants />} />
                
                {/* Settings */}
                <Route path="/settings" element={<Settings />} />
                <Route path="/profile" element={<Profile />} />
              </Route>

              {/* 404 */}
              <Route path="*" element={<NotFound />} />
            </Routes>
          </Router>
          <Toaster position="top-right" richColors />
        </AuthProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

export default App;
