import axios from 'axios'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export const api = axios.create({
  baseURL: `${API_URL}/api/v1`,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor to add auth token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// Auth API
export const authApi = {
  getLoginUrl: () => api.get('/auth/login'),
  callback: (code: string, state?: string) => 
    api.get(`/auth/callback?code=${code}${state ? `&state=${state}` : ''}`),
  logout: () => api.post('/auth/logout'),
}

// Inbox API
export const inboxApi = {
  getStats: () => api.get('/inbox/stats'),
  sync: (fullSync = false, maxResults = 100) => 
    api.post('/inbox/sync', null, { params: { full_sync: fullSync, max_results: maxResults } }),
  getLabels: () => api.get('/inbox/labels'),
  getProfile: () => api.get('/inbox/profile'),
}

// Emails API
export const emailsApi = {
  list: (params?: {
    page?: number
    page_size?: number
    category?: string
    is_unread?: boolean
    is_starred?: boolean
    search?: string
  }) => api.get('/emails', { params }),
  
  get: (emailId: number) => api.get(`/emails/${emailId}`),
  
  update: (emailId: number, data: {
    is_unread?: boolean
    is_starred?: boolean
    is_archived?: boolean
    labels?: string[]
  }) => api.patch(`/emails/${emailId}`, data),
  
  send: (data: {
    to: string[]
    subject: string
    body_text?: string
    body_html?: string
    cc?: string[]
    bcc?: string[]
    reply_to_message_id?: string
    thread_id?: string
  }) => api.post('/emails/send', data),
  
  archive: (emailId: number) => api.post(`/emails/${emailId}/archive`),
  delete: (emailId: number, permanent = false) => 
    api.delete(`/emails/${emailId}`, { params: { permanent } }),
  
  getThread: (threadId: string) => api.get(`/emails/thread/${threadId}`),
}

// Classifications API
export const classificationsApi = {
  get: (emailId: number) => api.get(`/classifications/${emailId}`),
  classify: (emailId: number) => api.post(`/classifications/${emailId}/classify`),
  override: (emailId: number, data: { category: string; reason?: string }) =>
    api.post(`/classifications/${emailId}/override`, data),
  batchClassify: (emailIds: number[]) => 
    api.post('/classifications/batch', { email_ids: emailIds }),
  getStats: () => api.get('/classifications/stats'),
}

// Actions API
export const actionsApi = {
  list: (params?: {
    page?: number
    page_size?: number
    status?: string
    action_type?: string
  }) => api.get('/actions', { params }),
  
  getPending: () => api.get('/actions/pending'),
  getTimeline: (days = 7) => api.get('/actions/timeline', { params: { days } }),
  getStats: () => api.get('/actions/stats'),
  
  get: (actionId: number) => api.get(`/actions/${actionId}`),
  
  approve: (actionId: number, data: {
    approved: boolean
    modified_params?: Record<string, any>
    rejection_reason?: string
  }) => api.post(`/actions/${actionId}/approve`, data),
  
  rollback: (actionId: number, reason: string) =>
    api.post(`/actions/${actionId}/rollback`, { reason }),
  
  getConfidence: (emailId: number) => api.get(`/actions/confidence/${emailId}`),
  processEmail: (emailId: number, autoExecute = false) =>
    api.post(`/actions/process/${emailId}`, null, { params: { auto_execute: autoExecute } }),
}

// Replies API
export const repliesApi = {
  get: (emailId: number, tone = 'professional') => 
    api.get(`/replies/${emailId}`, { params: { tone } }),
  
  regenerate: (emailId: number, tone = 'professional', instructions?: string) =>
    api.post(`/replies/${emailId}/regenerate`, null, { params: { tone, instructions } }),
  
  approve: (emailId: number, replyText: string, sendNow = false) =>
    api.post(`/replies/${emailId}/approve`, null, { 
      params: { reply_text: replyText, send_now: sendNow } 
    }),
  
  update: (emailId: number, replyText: string) =>
    api.put(`/replies/${emailId}`, null, { params: { reply_text: replyText } }),
}

// Rules API
export const rulesApi = {
  list: () => api.get('/rules'),
  get: (ruleId: number) => api.get(`/rules/${ruleId}`),
  
  create: (data: {
    name: string
    description?: string
    conditions: any[]
    or_conditions?: any[]
    actions: any[]
    is_enabled?: boolean
    priority?: number
    stop_processing?: boolean
    require_approval?: boolean
    max_executions_per_day?: number
  }) => api.post('/rules', data),
  
  update: (ruleId: number, data: Partial<{
    name: string
    description: string
    conditions: any[]
    or_conditions: any[]
    actions: any[]
    is_enabled: boolean
    priority: number
    stop_processing: boolean
    require_approval: boolean
    max_executions_per_day: number
  }>) => api.put(`/rules/${ruleId}`, data),
  
  delete: (ruleId: number) => api.delete(`/rules/${ruleId}`),
  toggle: (ruleId: number, enabled: boolean) =>
    api.post(`/rules/${ruleId}/toggle`, { enabled }),
  
  test: (ruleId: number, emailId: number) =>
    api.post(`/rules/${ruleId}/test`, { email_id: emailId }),
  
  getStats: () => api.get('/rules/stats'),
}

