'use client'

import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { 
  Star, Archive, Trash2, Reply, Forward, MoreHorizontal, 
  Paperclip, Bot, Sparkles, ChevronDown, ChevronUp
} from 'lucide-react'
import { emailsApi, actionsApi } from '@/lib/api'
import { useEmailStore } from '@/stores/emailStore'
import { cn, formatFullDate, getCategoryColor, getConfidenceColor, formatBytes } from '@/lib/utils'
import { SuggestedReply } from '@/components/email/SuggestedReply'
import { ClassificationPanel } from '@/components/email/ClassificationPanel'
import toast from 'react-hot-toast'
import type { Email } from '@/types'

interface Props {
  email: Email
}

export function EmailDetail({ email }: Props) {
  const [showReply, setShowReply] = useState(false)
  const [showClassification, setShowClassification] = useState(false)
  const queryClient = useQueryClient()
  const { updateEmail } = useEmailStore()

  // Star mutation
  const starMutation = useMutation({
    mutationFn: () => emailsApi.update(email.id, { is_starred: !email.is_starred }),
    onSuccess: () => {
      updateEmail(email.id, { is_starred: !email.is_starred })
      toast.success(email.is_starred ? 'Unstarred' : 'Starred')
    },
  })

  // Archive mutation
  const archiveMutation = useMutation({
    mutationFn: () => emailsApi.archive(email.id),
    onSuccess: () => {
      updateEmail(email.id, { is_archived: true })
      queryClient.invalidateQueries({ queryKey: ['emails'] })
      toast.success('Email archived')
    },
  })

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: () => emailsApi.delete(email.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['emails'] })
      toast.success('Email deleted')
    },
  })

  // Process with AI mutation
  const processMutation = useMutation({
    mutationFn: () => actionsApi.processEmail(email.id),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['pending-actions'] })
      toast.success('Email processed by AI agent')
    },
    onError: () => {
      toast.error('Failed to process email')
    },
  })

  // Mark as read when viewing
  useMutation({
    mutationFn: () => emailsApi.update(email.id, { is_unread: false }),
    onSuccess: () => {
      if (email.is_unread) {
        updateEmail(email.id, { is_unread: false })
      }
    },
  })

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-4 border-b border-surface-800">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1 min-w-0">
            <h2 className="text-xl font-semibold text-surface-100 mb-1 truncate">
              {email.subject || '(No subject)'}
            </h2>
            <div className="flex items-center gap-2 flex-wrap">
              {email.classification?.category && (
                <span className={cn(
                  'category-badge',
                  getCategoryColor(email.classification.category)
                )}>
                  {email.classification.category}
                </span>
              )}
              {email.classification?.confidence && (
                <span className={cn(
                  'text-xs',
                  getConfidenceColor(email.classification.confidence)
                )}>
                  {Math.round(email.classification.confidence * 100)}% confidence
                </span>
              )}
            </div>
          </div>

          {/* Actions */}
          <div className="flex items-center gap-1">
            <button
              onClick={() => processMutation.mutate()}
              disabled={processMutation.isPending}
              className="p-2 rounded-lg text-accent-400 hover:bg-accent-500/20 transition-colors"
              title="Process with AI"
            >
              <Bot className="w-5 h-5" />
            </button>
            <button
              onClick={() => starMutation.mutate()}
              className="p-2 rounded-lg text-surface-400 hover:bg-surface-800 transition-colors"
            >
              <Star className={cn(
                'w-5 h-5',
                email.is_starred && 'text-yellow-400 fill-yellow-400'
              )} />
            </button>
            <button
              onClick={() => archiveMutation.mutate()}
              className="p-2 rounded-lg text-surface-400 hover:bg-surface-800 transition-colors"
            >
              <Archive className="w-5 h-5" />
            </button>
            <button
              onClick={() => deleteMutation.mutate()}
              className="p-2 rounded-lg text-surface-400 hover:bg-red-500/20 hover:text-red-400 transition-colors"
            >
              <Trash2 className="w-5 h-5" />
            </button>
          </div>
        </div>
      </div>

      {/* Sender Info */}
      <div className="p-4 border-b border-surface-800">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-full bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center text-white font-semibold">
            {email.from_name?.charAt(0) || email.from_email.charAt(0).toUpperCase()}
          </div>
          <div className="flex-1">
            <p className="font-medium text-surface-100">
              {email.from_name || email.from_email}
            </p>
            <p className="text-sm text-surface-500">{email.from_email}</p>
          </div>
          <div className="text-right">
            <p className="text-sm text-surface-500">
              {email.received_at && formatFullDate(email.received_at)}
            </p>
            {email.to_emails.length > 0 && (
              <p className="text-xs text-surface-600">
                To: {email.to_emails.join(', ')}
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Classification Panel (Collapsible) */}
      <button
        onClick={() => setShowClassification(!showClassification)}
        className="w-full p-3 flex items-center justify-between text-sm text-surface-400 hover:bg-surface-800/50 border-b border-surface-800 transition-colors"
      >
        <span className="flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-accent-400" />
          AI Analysis
        </span>
        {showClassification ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
      </button>
      
      {showClassification && email.classification && (
        <ClassificationPanel emailId={email.id} />
      )}

      {/* Body */}
      <div className="flex-1 overflow-y-auto p-4">
        {email.body_html ? (
          <div 
            className="prose prose-invert prose-sm max-w-none"
            dangerouslySetInnerHTML={{ __html: email.body_html }}
          />
        ) : (
          <pre className="whitespace-pre-wrap text-surface-300 text-sm font-sans">
            {email.body_text}
          </pre>
        )}

        {/* Attachments */}
        {email.has_attachments && email.attachments.length > 0 && (
          <div className="mt-6 pt-4 border-t border-surface-800">
            <h4 className="text-sm font-medium text-surface-400 mb-3 flex items-center gap-2">
              <Paperclip className="w-4 h-4" />
              Attachments ({email.attachments.length})
            </h4>
            <div className="grid grid-cols-2 gap-2">
              {email.attachments.map((attachment, i) => (
                <div
                  key={i}
                  className="flex items-center gap-2 p-2 bg-surface-800/50 rounded-lg"
                >
                  <Paperclip className="w-4 h-4 text-surface-500" />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-surface-300 truncate">{attachment.name}</p>
                    <p className="text-xs text-surface-500">{formatBytes(attachment.size)}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Reply Section */}
      <div className="border-t border-surface-800">
        <button
          onClick={() => setShowReply(!showReply)}
          className="w-full p-3 flex items-center justify-center gap-2 text-primary-400 hover:bg-primary-500/10 transition-colors"
        >
          <Reply className="w-5 h-5" />
          {showReply ? 'Hide Reply' : 'Reply with AI'}
        </button>
        
        {showReply && <SuggestedReply email={email} />}
      </div>
    </div>
  )
}

