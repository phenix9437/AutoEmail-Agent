// User types
export interface User {
  id: number
  email: string
  name?: string
  picture?: string
}

// Email types
export interface Email {
  id: number
  gmail_message_id: string
  gmail_thread_id: string
  subject?: string
  from_email: string
  from_name?: string
  to_emails: string[]
  cc_emails: string[]
  snippet?: string
  body_text?: string
  body_html?: string
  has_attachments: boolean
  attachments: Attachment[]
  labels: string[]
  is_unread: boolean
  is_starred: boolean
  is_important: boolean
  is_archived: boolean
  received_at?: string
  created_at: string
  classification?: ClassificationSummary
}

export interface Attachment {
  name: string
  mime_type: string
  size: number
  attachment_id: string
}

export interface ClassificationSummary {
  category: string
  confidence: number
  urgency_score: number
  primary_intent?: string
}

// Classification types
export interface Classification {
  id: number
  email_id: number
  category: EmailCategory
  confidence: number
  category_scores: Record<string, number>
  extracted_entities: EntityExtractions
  primary_intent?: string
  intent_confidence?: number
  extracted_actions: ActionItem[]
  urgency_score: number
  priority_score: number
  sentiment?: string
  sentiment_score?: number
  key_phrases: string[]
  is_manual_override: boolean
  created_at: string
  updated_at: string
}

export type EmailCategory = 
  | 'spam'
  | 'urgent'
  | 'meeting'
  | 'task'
  | 'ticket'
  | 'informational'
  | 'personal'
  | 'promotional'

export interface EntityExtractions {
  people: string[]
  organizations: string[]
  dates: string[]
  times: string[]
  locations: string[]
  money: string[]
  emails: string[]
  phone_numbers: string[]
}

export interface ActionItem {
  action: string
  deadline?: string
  assignee?: string
  priority?: string
}

// Action types
export interface AgentAction {
  id: number
  email_id: number
  user_id: number
  action_type: ActionType
  status: ActionStatus
  decision_reasoning?: string
  confidence: number
  action_params: Record<string, any>
  suggested_reply?: string
  suggested_reply_html?: string
  reply_style_match_score?: number
  executed_at?: string
  execution_result?: Record<string, any>
  is_reversible: boolean
  rolled_back_at?: string
  rollback_reason?: string
  triggered_by_rule_id?: number
  created_at: string
  updated_at: string
}

export type ActionType =
  | 'auto_reply'
  | 'draft_reply'
  | 'schedule_meeting'
  | 'create_task'
  | 'label'
  | 'archive'
  | 'delete'
  | 'mark_read'
  | 'mark_unread'
  | 'star'
  | 'unstar'
  | 'forward'
  | 'flag_urgent'
  | 'no_action'

export type ActionStatus =
  | 'pending'
  | 'approved'
  | 'executed'
  | 'rejected'
  | 'failed'
  | 'rolled_back'

// Rule types
export interface AutomationRule {
  id: number
  user_id: number
  name: string
  description?: string
  is_enabled: boolean
  priority: number
  conditions: RuleCondition[]
  or_conditions: RuleCondition[]
  actions: RuleAction[]
  stop_processing: boolean
  require_approval: boolean
  max_executions_per_day?: number
  total_executions: number
  executions_today: number
  last_triggered_at?: string
  created_at: string
  updated_at: string
}

export interface RuleCondition {
  type: string
  operator: string
  value: any
}

export interface RuleAction {
  type: string
  params: Record<string, any>
}

// Inbox stats
export interface InboxStats {
  total_emails: number
  unread_count: number
  starred_count: number
  category_counts: Record<string, number>
  emails_today: number
  emails_this_week: number
  last_sync_at?: string
}

// Action timeline
export interface ActionTimelineEntry {
  id: number
  action_type: string
  status: string
  email_subject?: string
  email_from?: string
  decision_reasoning?: string
  confidence: number
  created_at: string
  executed_at?: string
}

// Suggested reply
export interface SuggestedReply {
  email_id: number
  suggested_reply: string
  suggested_reply_html?: string
  style_match_score: number
  confidence: number
  alternatives: string[]
  tone: string
  estimated_length: string
}

// Agent confidence
export interface AgentConfidence {
  email_id: number
  overall_confidence: number
  classification_confidence: number
  intent_confidence: number
  reply_confidence?: number
  recommended_action: string
  action_confidence: number
  risk_level: 'low' | 'medium' | 'high'
  requires_approval: boolean
  reasoning: string
}

