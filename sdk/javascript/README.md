# KeyStroke Auth JavaScript SDK

Enterprise-Grade Keystroke Dynamics Authentication SDK for Web Applications

## Installation

### Via CDN

```html
<script src="https://cdn.jsdelivr.net/npm/keystroke-auth-sdk@latest/dist/keystroke-auth.min.js"></script>
```

### Via NPM

```bash
npm install keystroke-auth-sdk
```

```javascript
import KeystrokeAuthSDK from 'keystroke-auth-sdk';
```

## Quick Start

```html
<!DOCTYPE html>
<html>
<head>
  <title>Keystroke Auth Demo</title>
  <script src="keystroke-auth.js"></script>
</head>
<body>
  <div id="capture-container"></div>
  <button id="verify-btn">Verify</button>

  <script>
    // Initialize SDK
    const sdk = KeystrokeAuthSDK.init({
      apiUrl: 'http://localhost:8000',
      apiKey: 'your-api-key',
      tenantId: 'your-tenant-id'
    });

    // Create capture input
    const capture = sdk.createCaptureInput('capture-container', {
      phrase: 'The quick brown fox',
      onCapture: (events) => {
        console.log('Captured events:', events);
      }
    });

    // Verify button
    document.getElementById('verify-btn').addEventListener('click', async () => {
      const events = capture.getEvents();
      try {
        const result = await sdk.verify(events, 'The quick brown fox');
        alert(result.is_match ? 'Verified!' : 'Verification failed');
      } catch (error) {
        alert('Error: ' + error.message);
      }
    });
  </script>
</body>
</html>
```

## API Reference

### Initialization

```javascript
const sdk = KeystrokeAuthSDK.init({
  apiUrl: 'http://localhost:8000',  // API base URL
  apiKey: 'your-api-key',            // API key
  tenantId: 'your-tenant-id',        // Tenant ID
  onError: (error) => console.error(error),  // Error handler
  onSuccess: (data) => console.log(data)     // Success handler
});
```

### Methods

#### `startRecording()`
Start recording keystroke events.

```javascript
sdk.startRecording();
```

#### `stopRecording()`
Stop recording and return captured events.

```javascript
const events = sdk.stopRecording();
```

#### `getEvents()`
Get currently recorded events.

```javascript
const events = sdk.getEvents();
```

#### `clearEvents()`
Clear recorded events.

```javascript
sdk.clearEvents();
```

#### `enroll(samples, phrase)`
Enroll keystroke pattern.

```javascript
const samples = [events1, events2, events3];  // Multiple samples
const result = await sdk.enroll(samples, 'Your phrase');
```

#### `verify(events, phrase, threshold)`
Verify keystroke pattern.

```javascript
const result = await sdk.verify(events, 'Your phrase', 0.75);
console.log(result.is_match);  // true/false
console.log(result.score);     // 0-1 similarity score
```

#### `login(email, password, tenantId)`
Authenticate user.

```javascript
const result = await sdk.login('user@example.com', 'password', 'tenant-id');
```

#### `logout()`
Logout user.

```javascript
await sdk.logout();
```

#### `isAuthenticated()`
Check if user is authenticated.

```javascript
if (sdk.isAuthenticated()) {
  // User is logged in
}
```

#### `getCurrentUser()`
Get current user info.

```javascript
const user = sdk.getCurrentUser();
```

#### `createCaptureInput(containerId, options)`
Create a capture input UI.

```javascript
const capture = sdk.createCaptureInput('container', {
  phrase: 'Type this phrase',
  onCapture: (events) => console.log(events)
});
```

## Event Format

Each keystroke event has the following structure:

```javascript
{
  key: 'a',           // Key pressed
  timestamp: 123456,  // Timestamp in milliseconds
  type: 'keydown',    // 'keydown' or 'keyup'
  code: 'KeyA',       // Key code
  location: 0         // Key location (0=standard, 1=left, 2=right)
}
```

## Browser Support

- Chrome 60+
- Firefox 55+
- Safari 12+
- Edge 79+

## License

MIT License - Created by Kamran Alam (A217131255059)
