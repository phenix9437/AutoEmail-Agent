'use client'

import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Bot, Check, X, ChevronDown, ChevronUp } from 'lucide-react'
import { actionsApi } from '@/lib/api'
import { cn, getStatusColor, formatRelativeTime } from '@/lib/utils'
import toast from 'react-hot-toast'
import type { AgentAction } from '@/types'

interface Props {
  actions: AgentAction[]
}

export function PendingActions({ actions }: Props) {
  const [isExpanded, setIsExpanded] = useState(true)

  return (
    <div className="glass-card overflow-hidden">
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full p-4 flex items-center justify-between bg-accent-500/10 border-b border-accent-500/20"
      >
        <div className="flex items-center gap-3">
          <div className="p-2 bg-accent-500/20 rounded-lg">
            <Bot className="w-5 h-5 text-accent-400" />
          </div>
          <div className="text-left">
            <p className="font-semibold text-surface-100">
              {actions.length} Pending Action{actions.length !== 1 ? 's' : ''}
            </p>
            <p className="text-sm text-surface-400">
              Review and approve AI-suggested actions
            </p>
          </div>
        </div>
        {isExpanded ? (
          <ChevronUp className="w-5 h-5 text-surface-400" />
        ) : (
          <ChevronDown className="w-5 h-5 text-surface-400" />
        )}
      </button>

      {isExpanded && (
        <div className="divide-y divide-surface-800">
          {actions.map((action) => (
            <PendingActionItem key={action.id} action={action} />
          ))}
        </div>
      )}
    </div>
  )
}

function PendingActionItem({ action }: { action: AgentAction }) {
  const queryClient = useQueryClient()

  const approveMutation = useMutation({
    mutationFn: () => actionsApi.approve(action.id, { approved: true }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pending-actions'] })
      queryClient.invalidateQueries({ queryKey: ['emails'] })
      toast.success('Action approved and executed')
    },
    onError: () => {
      toast.error('Failed to approve action')
    },
  })

  const rejectMutation = useMutation({
    mutationFn: () => actionsApi.approve(action.id, { approved: false, rejection_reason: 'Rejected by user' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pending-actions'] })
      toast.success('Action rejected')
    },
    onError: () => {
      toast.error('Failed to reject action')
    },
  })

  const actionTypeLabels: Record<string, string> = {
    auto_reply: 'Auto Reply',
    draft_reply: 'Create Draft',
    schedule_meeting: 'Schedule Meeting',
    create_task: 'Create Task',
    label: 'Apply Label',
    archive: 'Archive',
    delete: 'Delete',
    mark_read: 'Mark as Read',
    star: 'Star',
    flag_urgent: 'Flag Urgent',
  }

  return (
    <div className="p-4 flex items-center gap-4">
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <span className="font-medium text-surface-200">
            {actionTypeLabels[action.action_type] || action.action_type}
          </span>
          <span className={cn('px-2 py-0.5 text-xs rounded-full', getStatusColor(action.status))}>
            {action.status}
          </span>
        </div>
        <p className="text-sm text-surface-400 truncate">
          {action.decision_reasoning || 'AI-suggested action'}
        </p>
        <p className="text-xs text-surface-500">
          {formatRelativeTime(action.created_at)}
        </p>
      </div>

      <div className="flex items-center gap-2">
        <span className="text-sm text-surface-500">
          {Math.round(action.confidence * 100)}%
        </span>
        
        <button
          onClick={() => rejectMutation.mutate()}
          disabled={rejectMutation.isPending}
          className="p-2 rounded-lg text-red-400 hover:bg-red-500/20 transition-colors"
          title="Reject"
        >
          <X className="w-5 h-5" />
        </button>
        
        <button
          onClick={() => approveMutation.mutate()}
          disabled={approveMutation.isPending}
          className="p-2 rounded-lg text-green-400 hover:bg-green-500/20 transition-colors"
          title="Approve"
        >
          <Check className="w-5 h-5" />
        </button>
      </div>
    </div>
  )
}

