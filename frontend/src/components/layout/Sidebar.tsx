'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { 
  Mail, Inbox, Star, Send, Archive, Trash2, Tag, 
  Settings, Bot, Clock, Zap, BarChart3
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { useEmailStore } from '@/stores/emailStore'

const mainNavItems = [
  { icon: Inbox, label: 'Inbox', href: '/dashboard', badge: 'unread_count' },
  { icon: Star, label: 'Starred', href: '/dashboard/starred' },
  { icon: Send, label: 'Sent', href: '/dashboard/sent' },
  { icon: Archive, label: 'Archive', href: '/dashboard/archive' },
  { icon: Trash2, label: 'Trash', href: '/dashboard/trash' },
]

const agentNavItems = [
  { icon: Bot, label: 'AI Actions', href: '/dashboard/actions' },
  { icon: Clock, label: 'Timeline', href: '/dashboard/timeline' },
  { icon: Zap, label: 'Automation', href: '/dashboard/rules' },
  { icon: BarChart3, label: 'Analytics', href: '/dashboard/analytics' },
]

const categories = [
  { name: 'Urgent', color: 'bg-orange-500', key: 'urgent' },
  { name: 'Meeting', color: 'bg-blue-500', key: 'meeting' },
  { name: 'Task', color: 'bg-purple-500', key: 'task' },
  { name: 'Ticket', color: 'bg-yellow-500', key: 'ticket' },
  { name: 'Personal', color: 'bg-pink-500', key: 'personal' },
]

export function Sidebar() {
  const pathname = usePathname()
  const inboxStats = useEmailStore((state) => state.inboxStats)

  return (
    <aside className="w-64 h-screen fixed left-0 top-0 bg-surface-900/50 backdrop-blur-xl border-r border-surface-800 flex flex-col">
      {/* Logo */}
      <div className="p-4 border-b border-surface-800">
        <Link href="/dashboard" className="flex items-center gap-3">
          <div className="p-2 bg-gradient-to-br from-primary-500 to-accent-500 rounded-xl">
            <Mail className="w-5 h-5 text-white" />
          </div>
          <span className="text-lg font-bold text-surface-100">Email Agent</span>
        </Link>
      </div>

      {/* Main Navigation */}
      <nav className="flex-1 overflow-y-auto py-4">
        <div className="px-3 mb-6">
          {mainNavItems.map((item) => {
            const isActive = pathname === item.href
            const badge = item.badge && inboxStats 
              ? inboxStats[item.badge as keyof typeof inboxStats] 
              : null
            
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  'flex items-center gap-3 px-3 py-2.5 rounded-xl mb-1 transition-all duration-200',
                  isActive 
                    ? 'bg-primary-500/20 text-primary-400' 
                    : 'text-surface-400 hover:text-surface-200 hover:bg-surface-800/50'
                )}
              >
                <item.icon className="w-5 h-5" />
                <span className="flex-1 font-medium">{item.label}</span>
                {badge && badge > 0 && (
                  <span className="px-2 py-0.5 text-xs font-semibold bg-primary-500 text-white rounded-full">
                    {badge}
                  </span>
                )}
              </Link>
            )
          })}
        </div>

        {/* Agent Section */}
        <div className="px-3 mb-6">
          <h3 className="px-3 mb-2 text-xs font-semibold text-surface-500 uppercase tracking-wider">
            AI Agent
          </h3>
          {agentNavItems.map((item) => {
            const isActive = pathname === item.href
            
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  'flex items-center gap-3 px-3 py-2.5 rounded-xl mb-1 transition-all duration-200',
                  isActive 
                    ? 'bg-accent-500/20 text-accent-400' 
                    : 'text-surface-400 hover:text-surface-200 hover:bg-surface-800/50'
                )}
              >
                <item.icon className="w-5 h-5" />
                <span className="font-medium">{item.label}</span>
              </Link>
            )
          })}
        </div>

        {/* Categories */}
        <div className="px-3">
          <h3 className="px-3 mb-2 text-xs font-semibold text-surface-500 uppercase tracking-wider">
            Categories
          </h3>
          {categories.map((category) => {
            const count = inboxStats?.category_counts?.[category.key] || 0
            
            return (
              <Link
                key={category.key}
                href={`/dashboard?category=${category.key}`}
                className="flex items-center gap-3 px-3 py-2 rounded-xl text-surface-400 hover:text-surface-200 hover:bg-surface-800/50 transition-all duration-200"
              >
                <span className={cn('w-2.5 h-2.5 rounded-full', category.color)} />
                <span className="flex-1">{category.name}</span>
                {count > 0 && (
                  <span className="text-xs text-surface-500">{count}</span>
                )}
              </Link>
            )
          })}
        </div>
      </nav>

      {/* Settings */}
      <div className="p-3 border-t border-surface-800">
        <Link
          href="/dashboard/settings"
          className={cn(
            'flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-200',
            pathname === '/dashboard/settings'
              ? 'bg-surface-800 text-surface-200'
              : 'text-surface-400 hover:text-surface-200 hover:bg-surface-800/50'
          )}
        >
          <Settings className="w-5 h-5" />
          <span className="font-medium">Settings</span>
        </Link>
      </div>
    </aside>
  )
}

