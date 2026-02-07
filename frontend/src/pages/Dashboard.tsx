import { useEffect, useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import {
  Users,
  Fingerprint,
  Shield,
  Activity,
  TrendingUp,
  TrendingDown,
  ArrowRight,
  CheckCircle,
  XCircle,
  AlertTriangle,
} from 'lucide-react';
import { Link } from 'react-router-dom';

interface DashboardStats {
  users: {
    total: number;
    active: number;
    new_this_week: number;
  };
  authentication: {
    total_24h: number;
    failed_24h: number;
    success_rate: number;
    keystroke_verifications_24h: number;
  };
  security: {
    suspicious_events_24h: number;
    blocked_attempts_24h: number;
    risk_score: string;
  };
}

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export default function Dashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    fetchDashboardStats();
  }, []);

  const fetchDashboardStats = async () => {
    try {
      const token = localStorage.getItem('access_token');
      const response = await fetch(`${API_URL}/api/v1/analytics/dashboard`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setStats(data.dashboard);
      }
    } catch (error) {
      console.error('Failed to fetch dashboard stats:', error);
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Welcome Section */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">
            Welcome back, {user?.first_name}!
          </h1>
          <p className="text-muted-foreground">
            Here's what's happening with your authentication system today.
          </p>
        </div>
        <div className="flex gap-2">
          <Button asChild>
            <Link to="/keystroke/enroll">
              <Fingerprint className="mr-2 h-4 w-4" />
              Enroll Keystroke
            </Link>
          </Button>
          <Button variant="outline" asChild>
            <Link to="/users">
              <Users className="mr-2 h-4 w-4" />
              Manage Users
            </Link>
          </Button>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Users</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats?.users.total || 0}</div>
            <p className="text-xs text-muted-foreground">
              {stats?.users.active || 0} active users
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Authentications (24h)</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats?.authentication.total_24h || 0}</div>
            <div className="flex items-center text-xs">
              {stats?.authentication.success_rate && stats.authentication.success_rate >= 95 ? (
                <TrendingUp className="mr-1 h-3 w-3 text-green-500" />
              ) : (
                <TrendingDown className="mr-1 h-3 w-3 text-red-500" />
              )}
              <span className={stats?.authentication.success_rate && stats.authentication.success_rate >= 95 ? 'text-green-500' : 'text-red-500'}>
                {stats?.authentication.success_rate || 0}% success rate
              </span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Keystroke Verifications</CardTitle>
            <Fingerprint className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {stats?.authentication.keystroke_verifications_24h || 0}
            </div>
            <p className="text-xs text-muted-foreground">In the last 24 hours</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Security Status</CardTitle>
            <Shield className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              <Badge variant={stats?.security.risk_score === 'low' ? 'default' : 'destructive'}>
                {stats?.security.risk_score || 'low'}
              </Badge>
            </div>
            <p className="text-xs text-muted-foreground mt-1">
              {stats?.security.suspicious_events_24h || 0} suspicious events
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Main Content Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-7">
        {/* Authentication Activity */}
        <Card className="lg:col-span-4">
          <CardHeader>
            <CardTitle>Authentication Activity</CardTitle>
            <CardDescription>Successful vs failed authentication attempts</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <CheckCircle className="h-4 w-4 text-green-500" />
                  <span className="text-sm">Successful</span>
                </div>
                <span className="text-sm font-medium">{stats?.authentication.total_24h || 0}</span>
              </div>
              <Progress value={stats?.authentication.success_rate || 0} className="h-2" />
              
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <XCircle className="h-4 w-4 text-red-500" />
                  <span className="text-sm">Failed</span>
                </div>
                <span className="text-sm font-medium">{stats?.authentication.failed_24h || 0}</span>
              </div>
              <Progress 
                value={100 - (stats?.authentication.success_rate || 0)} 
                className="h-2 bg-red-100"
              />

              <div className="pt-4">
                <Button variant="ghost" className="w-full" asChild>
                  <Link to="/auth-logs">
                    View all logs
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </Link>
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Recent Security Events */}
        <Card className="lg:col-span-3">
          <CardHeader>
            <CardTitle>Security Overview</CardTitle>
            <CardDescription>Recent security events and alerts</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-start gap-4 rounded-lg border p-3">
                <AlertTriangle className="h-5 w-5 text-yellow-500 mt-0.5" />
                <div className="flex-1">
                  <p className="text-sm font-medium">Failed Login Attempts</p>
                  <p className="text-xs text-muted-foreground">
                    {stats?.authentication.failed_24h || 0} attempts in the last 24 hours
                  </p>
                </div>
              </div>

              <div className="flex items-start gap-4 rounded-lg border p-3">
                <Shield className="h-5 w-5 text-green-500 mt-0.5" />
                <div className="flex-1">
                  <p className="text-sm font-medium">System Status</p>
                  <p className="text-xs text-muted-foreground">
                    All systems operational
                  </p>
                </div>
              </div>

              <div className="flex items-start gap-4 rounded-lg border p-3">
                <Fingerprint className="h-5 w-5 text-blue-500 mt-0.5" />
                <div className="flex-1">
                  <p className="text-sm font-medium">Keystroke Templates</p>
                  <p className="text-xs text-muted-foreground">
                    Active biometric authentication
                  </p>
                </div>
              </div>

              <div className="pt-2">
                <Button variant="ghost" className="w-full" asChild>
                  <Link to="/security-events">
                    View security center
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </Link>
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Quick Actions</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            <Button variant="outline" className="w-full justify-start" asChild>
              <Link to="/users/new">
                <Users className="mr-2 h-4 w-4" />
                Add New User
              </Link>
            </Button>
            <Button variant="outline" className="w-full justify-start" asChild>
              <Link to="/api-keys">
                <Fingerprint className="mr-2 h-4 w-4" />
                Generate API Key
              </Link>
            </Button>
            <Button variant="outline" className="w-full justify-start" asChild>
              <Link to="/webhooks">
                <Activity className="mr-2 h-4 w-4" />
                Configure Webhooks
              </Link>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Subscription</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Plan</span>
                <span className="font-medium">Growth</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Status</span>
                <Badge variant="default">Active</Badge>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Trial Ends</span>
                <span className="font-medium">14 days</span>
              </div>
              <Button variant="outline" className="w-full mt-4" asChild>
                <Link to="/subscriptions">Manage Subscription</Link>
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Documentation</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            <Button variant="link" className="w-full justify-start h-auto p-0" asChild>
              <a href="/api/docs" target="_blank" rel="noopener noreferrer">
                API Documentation
              </a>
            </Button>
            <Button variant="link" className="w-full justify-start h-auto p-0" asChild>
              <Link to="/keystroke/enroll">Keystroke Enrollment Guide</Link>
            </Button>
            <Button variant="link" className="w-full justify-start h-auto p-0" asChild>
              <Link to="/settings">Integration Settings</Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
