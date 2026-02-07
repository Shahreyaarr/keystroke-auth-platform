import { Card, CardContent } from '@/components/ui/card';
import { Construction } from 'lucide-react';

export default function Subscriptions() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Subscriptions</h1>
        <p className="text-muted-foreground">Manage your subscription and billing</p>
      </div>
      <Card>
        <CardContent className="pt-6 text-center py-16">
          <Construction className="h-16 w-16 text-muted-foreground mx-auto mb-4" />
          <h2 className="text-xl font-semibold mb-2">Coming Soon</h2>
          <p className="text-muted-foreground max-w-md mx-auto">
            This feature is currently under development.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
