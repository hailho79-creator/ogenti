// Determine API URL dynamically for Electron environment
function getApiUrl(): string {
  // In Electron, use localhost with configured port
  if (typeof window !== 'undefined' && (window as any).electronAPI) {
    return 'http://localhost:4000';
  }
  // Otherwise use env var or default
  return process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4000';
}

const API_URL = getApiUrl();

interface RequestOptions {
  method?: string;
  body?: any;
  headers?: Record<string, string>;
  rawBody?: boolean;
}

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  private getToken(): string | null {
    if (typeof window === 'undefined') return null;
    return localStorage.getItem('accessToken');
  }

  private async request<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
    const { method = 'GET', body, headers = {}, rawBody = false } = options;
    const token = this.getToken();

    const requestHeaders: Record<string, string> = {
      ...headers,
    };

    if (token) {
      requestHeaders['Authorization'] = `Bearer ${token}`;
    }

    if (body && !rawBody) {
      requestHeaders['Content-Type'] = 'application/json';
    }

    const config: RequestInit = {
      method,
      headers: requestHeaders,
    };

    if (body) {
      config.body = rawBody ? body : JSON.stringify(body);
    }

    const response = await fetch(`${this.baseUrl}${endpoint}`, config);

    // Handle token refresh (skip for auth endpoints — they return 401 for invalid credentials)
    if (response.status === 401 && !endpoint.startsWith('/api/auth/login') && !endpoint.startsWith('/api/auth/register')) {
      const refreshed = await this.refreshToken();
      if (refreshed) {
        requestHeaders['Authorization'] = `Bearer ${this.getToken()}`;
        const retryResponse = await fetch(`${this.baseUrl}${endpoint}`, {
          ...config,
          headers: requestHeaders,
        });
        if (!retryResponse.ok) {
          const error = await retryResponse.json().catch(() => ({}));
          throw new ApiError(error.error?.message || 'Request failed', retryResponse.status, error.error?.code);
        }
        return retryResponse.json();
      }

      // Refresh failed — clear tokens and let the UI handle redirect
      if (typeof window !== 'undefined') {
        localStorage.removeItem('accessToken');
        localStorage.removeItem('refreshToken');
        // Dispatch a custom event so authStore can react without full page reload
        window.dispatchEvent(new CustomEvent('auth:session-expired'));
      }
      throw new ApiError('Session expired', 401, 'SESSION_EXPIRED');
    }

    if (!response.ok) {
      const errorBody = await response.json().catch(() => ({}));
      throw new ApiError(
        errorBody.error?.message || `Request failed with status ${response.status}`,
        response.status,
        errorBody.error?.code || 'UNKNOWN_ERROR',
        errorBody
      );
    }

    return response.json();
  }

  private async refreshToken(): Promise<boolean> {
    try {
      const refreshToken = localStorage.getItem('refreshToken');
      if (!refreshToken) return false;

      const response = await fetch(`${this.baseUrl}/api/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refreshToken }),
      });

      if (!response.ok) return false;

      const data = await response.json();
      if (data.success && data.data) {
        localStorage.setItem('accessToken', data.data.accessToken);
        localStorage.setItem('refreshToken', data.data.refreshToken);
        return true;
      }
      return false;
    } catch {
      return false;
    }
  }

  // Auth
  async login(email: string, password: string) {
    return this.request<any>('/api/auth/login', { method: 'POST', body: { email, password } });
  }

  async register(data: { email: string; username: string; password: string; displayName: string }) {
    return this.request<any>('/api/auth/register', { method: 'POST', body: data });
  }

  async verifyEmail(email: string, code: string) {
    return this.request<any>('/api/auth/verify-email', { method: 'POST', body: { email, code } });
  }

  async resendVerification(email: string) {
    return this.request<any>('/api/auth/resend-verification', { method: 'POST', body: { email } });
  }

  async getMe() {
    return this.request<any>('/api/auth/me');
  }

  async updateProfile(data: any) {
    return this.request<any>('/api/auth/profile', { method: 'PUT', body: data });
  }

  async upgradeToDeveloper() {
    return this.request<any>('/api/auth/upgrade-developer', { method: 'POST' });
  }

  async logout() {
    const refreshToken = localStorage.getItem('refreshToken');
    return this.request<any>('/api/auth/logout', { method: 'POST', body: { refreshToken } });
  }

  // Agents
  async getAgents(params?: Record<string, any>) {
    const query = params ? '?' + new URLSearchParams(params).toString() : '';
    return this.request<any>(`/api/agents${query}`);
  }

  async getAgent(id: string) {
    return this.request<any>(`/api/agents/${id}`);
  }

  async getAgentBySlug(slug: string) {
    return this.request<any>(`/api/agents/slug/${slug}`);
  }

  async getPurchasedAgents() {
    return this.request<any>('/api/agents/purchased');
  }

  async getMyAgents() {
    return this.request<any>('/api/agents/my');
  }

  async createAgent(data: any) {
    return this.request<any>('/api/agents', { method: 'POST', body: data });
  }

  async updateAgent(id: string, data: any) {
    return this.request<any>(`/api/agents/${id}`, { method: 'PUT', body: data });
  }

  async publishAgent(id: string) {
    return this.request<any>(`/api/agents/${id}/publish`, { method: 'POST' });
  }

  async unpublishAgent(id: string) {
    return this.request<any>(`/api/agents/${id}/unpublish`, { method: 'POST' });
  }

  async deleteAgent(id: string) {
    return this.request<any>(`/api/agents/${id}`, { method: 'DELETE' });
  }

  async uploadAgentBundle(agentId: string, file: File) {
    const formData = new FormData();
    formData.append('bundle', file);
    return this.request<any>(`/api/developer/agents/${agentId}/upload`, {
      method: 'POST',
      body: formData,
      rawBody: true,
    });
  }

  async checkAgentAccess(id: string) {
    return this.request<any>(`/api/agents/${id}/access`);
  }

  async addReview(agentId: string, data: { rating: number; title: string; content: string }) {
    return this.request<any>(`/api/agents/${agentId}/reviews`, { method: 'POST', body: data });
  }

  async getReviews(agentId: string, page = 1) {
    return this.request<any>(`/api/agents/${agentId}/reviews?page=${page}`);
  }

  // Execution
  async checkCapabilities(data: { prompt: string; agentIds: string[] }) {
    return this.request<any>('/api/execution/check-capabilities', { method: 'POST', body: data });
  }

  async createExecution(data: any) {
    return this.request<any>('/api/execution', { method: 'POST', body: data });
  }

  async getExecutions(page = 1) {
    return this.request<any>(`/api/execution?page=${page}`);
  }

  async getExecution(id: string) {
    return this.request<any>(`/api/execution/${id}`);
  }

  async startExecution(id: string) {
    return this.request<any>(`/api/execution/${id}/start`, { method: 'POST' });
  }

  async pauseExecution(id: string) {
    return this.request<any>(`/api/execution/${id}/pause`, { method: 'POST' });
  }

  async cancelExecution(id: string) {
    return this.request<any>(`/api/execution/${id}/cancel`, { method: 'POST' });
  }

  async getExecutionLogs(id: string, after?: string) {
    const query = after ? `?after=${after}` : '';
    return this.request<any>(`/api/execution/${id}/logs${query}`);
  }

  async deleteExecution(id: string) {
    return this.request<any>(`/api/execution/${id}`, { method: 'DELETE' });
  }

  // Payments
  async claimFreeAgent(agentId: string) {
    return this.request<any>('/api/payments/claim-free', { method: 'POST', body: { agentId } });
  }

  async createCheckout(agentId: string) {
    return this.request<any>('/api/payments/checkout', { method: 'POST', body: { agentId } });
  }

  async createPaymentIntent(agentId: string) {
    return this.request<any>('/api/payments/create-intent', { method: 'POST', body: { agentId } });
  }

  async confirmPayment(agentId: string, paymentIntentId: string) {
    return this.request<any>('/api/payments/confirm', { method: 'POST', body: { agentId, paymentIntentId } });
  }

  async getPurchases() {
    return this.request<any>('/api/payments/purchases');
  }

  async getEarnings() {
    return this.request<any>('/api/payments/earnings');
  }

  async connectStripe() {
    return this.request<any>('/api/payments/connect', { method: 'POST' });
  }

  // Settings
  async getSettings() {
    return this.request<any>('/api/settings');
  }

  async updateSettings(data: any) {
    return this.request<any>('/api/settings', { method: 'PUT', body: data });
  }

  // LLM
  async getLLMProviders() {
    return this.request<any>('/api/settings/llm/providers');
  }

  async getLLMConfigs() {
    return this.request<any>('/api/settings/llm/configs');
  }

  async createLLMConfig(data: any) {
    return this.request<any>('/api/settings/llm/configs', { method: 'POST', body: data });
  }

  async updateLLMConfig(id: string, data: any) {
    return this.request<any>(`/api/settings/llm/configs/${id}`, { method: 'PUT', body: data });
  }

  async deleteLLMConfig(id: string) {
    return this.request<any>(`/api/settings/llm/configs/${id}`, { method: 'DELETE' });
  }

  async testLLMConfig(id: string) {
    return this.request<any>(`/api/settings/llm/configs/${id}/test`, { method: 'POST' });
  }

  // Notifications
  async getNotifications(page = 1) {
    return this.request<any>(`/api/settings/notifications?page=${page}`);
  }

  async markNotificationRead(id: string) {
    return this.request<any>(`/api/settings/notifications/${id}/read`, { method: 'PUT' });
  }

  async markAllNotificationsRead() {
    return this.request<any>('/api/settings/notifications/read-all', { method: 'POST' });
  }

  // Developer
  async getDeveloperStats() {
    return this.request<any>('/api/developer/stats');
  }

  async getDeveloperAgents() {
    return this.request<any>('/api/developer/agents');
  }

  async getApiKeys() {
    return this.request<any>('/api/developer/api-keys');
  }

  async createApiKey(data: any) {
    return this.request<any>('/api/developer/api-keys', { method: 'POST', body: data });
  }

  async deleteApiKey(id: string) {
    return this.request<any>(`/api/developer/api-keys/${id}`, { method: 'DELETE' });
  }

  async getDeveloperEarnings() {
    return this.request<any>('/api/developer/earnings');
  }

  async connectStripeDeveloper() {
    return this.request<any>('/api/developer/connect-stripe', { method: 'POST' });
  }

  // Subscriptions
  async getSubscriptionTiers() {
    return this.request<any>('/api/subscriptions/tiers');
  }

  async getMySubscription() {
    return this.request<any>('/api/subscriptions/me');
  }

  async canExecuteSubscription() {
    return this.request<any>('/api/subscriptions/can-execute');
  }

  async createSubscription(tierId: string, billingCycle: 'MONTHLY' | 'ANNUAL') {
    return this.request<any>('/api/subscriptions/create', { method: 'POST', body: { tierId, billingCycle } });
  }

  async confirmSubscription(subscriptionId: string) {
    return this.request<any>('/api/subscriptions/confirm', { method: 'POST', body: { subscriptionId } });
  }

  async cancelSubscription() {
    return this.request<any>('/api/subscriptions/cancel', { method: 'POST' });
  }

  async changeSubscription(tierId: string, billingCycle: 'MONTHLY' | 'ANNUAL') {
    return this.request<any>('/api/subscriptions/change', { method: 'POST', body: { tierId, billingCycle } });
  }

  // Premium Trial (Endowment Effect)
  async startPremiumTrial() {
    return this.request<any>('/api/subscriptions/trial/start', { method: 'POST' });
  }

  async getTrialStatus() {
    return this.request<any>('/api/subscriptions/trial/status');
  }

  // ── Namespaced proxies (used by page components) ────────────────────

  agents = {
    getById: (id: string) => this.getAgent(id),
    getBySlug: (slug: string) => this.getAgentBySlug(slug),
    create: (data: any) => this.createAgent(data),
    update: (id: string, data: any) => this.updateAgent(id, data),
    publish: (id: string) => this.publishAgent(id),
    unpublish: (id: string) => this.unpublishAgent(id),
    delete: (id: string) => this.deleteAgent(id),
    checkAccess: (id: string) => this.checkAgentAccess(id),
    addReview: (agentId: string, data: any) => this.addReview(agentId, data),
    getReviews: (agentId: string, page?: number) => this.getReviews(agentId, page),
  };

  developer = {
    getStats: () => this.getDeveloperStats(),
    getAgents: () => this.getDeveloperAgents(),
    getApiKeys: () => this.getApiKeys(),
    getEarnings: () => this.getDeveloperEarnings(),
    createApiKey: (name: string) => this.createApiKey({ name }),
    deleteApiKey: (id: string) => this.deleteApiKey(id),
    connectStripe: () => this.connectStripeDeveloper(),
    uploadBundle: (agentId: string, file: File) => this.uploadAgentBundle(agentId, file),
  };

  payments = {
    createCheckout: (data: any) => this.createCheckout(typeof data === 'string' ? data : data.agentId),
    createPaymentIntent: (agentId: string) => this.createPaymentIntent(agentId),
    confirmPayment: (agentId: string, paymentIntentId: string) => this.confirmPayment(agentId, paymentIntentId),
    getPurchases: () => this.getPurchases(),
    getEarnings: () => this.getEarnings(),
    connectStripe: () => this.connectStripeDeveloper(),
  };

  subscriptions = {
    getTiers: () => this.getSubscriptionTiers(),
    getMy: () => this.getMySubscription(),
    canExecute: () => this.canExecuteSubscription(),
    create: (tierId: string, billingCycle: 'MONTHLY' | 'ANNUAL') => this.createSubscription(tierId, billingCycle),
    confirm: (subscriptionId: string) => this.confirmSubscription(subscriptionId),
    cancel: () => this.cancelSubscription(),
    change: (tierId: string, billingCycle: 'MONTHLY' | 'ANNUAL') => this.changeSubscription(tierId, billingCycle),
    startTrial: () => this.startPremiumTrial(),
    getTrialStatus: () => this.getTrialStatus(),
  };
}

export class ApiError extends Error {
  public statusCode: number;
  public code: string;
  public responseData: any;

  constructor(message: string, statusCode: number, code: string, responseData?: any) {
    super(message);
    this.statusCode = statusCode;
    this.code = code;
    this.responseData = responseData;
  }
}

export const api = new ApiClient(API_URL);
