'use client'

import { useQuery } from '@tanstack/react-query'
import { User, Building2, Calendar, MapPin, DollarSign, AlertTriangle } from 'lucide-react'
import { classificationsApi } from '@/lib/api'
import { cn, getConfidenceColor } from '@/lib/utils'
import { Loader2 } from 'lucide-react'

interface Props {
  emailId: number
}

export function ClassificationPanel({ emailId }: Props) {
  const { data: classification, isLoading } = useQuery({
    queryKey: ['classification', emailId],
    queryFn: async () => {
      const response = await classificationsApi.get(emailId)
      return response.data
    },
  })

  if (isLoading) {
    return (
      <div className="p-4 flex justify-center">
        <Loader2 className="w-5 h-5 animate-spin text-primary-400" />
      </div>
    )
  }

  if (!classification) {
    return (
      <div className="p-4 text-sm text-surface-500 text-center">
        No classification data available
      </div>
    )
  }

  const entities = classification.extracted_entities

  return (
    <div className="p-4 bg-surface-800/30 border-b border-surface-800 space-y-4">
      {/* Category Scores */}
      <div>
        <h4 className="text-xs font-semibold text-surface-500 uppercase tracking-wider mb-2">
          Category Confidence
        </h4>
        <div className="grid grid-cols-4 gap-2">
          {Object.entries(classification.category_scores || {}).map(([category, score]) => (
            <div key={category} className="text-center">
              <div className="h-1 bg-surface-700 rounded-full overflow-hidden mb-1">
                <div
                  className="h-full bg-primary-500"
                  style={{ width: `${(score as number) * 100}%` }}
                />
              </div>
              <span className="text-xs text-surface-500 capitalize">{category}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Intent & Urgency */}
      <div className="flex gap-4">
        <div className="flex-1">
          <h4 className="text-xs font-semibold text-surface-500 uppercase tracking-wider mb-1">
            Intent
          </h4>
          <p className="text-sm text-surface-300">
            {classification.primary_intent?.replace(/_/g, ' ') || 'Unknown'}
          </p>
        </div>
        <div className="flex-1">
          <h4 className="text-xs font-semibold text-surface-500 uppercase tracking-wider mb-1">
            Urgency
          </h4>
          <div className="flex items-center gap-2">
            <div className="h-2 flex-1 bg-surface-700 rounded-full overflow-hidden">
              <div
                className={cn(
                  'h-full rounded-full',
                  classification.urgency_score > 0.7
                    ? 'bg-red-500'
                    : classification.urgency_score > 0.4
                    ? 'bg-yellow-500'
                    : 'bg-green-500'
                )}
                style={{ width: `${classification.urgency_score * 100}%` }}
              />
            </div>
            <span className="text-xs text-surface-400">
              {Math.round(classification.urgency_score * 100)}%
            </span>
          </div>
        </div>
        <div className="flex-1">
          <h4 className="text-xs font-semibold text-surface-500 uppercase tracking-wider mb-1">
            Sentiment
          </h4>
          <p className={cn(
            'text-sm capitalize',
            classification.sentiment === 'positive' && 'text-green-400',
            classification.sentiment === 'negative' && 'text-red-400',
            classification.sentiment === 'neutral' && 'text-surface-400'
          )}>
            {classification.sentiment || 'Neutral'}
          </p>
        </div>
      </div>

      {/* Extracted Entities */}
      {entities && (
        <div>
          <h4 className="text-xs font-semibold text-surface-500 uppercase tracking-wider mb-2">
            Extracted Entities
          </h4>
          <div className="flex flex-wrap gap-2">
            {entities.people?.map((person, i) => (
              <EntityTag key={`person-${i}`} icon={User} label={person} color="primary" />
            ))}
            {entities.organizations?.map((org, i) => (
              <EntityTag key={`org-${i}`} icon={Building2} label={org} color="accent" />
            ))}
            {entities.dates?.map((date, i) => (
              <EntityTag key={`date-${i}`} icon={Calendar} label={date} color="blue" />
            ))}
            {entities.locations?.map((loc, i) => (
              <EntityTag key={`loc-${i}`} icon={MapPin} label={loc} color="green" />
            ))}
            {entities.money?.map((money, i) => (
              <EntityTag key={`money-${i}`} icon={DollarSign} label={money} color="yellow" />
            ))}
          </div>
        </div>
      )}

      {/* Action Items */}
      {classification.extracted_actions?.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-surface-500 uppercase tracking-wider mb-2">
            Action Items
          </h4>
          <div className="space-y-2">
            {classification.extracted_actions.map((action, i) => (
              <div key={i} className="flex items-start gap-2 p-2 bg-surface-800/50 rounded-lg">
                <AlertTriangle className="w-4 h-4 text-yellow-400 mt-0.5" />
                <div>
                  <p className="text-sm text-surface-300">{action.action}</p>
                  {action.deadline && (
                    <p className="text-xs text-surface-500">Due: {action.deadline}</p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Key Phrases */}
      {classification.key_phrases?.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-surface-500 uppercase tracking-wider mb-2">
            Key Phrases
          </h4>
          <div className="flex flex-wrap gap-1">
            {classification.key_phrases.map((phrase, i) => (
              <span
                key={i}
                className="px-2 py-0.5 text-xs bg-surface-700 text-surface-300 rounded"
              >
                {phrase}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function EntityTag({ 
  icon: Icon, 
  label, 
  color 
}: { 
  icon: any
  label: string
  color: 'primary' | 'accent' | 'blue' | 'green' | 'yellow'
}) {
  const colors = {
    primary: 'bg-primary-500/20 text-primary-400 border-primary-500/30',
    accent: 'bg-accent-500/20 text-accent-400 border-accent-500/30',
    blue: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
    green: 'bg-green-500/20 text-green-400 border-green-500/30',
    yellow: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
  }

  return (
    <span className={cn('inline-flex items-center gap-1 px-2 py-1 text-xs rounded border', colors[color])}>
      <Icon className="w-3 h-3" />
      {label}
    </span>
  )
}

