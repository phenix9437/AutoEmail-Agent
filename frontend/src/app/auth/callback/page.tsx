'use client'

import { useEffect, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { Loader2, CheckCircle, XCircle } from 'lucide-react'
import { authApi } from '@/lib/api'
import { useAuthStore } from '@/stores/authStore'

export default function AuthCallbackPage() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading')
  const [error, setError] = useState<string | null>(null)
  const login = useAuthStore((state) => state.login)

  useEffect(() => {
    const handleCallback = async () => {
      const code = searchParams.get('code')
      const state = searchParams.get('state')
      const errorParam = searchParams.get('error')

      if (errorParam) {
        setStatus('error')
        setError('Authorization was denied')
        return
      }

      if (!code) {
        setStatus('error')
        setError('No authorization code received')
        return
      }

      try {
        const response = await authApi.callback(code, state || undefined)
        const { access_token, user } = response.data
        
        login(user, access_token)
        setStatus('success')
        
        // Redirect to dashboard after short delay
        setTimeout(() => {
          router.push('/dashboard')
        }, 1500)
      } catch (err: any) {
        console.error('Auth callback error:', err)
        setStatus('error')
        setError(err.response?.data?.detail || 'Authentication failed')
      }
    }

    handleCallback()
  }, [searchParams, login, router])

  return (
    <main className="min-h-screen bg-surface-950 flex items-center justify-center p-6">
      <div className="glass-card p-8 text-center max-w-md w-full">
        {status === 'loading' && (
          <>
            <Loader2 className="w-12 h-12 animate-spin text-primary-400 mx-auto mb-4" />
            <h2 className="text-xl font-semibold text-surface-100 mb-2">
              Completing sign in...
            </h2>
            <p className="text-surface-400">
              Please wait while we set up your account
            </p>
          </>
        )}

        {status === 'success' && (
          <>
            <CheckCircle className="w-12 h-12 text-green-400 mx-auto mb-4" />
            <h2 className="text-xl font-semibold text-surface-100 mb-2">
              Successfully signed in!
            </h2>
            <p className="text-surface-400">
              Redirecting to your dashboard...
            </p>
          </>
        )}

        {status === 'error' && (
          <>
            <XCircle className="w-12 h-12 text-red-400 mx-auto mb-4" />
            <h2 className="text-xl font-semibold text-surface-100 mb-2">
              Authentication failed
            </h2>
            <p className="text-surface-400 mb-4">{error}</p>
            <button
              onClick={() => router.push('/login')}
              className="btn-primary"
            >
              Try Again
            </button>
          </>
        )}
      </div>
    </main>
  )
}

