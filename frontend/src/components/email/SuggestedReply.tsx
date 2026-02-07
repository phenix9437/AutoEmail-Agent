'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Loader2, RefreshCw, Send, Save, Sparkles } from 'lucide-react'
import { repliesApi } from '@/lib/api'
import { cn, getConfidenceColor } from '@/lib/utils'
import toast from 'react-hot-toast'
import type { Email } from '@/types'

interface Props {
  email: Email
}

const tones = [
  { value: 'professional', label: 'Professional' },
  { value: 'friendly', label: 'Friendly' },
  { value: 'formal', label: 'Formal' },
  { value: 'casual', label: 'Casual' },
]

export function SuggestedReply({ email }: Props) {
  const [tone, setTone] = useState('professional')
  const [editedReply, setEditedReply] = useState('')
  const [isEditing, setIsEditing] = useState(false)
  const queryClient = useQueryClient()

  // Fetch suggested reply
  const { data: suggestion, isLoading, refetch } = useQuery({
    queryKey: ['suggested-reply', email.id, tone],
    queryFn: async () => {
      const response = await repliesApi.get(email.id, tone)
      return response.data
    },
    enabled: true,
  })

  // Set initial edited reply when suggestion loads
  useState(() => {
    if (suggestion?.suggested_reply && !editedReply) {
      setEditedReply(suggestion.suggested_reply)
    }
  })

  // Regenerate mutation
  const regenerateMutation = useMutation({
    mutationFn: () => repliesApi.regenerate(email.id, tone),
    onSuccess: (data) => {
      queryClient.setQueryData(['suggested-reply', email.id, tone], data.data)
      setEditedReply(data.data.suggested_reply)
      toast.success('Reply regenerated')
    },
    onError: () => {
      toast.error('Failed to regenerate reply')
    },
  })

  // Send mutation
  const sendMutation = useMutation({
    mutationFn: () => repliesApi.approve(email.id, editedReply || suggestion?.suggested_reply || '', true),
    onSuccess: () => {
      toast.success('Reply sent!')
      queryClient.invalidateQueries({ queryKey: ['emails'] })
    },
    onError: () => {
      toast.error('Failed to send reply')
    },
  })

  // Save as draft mutation
  const draftMutation = useMutation({
    mutationFn: () => repliesApi.approve(email.id, editedReply || suggestion?.suggested_reply || '', false),
    onSuccess: () => {
      toast.success('Draft saved')
    },
    onError: () => {
      toast.error('Failed to save draft')
    },
  })

  const displayReply = isEditing ? editedReply : suggestion?.suggested_reply || ''

  return (
    <div className="p-4 bg-surface-800/30">
      {/* Tone Selector */}
      <div className="flex items-center gap-2 mb-4">
        <Sparkles className="w-4 h-4 text-accent-400" />
        <span className="text-sm text-surface-400">Tone:</span>
        <div className="flex gap-1">
          {tones.map((t) => (
            <button
              key={t.value}
              onClick={() => setTone(t.value)}
              className={cn(
                'px-3 py-1 text-xs rounded-lg transition-colors',
                tone === t.value
                  ? 'bg-primary-500/20 text-primary-400 border border-primary-500/30'
                  : 'bg-surface-700/50 text-surface-400 hover:text-surface-300'
              )}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {/* Reply Content */}
      <div className="mb-4">
        {isLoading ? (
          <div className="h-32 flex items-center justify-center">
            <Loader2 className="w-6 h-6 animate-spin text-primary-400" />
          </div>
        ) : isEditing ? (
          <textarea
            value={editedReply}
            onChange={(e) => setEditedReply(e.target.value)}
            className="w-full h-40 p-3 bg-surface-800 border border-surface-700 rounded-xl text-surface-200 resize-none focus:outline-none focus:ring-2 focus:ring-primary-500/50"
            placeholder="Edit your reply..."
          />
        ) : (
          <div
            className="p-4 bg-surface-800/50 rounded-xl text-surface-300 text-sm whitespace-pre-wrap cursor-pointer hover:bg-surface-800 transition-colors"
            onClick={() => {
              setEditedReply(suggestion?.suggested_reply || '')
              setIsEditing(true)
            }}
          >
            {displayReply || 'Click to compose reply...'}
          </div>
        )}
      </div>

      {/* Confidence Score */}
      {suggestion && (
        <div className="flex items-center gap-4 mb-4 text-sm">
          <span className="text-surface-500">Style Match:</span>
          <span className={cn(getConfidenceColor(suggestion.style_match_score))}>
            {Math.round(suggestion.style_match_score * 100)}%
          </span>
          <span className="text-surface-500">Confidence:</span>
          <span className={cn(getConfidenceColor(suggestion.confidence))}>
            {Math.round(suggestion.confidence * 100)}%
          </span>
        </div>
      )}

      {/* Actions */}
      <div className="flex items-center justify-between">
        <div className="flex gap-2">
          <button
            onClick={() => regenerateMutation.mutate()}
            disabled={regenerateMutation.isPending}
            className="btn-secondary flex items-center gap-2 text-sm"
          >
            <RefreshCw className={cn('w-4 h-4', regenerateMutation.isPending && 'animate-spin')} />
            Regenerate
          </button>
          {isEditing && (
            <button
              onClick={() => setIsEditing(false)}
              className="px-3 py-2 text-sm text-surface-400 hover:text-surface-300"
            >
              Cancel Edit
            </button>
          )}
        </div>

        <div className="flex gap-2">
          <button
            onClick={() => draftMutation.mutate()}
            disabled={draftMutation.isPending || !displayReply}
            className="btn-secondary flex items-center gap-2 text-sm"
          >
            <Save className="w-4 h-4" />
            Save Draft
          </button>
          <button
            onClick={() => sendMutation.mutate()}
            disabled={sendMutation.isPending || !displayReply}
            className="btn-primary flex items-center gap-2 text-sm"
          >
            <Send className="w-4 h-4" />
            Send
          </button>
        </div>
      </div>
    </div>
  )
}

