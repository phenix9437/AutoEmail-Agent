import { create } from 'zustand'
import { Email, InboxStats, EmailCategory } from '@/types'

interface EmailState {
  emails: Email[]
  selectedEmail: Email | null
  inboxStats: InboxStats | null
  activeCategory: EmailCategory | 'all'
  isLoading: boolean
  searchQuery: string
  
  setEmails: (emails: Email[]) => void
  addEmails: (emails: Email[]) => void
  updateEmail: (emailId: number, updates: Partial<Email>) => void
  setSelectedEmail: (email: Email | null) => void
  setInboxStats: (stats: InboxStats | null) => void
  setActiveCategory: (category: EmailCategory | 'all') => void
  setLoading: (loading: boolean) => void
  setSearchQuery: (query: string) => void
}

export const useEmailStore = create<EmailState>((set, get) => ({
  emails: [],
  selectedEmail: null,
  inboxStats: null,
  activeCategory: 'all',
  isLoading: false,
  searchQuery: '',
  
  setEmails: (emails) => set({ emails }),
  
  addEmails: (newEmails) => set((state) => ({
    emails: [...state.emails, ...newEmails.filter(
      (e) => !state.emails.some((existing) => existing.id === e.id)
    )]
  })),
  
  updateEmail: (emailId, updates) => set((state) => ({
    emails: state.emails.map((e) =>
      e.id === emailId ? { ...e, ...updates } : e
    ),
    selectedEmail: state.selectedEmail?.id === emailId
      ? { ...state.selectedEmail, ...updates }
      : state.selectedEmail
  })),
  
  setSelectedEmail: (email) => set({ selectedEmail: email }),
  setInboxStats: (stats) => set({ inboxStats: stats }),
  setActiveCategory: (category) => set({ activeCategory: category }),
  setLoading: (isLoading) => set({ isLoading }),
  setSearchQuery: (query) => set({ searchQuery: query }),
}))

