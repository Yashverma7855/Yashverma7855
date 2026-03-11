'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { CheckCircle2, XCircle, Home, Youtube, RefreshCw } from 'lucide-react'

export default function Settings() {
  const router = useRouter()
  const [youtubeConnected, setYoutubeConnected] = useState(false)
  const [loading, setLoading] = useState(false)

  const handleYouTubeConnect = () => {
    // Redirect to YouTube OAuth using environment variable
    const backendUrl = process.env.NEXT_PUBLIC_FASTAPI_URL
    
    if (!backendUrl) {
      alert('Backend URL not configured. Cannot connect to YouTube.')
      return
    }
    
    window.location.href = `${backendUrl}/auth/google`
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-zinc-900 via-zinc-800 to-zinc-900">
      <div className="container mx-auto px-4 py-12">
        <div className="max-w-4xl mx-auto">
          {/* Header */}
          <div className="mb-8">
            <Button
              variant="ghost"
              onClick={() => router.push('/')}
              className="text-zinc-400 hover:text-white mb-4"
            >
              <Home className="w-4 h-4 mr-2" />
              Back to Dashboard
            </Button>
            <h1 className="text-4xl font-bold text-white mb-2">
              Settings
            </h1>
            <p className="text-zinc-400">
              Manage your integrations and configurations
            </p>
          </div>

          <div className="space-y-6">
            {/* YouTube Connection */}
            <Card className="bg-zinc-800/50 border-zinc-700">
              <CardHeader>
                <CardTitle className="text-white flex items-center gap-2">
                  <Youtube className="w-6 h-6 text-red-500" />
                  YouTube Connection
                </CardTitle>
                <CardDescription className="text-zinc-400">
                  Connect your YouTube account to enable automatic video uploads
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="font-medium text-white mb-1">Status</div>
                    <div className="flex items-center gap-2">
                      {youtubeConnected ? (
                        <>
                          <CheckCircle2 className="w-4 h-4 text-green-500" />
                          <span className="text-green-500">Connected</span>
                        </>
                      ) : (
                        <>
                          <XCircle className="w-4 h-4 text-zinc-500" />
                          <span className="text-zinc-500">Not Connected</span>
                        </>
                      )}
                    </div>
                  </div>
                  <Button
                    onClick={handleYouTubeConnect}
                    disabled={loading}
                    className="bg-red-600 hover:bg-red-700 text-white"
                  >
                    {youtubeConnected ? 'Reconnect' : 'Connect YouTube'}
                  </Button>
                </div>

                {youtubeConnected && (
                  <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-4">
                    <div className="text-sm text-green-400">
                      ✓ Your YouTube account is connected and ready for uploads
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* AI Services Status */}
            <Card className="bg-zinc-800/50 border-zinc-700">
              <CardHeader>
                <CardTitle className="text-white">AI Services Status</CardTitle>
                <CardDescription className="text-zinc-400">
                  All integrated AI services and their current status
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {[
                    { name: 'Gemini 3.1 Flash Lite', status: 'active', description: 'Hindi script generation' },
                    { name: 'ElevenLabs', status: 'active', description: 'Hindi voiceover synthesis' },
                    { name: 'fal.ai Luma Ray 2', status: 'active', description: 'Video clip generation' },
                    { name: 'MoviePy', status: 'active', description: 'Video assembly' },
                    { name: 'Supabase', status: 'active', description: 'Database storage' },
                    { name: 'YouTube API', status: youtubeConnected ? 'active' : 'inactive', description: 'Video uploads' }
                  ].map((service) => (
                    <div key={service.name} className="flex items-center justify-between p-3 bg-zinc-900/50 rounded-lg">
                      <div>
                        <div className="font-medium text-white">{service.name}</div>
                        <div className="text-sm text-zinc-400">{service.description}</div>
                      </div>
                      <Badge
                        variant="outline"
                        className={service.status === 'active' ? 'bg-green-500/10 text-green-500 border-green-500/30' : 'bg-zinc-500/10 text-zinc-500 border-zinc-500/30'}
                      >
                        {service.status}
                      </Badge>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* System Info */}
            <Card className="bg-zinc-800/50 border-zinc-700">
              <CardHeader>
                <CardTitle className="text-white">System Information</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-zinc-400">Backend API</span>
                    <span className="text-white font-mono">{process.env.NEXT_PUBLIC_FASTAPI_URL || 'Not configured'}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-zinc-400">Frontend</span>
                    <span className="text-white">{typeof window !== 'undefined' ? window.location.origin : 'Loading...'}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-zinc-400">Database</span>
                    <span className="text-white">Supabase (PostgreSQL)</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-zinc-400">Video Storage</span>
                    <span className="text-white font-mono">/app/backend/temp/</span>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}
