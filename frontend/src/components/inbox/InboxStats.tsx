'use client'

import { Mail, MailOpen, Star, Clock } from 'lucide-react'
import { motion } from 'framer-motion'
import type { InboxStats as InboxStatsType } from '@/types'

interface Props {
  stats?: InboxStatsType | null
}

export function InboxStats({ stats }: Props) {
  const statItems = [
    {
      icon: Mail,
      label: 'Total Emails',
      value: stats?.total_emails || 0,
      color: 'from-primary-500 to-primary-600',
    },
    {
      icon: MailOpen,
      label: 'Unread',
      value: stats?.unread_count || 0,
      color: 'from-accent-500 to-accent-600',
    },
    {
      icon: Star,
      label: 'Starred',
      value: stats?.starred_count || 0,
      color: 'from-yellow-500 to-orange-500',
    },
    {
      icon: Clock,
      label: 'Today',
      value: stats?.emails_today || 0,
      color: 'from-green-500 to-emerald-500',
    },
  ]

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      {statItems.map((item, index) => (
        <motion.div
          key={item.label}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: index * 0.1 }}
          className="glass-card p-4"
        >
          <div className="flex items-center gap-3">
            <div className={`p-2.5 rounded-xl bg-gradient-to-br ${item.color}`}>
              <item.icon className="w-5 h-5 text-white" />
            </div>
            <div>
              <p className="text-2xl font-bold text-surface-100">{item.value}</p>
              <p className="text-sm text-surface-500">{item.label}</p>
            </div>
          </div>
        </motion.div>
      ))}
    </div>
  )
}

