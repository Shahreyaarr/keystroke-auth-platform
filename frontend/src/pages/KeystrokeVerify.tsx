import { useState, useRef, useCallback } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Fingerprint, CheckCircle, XCircle, Loader2 } from 'lucide-react';

interface KeystrokeEvent {
  key: string;
  timestamp: number;
  type: 'keydown' | 'keyup';
}

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const VERIFICATION_PHRASE = 'The quick brown fox jumps over the lazy dog';

export default function KeystrokeVerify() {
  const [events, setEvents] = useState<KeystrokeEvent[]>([]);
  const [isRecording, setIsRecording] = useState(false);
  const [isVerifying, setIsVerifying] = useState(false);
  const [result, setResult] = useState<{ is_match: boolean; score: number } | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (!isRecording) return;
    setEvents((prev) => [...prev, { key: e.key, timestamp: Date.now(), type: 'keydown' }]);
  }, [isRecording]);

  const handleKeyUp = useCallback((e: React.KeyboardEvent) => {
    if (!isRecording) return;
    setEvents((prev) => [...prev, { key: e.key, timestamp: Date.now(), type: 'keyup' }]);
  }, [isRecording]);

  const startRecording = () => {
    setIsRecording(true);
    setEvents([]);
    setResult(null);
    inputRef.current?.focus();
  };

  const verify = async () => {
    setIsRecording(false);
    setIsVerifying(true);

    try {
      const token = localStorage.getItem('access_token');
      const response = await fetch(`${API_URL}/api/v1/keystroke/verify`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ events, phrase: VERIFICATION_PHRASE }),
      });

      if (response.ok) {
        const data = await response.json();
        setResult({ is_match: data.is_match, score: data.score });
      }
    } catch (err) {
      console.error('Verification failed:', err);
    } finally {
      setIsVerifying(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Keystroke Verification</h1>
        <p className="text-muted-foreground">Verify your identity using your typing pattern</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Type the following phrase:</CardTitle>
          <CardDescription className="text-lg font-mono bg-muted p-3 rounded">
            {VERIFICATION_PHRASE}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {result && (
            <Alert variant={result.is_match ? 'default' : 'destructive'}>
              <AlertDescription className="flex items-center gap-2">
                {result.is_match ? (
                  <CheckCircle className="h-5 w-5" />
                ) : (
                  <XCircle className="h-5 w-5" />
                )}
                {result.is_match
                  ? `Verification successful! Score: ${(result.score * 100).toFixed(1)}%`
                  : `Verification failed. Score: ${(result.score * 100).toFixed(1)}%`}
              </AlertDescription>
            </Alert>
          )}

          <input
            ref={inputRef}
            type="text"
            className="w-full h-12 px-4 border rounded-md focus:outline-none focus:ring-2 focus:ring-primary"
            placeholder={isRecording ? 'Type the phrase...' : 'Click Start to verify'}
            onKeyDown={handleKeyDown}
            onKeyUp={handleKeyUp}
            disabled={!isRecording || isVerifying}
          />

          <div className="flex gap-4">
            {!isRecording ? (
              <Button onClick={startRecording} className="flex-1">
                <Fingerprint className="mr-2 h-4 w-4" />
                Start Verification
              </Button>
            ) : (
              <Button onClick={verify} disabled={isVerifying} className="flex-1">
                {isVerifying ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Verifying...
                  </>
                ) : (
                  'Verify'
                )}
              </Button>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
