'use client'

import { useEffect, useState } from 'react'
import { useSearchParams } from 'next/navigation'

export default function CallbackPage() {
  const searchParams = useSearchParams()
  const [status, setStatus] = useState('processing')
  const [message, setMessage] = useState('Connecting to YouTube...')

  useEffect(() => {
    const code = searchParams.get('code')
    if (!code) {
      setStatus('error')
      setMessage('No authorization code received')
      return
    }

    // Exchange code for tokens
    fetch(`/api/backend/youtube/callback?code=${encodeURIComponent(code)}`, {
      method: 'POST',
    })
      .then(res => {
        if (res.ok) {
          setStatus('success')
          setMessage('YouTube connected! Redirecting...')
          setTimeout(() => window.location.href = '/', 2000)
        } else {
          setStatus('error')
          setMessage('Failed to connect YouTube. Please try again.')
        }
      })
      .catch(() => {
        setStatus('error')
        setMessage('Connection error. Please try again.')
      })
  }, [searchParams])

  return (
    <div className="min-h-screen bg-[#08090d] flex items-center justify-center">
      <div className="text-center">
        {status === 'processing' && (
          <>
            <div className="w-16 h-16 mx-auto mb-4 border-4 border-cyan-500/30 border-t-cyan-500 rounded-full animate-spin" />
            <p className="text-white/60 text-lg">{message}</p>
          </>
        )}
        {status === 'success' && (
          <>
            <div className="w-16 h-16 mx-auto mb-4 bg-emerald-500/20 rounded-full flex items-center justify-center">
              <svg className="w-8 h-8 text-emerald-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
            </div>
            <p className="text-emerald-400 text-lg font-semibold">{message}</p>
          </>
        )}
        {status === 'error' && (
          <>
            <div className="w-16 h-16 mx-auto mb-4 bg-red-500/20 rounded-full flex items-center justify-center">
              <svg className="w-8 h-8 text-red-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </div>
            <p className="text-red-400 text-lg">{message}</p>
            <button onClick={() => window.location.href = '/'} className="mt-4 px-4 py-2 bg-white/10 text-white rounded-lg hover:bg-white/20">
              Back to Dashboard
            </button>
          </>
        )}
      </div>
    </div>
  )
}
