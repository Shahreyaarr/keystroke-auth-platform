import { useState, useRef, useCallback } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Fingerprint, CheckCircle, Loader2, Keyboard } from 'lucide-react';

interface KeystrokeEvent {
  key: string;
  timestamp: number;
  type: 'keydown' | 'keyup';
}

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const ENROLLMENT_PHRASE = 'The quick brown fox jumps over the lazy dog';
const REQUIRED_SAMPLES = 5;

export default function KeystrokeEnroll() {
  const [samples, setSamples] = useState<KeystrokeEvent[][]>([]);
  const [currentSample, setCurrentSample] = useState<KeystrokeEvent[]>([]);
  const [isRecording, setIsRecording] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState('');
  const inputRef = useRef<HTMLInputElement>(null);

  const handleKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (!isRecording) return;
    
    setCurrentSample((prev) => [
      ...prev,
      {
        key: e.key,
        timestamp: Date.now(),
        type: 'keydown',
      },
    ]);
  }, [isRecording]);

  const handleKeyUp = useCallback((e: React.KeyboardEvent) => {
    if (!isRecording) return;
    
    setCurrentSample((prev) => [
      ...prev,
      {
        key: e.key,
        timestamp: Date.now(),
        type: 'keyup',
      },
    ]);
  }, [isRecording]);

  const startRecording = () => {
    setIsRecording(true);
    setCurrentSample([]);
    setError('');
    inputRef.current?.focus();
  };

  const stopRecording = () => {
    setIsRecording(false);
    if (currentSample.length > 0) {
      setSamples((prev) => [...prev, currentSample]);
      setCurrentSample([]);
    }
  };

  const submitEnrollment = async () => {
    if (samples.length < REQUIRED_SAMPLES) {
      setError(`Please complete ${REQUIRED_SAMPLES - samples.length} more sample(s)`);
      return;
    }

    setIsSubmitting(true);
    setError('');

    try {
      const token = localStorage.getItem('access_token');
      const response = await fetch(`${API_URL}/api/v1/keystroke/enroll`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          samples: samples.map((s) => ({ events: s })),
          phrase: ENROLLMENT_PHRASE,
        }),
      });

      if (response.ok) {
        setSuccess(true);
      } else {
        const data = await response.json();
        setError(data.error?.message || 'Enrollment failed');
      }
    } catch (err) {
      setError('Network error. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const resetEnrollment = () => {
    setSamples([]);
    setCurrentSample([]);
    setIsRecording(false);
    setSuccess(false);
    setError('');
  };

  if (success) {
    return (
      <div className="max-w-2xl mx-auto">
        <Card>
          <CardContent className="pt-6 text-center">
            <CheckCircle className="h-16 w-16 text-green-500 mx-auto mb-4" />
            <h2 className="text-2xl font-bold mb-2">Enrollment Successful!</h2>
            <p className="text-muted-foreground mb-6">
              Your keystroke pattern has been successfully enrolled. You can now use
              keystroke dynamics for authentication.
            </p>
            <Button onClick={resetEnrollment}>Enroll Another Pattern</Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Keystroke Enrollment</h1>
        <p className="text-muted-foreground">
          Enroll your unique typing pattern for biometric authentication
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Fingerprint className="h-5 w-5" />
            Enrollment Progress
          </CardTitle>
          <CardDescription>
            Complete {REQUIRED_SAMPLES} samples for accurate recognition
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div className="flex justify-between text-sm">
              <span>Progress</span>
              <span>
                {samples.length} / {REQUIRED_SAMPLES} samples
              </span>
            </div>
            <Progress value={(samples.length / REQUIRED_SAMPLES) * 100} />
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Type the following phrase:</CardTitle>
          <CardDescription className="text-lg font-mono bg-muted p-3 rounded">
            {ENROLLMENT_PHRASE}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {error && (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          <div className="relative">
            <input
              ref={inputRef}
              type="text"
              className="w-full h-12 px-4 border rounded-md focus:outline-none focus:ring-2 focus:ring-primary"
              placeholder={isRecording ? 'Type the phrase above...' : 'Click Start to begin'}
              onKeyDown={handleKeyDown}
              onKeyUp={handleKeyUp}
              disabled={!isRecording}
              autoComplete="off"
              autoCorrect="off"
              autoCapitalize="off"
              spellCheck="false"
            />
            {isRecording && (
              <div className="absolute right-3 top-1/2 -translate-y-1/2">
                <div className="animate-pulse w-3 h-3 bg-red-500 rounded-full" />
              </div>
            )}
          </div>

          <div className="flex gap-4">
            {!isRecording ? (
              <Button
                onClick={startRecording}
                disabled={samples.length >= REQUIRED_SAMPLES}
                className="flex-1"
              >
                <Keyboard className="mr-2 h-4 w-4" />
                Start Recording
              </Button>
            ) : (
              <Button onClick={stopRecording} variant="secondary" className="flex-1">
                Stop Recording
              </Button>
            )}
          </div>

          {samples.length >= REQUIRED_SAMPLES && (
            <Button
              onClick={submitEnrollment}
              disabled={isSubmitting}
              className="w-full"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Processing...
                </>
              ) : (
                <>
                  <Fingerprint className="mr-2 h-4 w-4" />
                  Complete Enrollment
                </>
              )}
            </Button>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Instructions</CardTitle>
        </CardHeader>
        <CardContent>
          <ul className="list-disc list-inside space-y-2 text-sm text-muted-foreground">
            <li>Type the phrase naturally, as you normally would</li>
            <li>Don't try to type perfectly - your natural rhythm is important</li>
            <li>Complete all {REQUIRED_SAMPLES} samples for best accuracy</li>
            <li>Each sample should be typed in one continuous session</li>
            <li>Your typing pattern is encrypted and stored securely</li>
          </ul>
        </CardContent>
      </Card>
    </div>
  );
}
