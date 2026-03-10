'use client'

import { useState, useEffect } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { CheckCircle2, Loader2, XCircle, AlertCircle, Home, RefreshCw } from 'lucide-react'

const STEPS = [
  { id: 1, name: 'Script Generation', key: 'script', duration: '~5s' },
  { id: 2, name: 'Voiceover', key: 'voiceover', duration: '~10s' },
  { id: 3, name: 'Video Clips', key: 'videos', duration: '~8min' },
  { id: 4, name: 'Final Assembly', key: 'assembly', duration: '~30s' }
]

export default function TrackVideo() {
  const params = useParams()
  const router = useRouter()
  const [video, setVideo] = useState(null)
  const [currentStep, setCurrentStep] = useState(0)
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!params.id) return

    const pollVideo = async () => {
      try {
        const response = await fetch(`http://localhost:8001/api/videos/${params.id}`)
        if (!response.ok) throw new Error('Failed to fetch video')
        
        const data = await response.json()
        setVideo(data)

        // Determine current step based on status
        if (data.status === 'completed') {
          setCurrentStep(4)
          setProgress(100)
        } else if (data.status === 'failed') {
          setError(data.error)
          setProgress(0)
        } else if (data.status === 'processing') {
          // Estimate progress based on time
          const elapsed = Date.now() - new Date(data.created_at).getTime()
          const estimatedTotal = 10 * 60 * 1000 // 10 minutes
          const calculatedProgress = Math.min(95, (elapsed / estimatedTotal) * 100)
          setProgress(calculatedProgress)
          
          // Estimate current step
          if (calculatedProgress < 5) setCurrentStep(1)
          else if (calculatedProgress < 10) setCurrentStep(2)
          else if (calculatedProgress < 90) setCurrentStep(3)
          else setCurrentStep(4)
        }
      } catch (err) {
        console.error('Poll error:', err)
      }
    }

    pollVideo()
    const interval = setInterval(pollVideo, 3000) // Poll every 3 seconds

    return () => clearInterval(interval)
  }, [params.id])

  const getStepStatus = (stepId) => {
    if (error) return stepId <= currentStep ? 'error' : 'pending'
    if (stepId < currentStep) return 'completed'
    if (stepId === currentStep) return 'active'
    return 'pending'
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
            <h1 className="text-3xl font-bold text-white mb-2">
              Video Generation in Progress
            </h1>
            <p className="text-zinc-400">
              {video?.topic || 'Loading...'}
            </p>
          </div>

          {/* Progress Card */}
          <Card className="bg-zinc-800/50 border-zinc-700 mb-8">
            <CardHeader>
              <CardTitle className="text-white flex items-center justify-between">
                <span>Generation Progress</span>
                {video?.status === 'completed' && (
                  <CheckCircle2 className="w-6 h-6 text-green-500" />
                )}
                {video?.status === 'failed' && (
                  <XCircle className="w-6 h-6 text-red-500" />
                )}
                {video?.status === 'processing' && (
                  <Loader2 className="w-6 h-6 text-blue-500 animate-spin" />
                )}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <Progress value={progress} className="mb-6" />
              <div className="text-center text-zinc-400 mb-6">
                {Math.round(progress)}% Complete
              </div>

              {/* Steps */}
              <div className="space-y-4">
                {STEPS.map((step) => {
                  const status = getStepStatus(step.id)
                  return (
                    <div
                      key={step.id}
                      className={`flex items-center gap-4 p-4 rounded-lg transition-colors ${
                        status === 'active'
                          ? 'bg-blue-500/10 border-2 border-blue-500'
                          : status === 'completed'
                          ? 'bg-green-500/10 border border-green-500/30'
                          : status === 'error'
                          ? 'bg-red-500/10 border border-red-500/30'
                          : 'bg-zinc-900/50 border border-zinc-700'
                      }`}
                    >
                      <div className="flex-shrink-0">
                        {status === 'completed' && (
                          <CheckCircle2 className="w-6 h-6 text-green-500" />
                        )}
                        {status === 'active' && (
                          <Loader2 className="w-6 h-6 text-blue-500 animate-spin" />
                        )}
                        {status === 'error' && (
                          <XCircle className="w-6 h-6 text-red-500" />
                        )}
                        {status === 'pending' && (
                          <div className="w-6 h-6 rounded-full border-2 border-zinc-600" />
                        )}
                      </div>
                      <div className="flex-1">
                        <div className="font-medium text-white">{step.name}</div>
                        <div className="text-sm text-zinc-400">{step.duration}</div>
                      </div>
                    </div>
                  )
                })}
              </div>

              {/* Error Display */}
              {error && (
                <div className="mt-6 p-4 bg-red-500/10 border border-red-500/30 rounded-lg">
                  <div className="flex items-start gap-3">
                    <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
                    <div className="flex-1">
                      <div className="font-medium text-red-400 mb-1">Generation Failed</div>
                      <div className="text-sm text-red-300">{error}</div>
                    </div>
                  </div>
                  <Button
                    variant="outline"
                    className="mt-4 border-red-500 text-red-400 hover:bg-red-500/10"
                    onClick={() => window.location.reload()}
                  >
                    <RefreshCw className="w-4 h-4 mr-2" />
                    Retry Generation
                  </Button>
                </div>
              )}

              {/* Success */}
              {video?.status === 'completed' && (
                <div className="mt-6">
                  <Button
                    onClick={() => router.push('/gallery')}
                    className="w-full bg-green-600 hover:bg-green-700 text-white"
                  >
                    View in Gallery
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
