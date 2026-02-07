'use client'

import { useState } from 'react'
import { Search, RefreshCw, Bell, User, LogOut, Settings, ChevronDown } from 'lucide-react'
import { useAuthStore } from '@/stores/authStore'
import { useEmailStore } from '@/stores/emailStore'
import { inboxApi } from '@/lib/api'
import toast from 'react-hot-toast'
import { cn } from '@/lib/utils'

export function Header() {
  const [isRefreshing, setIsRefreshing] = useState(false)
  const [showUserMenu, setShowUserMenu] = useState(false)
  const { user, logout } = useAuthStore()
  const { searchQuery, setSearchQuery } = useEmailStore()

  const handleSync = async () => {
    setIsRefreshing(true)
    try {
      await inboxApi.sync()
      toast.success('Inbox synced successfully')
    } catch (error) {
      toast.error('Failed to sync inbox')
    } finally {
      setIsRefreshing(false)
    }
  }

  const handleLogout = () => {
    logout()
    window.location.href = '/login'
  }

  return (
    <header className="h-16 border-b border-surface-800 bg-surface-900/50 backdrop-blur-xl px-6 flex items-center justify-between sticky top-0 z-40">
      {/* Search */}
      <div className="flex-1 max-w-xl">
        <div className="relative">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-surface-500" />
          <input
            type="text"
            placeholder="Search emails..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-12 pr-4 py-2.5 bg-surface-800/50 border border-surface-700 rounded-xl text-surface-100 placeholder-surface-500 focus:outline-none focus:ring-2 focus:ring-primary-500/50 focus:border-primary-500 transition-all"
          />
        </div>
      </div>

      {/* Actions */}
      <div className="flex items-center gap-3">
        {/* Sync Button */}
        <button
          onClick={handleSync}
          disabled={isRefreshing}
          className="p-2.5 rounded-xl text-surface-400 hover:text-surface-200 hover:bg-surface-800 transition-all disabled:opacity-50"
          title="Sync inbox"
        >
          <RefreshCw className={cn('w-5 h-5', isRefreshing && 'animate-spin')} />
        </button>

        {/* Notifications */}
        <button 
          className="p-2.5 rounded-xl text-surface-400 hover:text-surface-200 hover:bg-surface-800 transition-all relative"
          title="Notifications"
        >
          <Bell className="w-5 h-5" />
          <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-accent-500 rounded-full" />
        </button>

        {/* User Menu */}
        <div className="relative">
          <button
            onClick={() => setShowUserMenu(!showUserMenu)}
            className="flex items-center gap-2 p-1.5 pr-3 rounded-xl hover:bg-surface-800 transition-all"
          >
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center text-white font-semibold text-sm">
              {user?.name?.charAt(0) || user?.email?.charAt(0) || 'U'}
            </div>
            <ChevronDown className="w-4 h-4 text-surface-400" />
          </button>

          {showUserMenu && (
            <>
              <div 
                className="fixed inset-0 z-40"
                onClick={() => setShowUserMenu(false)}
              />
              <div className="absolute right-0 top-full mt-2 w-56 glass-card py-2 z-50 animate-scale-in">
                <div className="px-4 py-2 border-b border-surface-700">
                  <p className="text-sm font-medium text-surface-200">{user?.name || 'User'}</p>
                  <p className="text-xs text-surface-500">{user?.email}</p>
                </div>
                
                <div className="py-1">
                  <button className="w-full flex items-center gap-3 px-4 py-2 text-surface-300 hover:text-surface-100 hover:bg-surface-800/50 transition-colors">
                    <User className="w-4 h-4" />
                    <span>Profile</span>
                  </button>
                  <button className="w-full flex items-center gap-3 px-4 py-2 text-surface-300 hover:text-surface-100 hover:bg-surface-800/50 transition-colors">
                    <Settings className="w-4 h-4" />
                    <span>Settings</span>
                  </button>
                </div>
                
                <div className="border-t border-surface-700 pt-1">
                  <button 
                    onClick={handleLogout}
                    className="w-full flex items-center gap-3 px-4 py-2 text-red-400 hover:text-red-300 hover:bg-surface-800/50 transition-colors"
                  >
                    <LogOut className="w-4 h-4" />
                    <span>Sign out</span>
                  </button>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </header>
  )
}

