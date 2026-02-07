'use client'

import { useEffect, useState } from 'react'
import { useSearchParams } from 'next/navigation'
import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { emailsApi, inboxApi, actionsApi } from '@/lib/api'
import { useEmailStore } from '@/stores/emailStore'
import { EmailList } from '@/components/inbox/EmailList'
import { EmailDetail } from '@/components/email/EmailDetail'
import { InboxStats } from '@/components/inbox/InboxStats'
import { CategoryTabs } from '@/components/inbox/CategoryTabs'
import { PendingActions } from '@/components/agent/PendingActions'
import { Loader2 } from 'lucide-react'
import type { Email, EmailCategory } from '@/types'

export default function DashboardPage() {
  const searchParams = useSearchParams()
  const categoryParam = searchParams.get('category') as EmailCategory | null
  
  const { 
    emails, 
    setEmails, 
    selectedEmail, 
    setSelectedEmail,
    setInboxStats,
    activeCategory,
    setActiveCategory,
    searchQuery
  } = useEmailStore()

  // Set category from URL
  useEffect(() => {
    if (categoryParam) {
      setActiveCategory(categoryParam)
    }
  }, [categoryParam, setActiveCategory])

  // Fetch inbox stats
  const { data: stats } = useQuery({
    queryKey: ['inbox-stats'],
    queryFn: async () => {
      const response = await inboxApi.getStats()
      return response.data
    },
    refetchInterval: 60000, // Refresh every minute
  })

  useEffect(() => {
    if (stats) {
      setInboxStats(stats)
    }
  }, [stats, setInboxStats])

  // Fetch emails
  const { data: emailsData, isLoading: emailsLoading } = useQuery({
    queryKey: ['emails', activeCategory, searchQuery],
    queryFn: async () => {
      const response = await emailsApi.list({
        category: activeCategory !== 'all' ? activeCategory : undefined,
        search: searchQuery || undefined,
        page_size: 50,
      })
      return response.data
    },
  })

  useEffect(() => {
    if (emailsData?.emails) {
      setEmails(emailsData.emails)
    }
  }, [emailsData, setEmails])

  // Fetch pending actions
  const { data: pendingActions } = useQuery({
    queryKey: ['pending-actions'],
    queryFn: async () => {
      const response = await actionsApi.getPending()
      return response.data
    },
    refetchInterval: 30000,
  })

  return (
    <div className="h-full flex flex-col gap-6">
      {/* Stats Overview */}
      <InboxStats stats={stats} />

      {/* Pending Actions Banner */}
      {pendingActions?.actions?.length > 0 && (
        <PendingActions actions={pendingActions.actions} />
      )}

      {/* Category Tabs */}
      <CategoryTabs 
        activeCategory={activeCategory} 
        onCategoryChange={setActiveCategory}
        categoryCounts={stats?.category_counts}
      />

      {/* Email List & Detail */}
      <div className="flex-1 grid grid-cols-1 lg:grid-cols-2 gap-6 min-h-0">
        {/* Email List */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          className="glass-card overflow-hidden flex flex-col"
        >
          {emailsLoading ? (
            <div className="flex-1 flex items-center justify-center">
              <Loader2 className="w-8 h-8 animate-spin text-primary-400" />
            </div>
          ) : (
            <EmailList 
              emails={emails} 
              selectedId={selectedEmail?.id}
              onSelect={setSelectedEmail}
            />
          )}
        </motion.div>

        {/* Email Detail */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          className="glass-card overflow-hidden flex flex-col"
        >
          {selectedEmail ? (
            <EmailDetail email={selectedEmail} />
          ) : (
            <div className="flex-1 flex items-center justify-center text-surface-500">
              <p>Select an email to view details</p>
            </div>
          )}
        </motion.div>
      </div>
    </div>
  )
}

