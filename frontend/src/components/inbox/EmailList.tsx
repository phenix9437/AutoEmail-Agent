'use client'

import { Star, Paperclip } from 'lucide-react'
import { cn, formatEmailDate, truncateText, getCategoryColor } from '@/lib/utils'
import type { Email } from '@/types'

interface Props {
  emails: Email[]
  selectedId?: number
  onSelect: (email: Email) => void
}

export function EmailList({ emails, selectedId, onSelect }: Props) {
  if (emails.length === 0) {
    return (
      <div className="flex-1 flex items-center justify-center text-surface-500 p-8">
        <p>No emails found</p>
      </div>
    )
  }

  return (
    <div className="flex-1 overflow-y-auto">
      {emails.map((email) => (
        <EmailRow 
          key={email.id} 
          email={email}
          isSelected={selectedId === email.id}
          onClick={() => onSelect(email)}
        />
      ))}
    </div>
  )
}

interface EmailRowProps {
  email: Email
  isSelected: boolean
  onClick: () => void
}

function EmailRow({ email, isSelected, onClick }: EmailRowProps) {
  return (
    <button
      onClick={onClick}
      className={cn(
        'w-full p-4 text-left border-b border-surface-800 hover:bg-surface-800/50 transition-all duration-200',
        isSelected && 'bg-primary-500/10 border-l-2 border-l-primary-500',
        email.is_unread && 'bg-surface-800/30'
      )}
    >
      <div className="flex items-start gap-3">
        {/* Avatar */}
        <div className="w-10 h-10 rounded-full bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center text-white font-semibold text-sm flex-shrink-0">
          {email.from_name?.charAt(0) || email.from_email.charAt(0).toUpperCase()}
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-2 mb-1">
            <span className={cn(
              'font-medium truncate',
              email.is_unread ? 'text-surface-100' : 'text-surface-300'
            )}>
              {email.from_name || email.from_email}
            </span>
            <span className="text-xs text-surface-500 flex-shrink-0">
              {email.received_at && formatEmailDate(email.received_at)}
            </span>
          </div>

          <div className={cn(
            'text-sm truncate mb-1',
            email.is_unread ? 'text-surface-200 font-medium' : 'text-surface-400'
          )}>
            {email.subject || '(No subject)'}
          </div>

          <div className="text-sm text-surface-500 truncate">
            {truncateText(email.snippet || '', 80)}
          </div>

          {/* Tags & Indicators */}
          <div className="flex items-center gap-2 mt-2">
            {email.classification?.category && (
              <span className={cn(
                'category-badge',
                getCategoryColor(email.classification.category)
              )}>
                {email.classification.category}
              </span>
            )}

            {email.is_starred && (
              <Star className="w-4 h-4 text-yellow-400 fill-yellow-400" />
            )}

            {email.has_attachments && (
              <Paperclip className="w-4 h-4 text-surface-500" />
            )}

            {email.is_unread && (
              <span className="w-2 h-2 rounded-full bg-primary-500" />
            )}
          </div>
        </div>
      </div>
    </button>
  )
}

