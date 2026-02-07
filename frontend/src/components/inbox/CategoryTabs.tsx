'use client'

import { cn } from '@/lib/utils'
import type { EmailCategory } from '@/types'

const categories: { key: EmailCategory | 'all'; label: string }[] = [
  { key: 'all', label: 'All' },
  { key: 'urgent', label: 'Urgent' },
  { key: 'meeting', label: 'Meetings' },
  { key: 'task', label: 'Tasks' },
  { key: 'ticket', label: 'Tickets' },
  { key: 'informational', label: 'Info' },
  { key: 'personal', label: 'Personal' },
]

interface Props {
  activeCategory: EmailCategory | 'all'
  onCategoryChange: (category: EmailCategory | 'all') => void
  categoryCounts?: Record<string, number>
}

export function CategoryTabs({ activeCategory, onCategoryChange, categoryCounts }: Props) {
  return (
    <div className="flex gap-2 overflow-x-auto pb-2">
      {categories.map((category) => {
        const count = category.key !== 'all' ? categoryCounts?.[category.key] || 0 : null
        const isActive = activeCategory === category.key

        return (
          <button
            key={category.key}
            onClick={() => onCategoryChange(category.key)}
            className={cn(
              'px-4 py-2 rounded-xl font-medium whitespace-nowrap transition-all duration-200',
              isActive
                ? 'bg-primary-500/20 text-primary-400 border border-primary-500/30'
                : 'bg-surface-800/50 text-surface-400 border border-surface-700/50 hover:border-surface-600 hover:text-surface-300'
            )}
          >
            {category.label}
            {count !== null && count > 0 && (
              <span className={cn(
                'ml-2 px-1.5 py-0.5 text-xs rounded-md',
                isActive ? 'bg-primary-500/30' : 'bg-surface-700'
              )}>
                {count}
              </span>
            )}
          </button>
        )
      })}
    </div>
  )
}

