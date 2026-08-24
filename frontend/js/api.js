/**
 * NetSage AI — REST API Client
 */
const NetSageAPI = {
  baseUrl: '/api',

  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    try {
      const response = await fetch(url, {
        headers: {
          'Content-Type': 'application/json',
          ...(options.headers || {})
        },
        ...options
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || `HTTP ${response.status}: ${response.statusText}`);
      }
      return data;
    } catch (err) {
      console.error(`[API Error] ${endpoint}:`, err);
      throw err;
    }
  },

  async getHealth() {
    return this.request('/health');
  },

  async getCases() {
    return this.request('/cases');
  },

  async getCase(caseId) {
    return this.request(`/cases/${encodeURIComponent(caseId)}`);
  },

  async validateEvidence(payload) {
    return this.request('/evidence/validate', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  },

  async diagnoseCase(caseId, overrides = {}) {
    return this.request(`/diagnose/${encodeURIComponent(caseId)}`, {
      method: 'POST',
      body: JSON.stringify(overrides)
    });
  },

  async diagnoseCustom(payload) {
    return this.request('/diagnose', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  },

  async submitReview(caseId, payload) {
    return this.request(`/review/${encodeURIComponent(caseId)}`, {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  },

  async submitVerification(caseId, payload) {
    return this.request(`/verify/${encodeURIComponent(caseId)}`, {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  },

  async getDashboardStats() {
    return this.request('/dashboard/stats');
  },

  async getResponsibleAILog() {
    return this.request('/responsible-ai-log');
  }
};
