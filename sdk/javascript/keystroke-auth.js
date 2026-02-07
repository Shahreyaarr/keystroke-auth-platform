/**
 * KeyStroke Auth JavaScript SDK
 * Enterprise-Grade Keystroke Dynamics Authentication
 * 
 * @author Kamran Alam (A217131255059)
 * @version 1.0.0
 */

class KeystrokeAuthSDK {
  constructor(config = {}) {
    this.apiUrl = config.apiUrl || 'http://localhost:8000';
    this.apiKey = config.apiKey || null;
    this.tenantId = config.tenantId || null;
    this.onError = config.onError || console.error;
    this.onSuccess = config.onSuccess || (() => {});
    
    this.events = [];
    this.isRecording = false;
    
    // Bind methods
    this.handleKeyDown = this.handleKeyDown.bind(this);
    this.handleKeyUp = this.handleKeyUp.bind(this);
  }

  /**
   * Initialize the SDK with configuration
   * @param {Object} config - Configuration object
   */
  static init(config) {
    return new KeystrokeAuthSDK(config);
  }

  /**
   * Start recording keystroke events
   */
  startRecording() {
    this.events = [];
    this.isRecording = true;
    document.addEventListener('keydown', this.handleKeyDown);
    document.addEventListener('keyup', this.handleKeyUp);
    return this;
  }

  /**
   * Stop recording keystroke events
   */
  stopRecording() {
    this.isRecording = false;
    document.removeEventListener('keydown', this.handleKeyDown);
    document.removeEventListener('keyup', this.handleKeyUp);
    return this.events;
  }

  /**
   * Handle keydown events
   * @param {KeyboardEvent} e - Keyboard event
   */
  handleKeyDown(e) {
    if (!this.isRecording) return;
    
    this.events.push({
      key: e.key,
      timestamp: Date.now(),
      type: 'keydown',
      code: e.code,
      location: e.location
    });
  }

  /**
   * Handle keyup events
   * @param {KeyboardEvent} e - Keyboard event
   */
  handleKeyUp(e) {
    if (!this.isRecording) return;
    
    this.events.push({
      key: e.key,
      timestamp: Date.now(),
      type: 'keyup',
      code: e.code,
      location: e.location
    });
  }

  /**
   * Get recorded events
   * @returns {Array} Array of keystroke events
   */
  getEvents() {
    return [...this.events];
  }

  /**
   * Clear recorded events
   */
  clearEvents() {
    this.events = [];
    return this;
  }

  /**
   * Make authenticated API request
   * @param {string} endpoint - API endpoint
   * @param {Object} options - Fetch options
   */
  async request(endpoint, options = {}) {
    const url = `${this.apiUrl}/api/v1${endpoint}`;
    
    const headers = {
      'Content-Type': 'application/json',
      ...options.headers
    };

    if (this.apiKey) {
      headers['X-API-Key'] = this.apiKey;
    }

    const token = localStorage.getItem('keystroke_auth_token');
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    try {
      const response = await fetch(url, {
        ...options,
        headers
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error?.message || 'Request failed');
      }

      return await response.json();
    } catch (error) {
      this.onError(error);
      throw error;
    }
  }

  /**
   * Enroll keystroke pattern
   * @param {Array} samples - Array of keystroke event arrays
   * @param {string} phrase - The phrase used for enrollment
   */
  async enroll(samples, phrase) {
    return this.request('/keystroke/enroll', {
      method: 'POST',
      body: JSON.stringify({ samples: samples.map(s => ({ events: s })), phrase })
    });
  }

  /**
   * Verify keystroke pattern
   * @param {Array} events - Keystroke events
   * @param {string} phrase - The phrase used for verification
   * @param {number} threshold - Verification threshold (0-1)
   */
  async verify(events, phrase, threshold = 0.75) {
    return this.request('/keystroke/verify', {
      method: 'POST',
      body: JSON.stringify({ events, phrase, threshold })
    });
  }

  /**
   * Get user's keystroke template
   */
  async getTemplate() {
    return this.request('/keystroke/template');
  }

  /**
   * Authenticate user with password
   * @param {string} email - User email
   * @param {string} password - User password
   * @param {string} tenantId - Tenant ID
   */
  async login(email, password, tenantId) {
    const response = await this.request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password, tenant_id: tenantId })
    });

    if (response.access_token) {
      localStorage.setItem('keystroke_auth_token', response.access_token);
      localStorage.setItem('keystroke_auth_refresh_token', response.refresh_token);
      localStorage.setItem('keystroke_auth_user', JSON.stringify(response.user));
    }

    return response;
  }

  /**
   * Logout user
   */
  async logout() {
    try {
      await this.request('/auth/logout', { method: 'POST' });
    } finally {
      localStorage.removeItem('keystroke_auth_token');
      localStorage.removeItem('keystroke_auth_refresh_token');
      localStorage.removeItem('keystroke_auth_user');
    }
  }

  /**
   * Check if user is authenticated
   */
  isAuthenticated() {
    return !!localStorage.getItem('keystroke_auth_token');
  }

  /**
   * Get current user
   */
  getCurrentUser() {
    const user = localStorage.getItem('keystroke_auth_user');
    return user ? JSON.parse(user) : null;
  }

  /**
   * Create a keystroke capture input
   * @param {string} containerId - ID of container element
   * @param {Object} options - Configuration options
   */
  createCaptureInput(containerId, options = {}) {
    const container = document.getElementById(containerId);
    if (!container) {
      throw new Error(`Container #${containerId} not found`);
    }

    const phrase = options.phrase || 'The quick brown fox jumps over the lazy dog';
    
    container.innerHTML = `
      <div class="keystroke-capture">
        <p class="keystroke-phrase">${phrase}</p>
        <input 
          type="text" 
          class="keystroke-input"
          placeholder="Type the phrase above..."
          autocomplete="off"
          autocorrect="off"
          autocapitalize="off"
          spellcheck="false"
        />
        <div class="keystroke-status"></div>
        <button class="keystroke-start">Start Capture</button>
        <button class="keystroke-stop" style="display:none;">Stop Capture</button>
      </div>
    `;

    const input = container.querySelector('.keystroke-input');
    const startBtn = container.querySelector('.keystroke-start');
    const stopBtn = container.querySelector('.keystroke-stop');
    const status = container.querySelector('.keystroke-status');

    startBtn.addEventListener('click', () => {
      this.startRecording();
      input.focus();
      startBtn.style.display = 'none';
      stopBtn.style.display = 'inline-block';
      status.textContent = 'Recording...';
    });

    stopBtn.addEventListener('click', () => {
      const events = this.stopRecording();
      startBtn.style.display = 'inline-block';
      stopBtn.style.display = 'none';
      status.textContent = `Captured ${events.length} events`;
      
      if (options.onCapture) {
        options.onCapture(events);
      }
    });

    return {
      getEvents: () => this.getEvents(),
      clear: () => {
        this.clearEvents();
        input.value = '';
        status.textContent = '';
      }
    };
  }
}

// Export for different module systems
if (typeof module !== 'undefined' && module.exports) {
  module.exports = KeystrokeAuthSDK;
}

if (typeof window !== 'undefined') {
  window.KeystrokeAuthSDK = KeystrokeAuthSDK;
}
