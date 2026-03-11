'use client'

import { useState, useEffect } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { motion, AnimatePresence } from 'framer-motion'
import { Button } from '@/components/ui/button'
import StarfieldBackground from '@/components/StarfieldBackground'
import {
  Sparkles, Mic, Film, Wand2, CheckCircle2,
  Loader2, XCircle, AlertCircle, Home, ArrowRight,
  Zap, LayoutGrid, Settings, RefreshCw
} from 'lucide-react'

const STEPS = [
  { id: 'script', name: 'Script Generation', desc: 'Gemini AI writing Hindi script', icon: Sparkles, duration: '~5s' },
  { id: 'voiceover', name: 'Voice Synthesis', desc: 'ElevenLabs generating voiceover', icon: Mic, duration: '~10s' },
  { id: 'video_clips', name: 'Video Generation', desc: 'Luma AI creating cinematic clips', icon: Film, duration: '~3-5min' },
  { id: 'assembly', name: 'Final Assembly', desc: 'MoviePy compositing final render', icon: Wand2, duration: '~30s' }
]

const STEP_ORDER = ['script', 'voiceover', 'video_clips', 'assembly']

export default function TrackVideo() {
  const params = useParams()
  const router = useRouter()
  const [video, setVideo] = useState(null)
  const [currentStep, setCurrentStep] = useState('script')
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!params.id) return

    const pollVideo = async () => {
      try {
        const response = await fetch(`/api/backend/videos/${params.id}`)
        if (!response.ok) throw new Error('Failed to fetch video')

        const data = await response.json()
        setVideo(data)

        if (data.status === 'completed') {
          setCurrentStep('done')
          setProgress(100)
          setError(null)
        } else if (data.status === 'failed') {
          // Extract the actual error (not step: prefix)
          const errorText = data.error || 'Generation failed'
          if (errorText.startsWith('step:')) {
            setError('Generation failed unexpectedly')
          } else {
            setError(errorText)
          }
          // Try to detect which step failed from error
          const stepMatch = errorText.match(/^\[(\w+)\]/)
          if (stepMatch) {
            setCurrentStep(stepMatch[1])
          }
          setProgress(0)
        } else if (data.status === 'processing') {
          // Parse real step from error field (format: "step:stepname")
          const errorField = data.error || ''
          if (errorField.startsWith('step:')) {
            const stepName = errorField.replace('step:', '')
            setCurrentStep(stepName)
            
            // Calculate progress based on actual step
            const stepIdx = STEP_ORDER.indexOf(stepName)
            if (stepIdx >= 0) {
              // Each step = 25% progress roughly
              const baseProgress = (stepIdx / STEP_ORDER.length) * 100
              // Add some within-step progress based on time
              const elapsed = Date.now() - new Date(data.updated_at || data.created_at).getTime()
              const withinStepProgress = Math.min(20, (elapsed / 60000) * 20) // 20% max within a step
              setProgress(Math.min(95, baseProgress + withinStepProgress))
            }
          } else {
            // Fallback: time-based estimation
            const elapsed = Date.now() - new Date(data.created_at).getTime()
            const estimatedTotal = 8 * 60 * 1000
            setProgress(Math.min(95, (elapsed / estimatedTotal) * 100))
          }
        }
      } catch (err) {
        console.error('Poll error:', err)
      }
    }

    pollVideo()
    const interval = setInterval(pollVideo, 3000)
    return () => clearInterval(interval)
  }, [params.id])

  const getStepStatus = (stepId) => {
    if (video?.status === 'completed') return 'completed'
    if (video?.status === 'failed') {
      const stepIdx = STEP_ORDER.indexOf(stepId)
      const currentIdx = STEP_ORDER.indexOf(currentStep)
      if (stepIdx < currentIdx) return 'completed'
      if (stepIdx === currentIdx) return 'error'
      return 'pending'
    }
    
    const stepIdx = STEP_ORDER.indexOf(stepId)
    const currentIdx = STEP_ORDER.indexOf(currentStep)
    
    if (stepIdx < currentIdx) return 'completed'
    if (stepIdx === currentIdx) return 'active'
    return 'pending'
  }

  return (
    <div className="min-h-screen relative overflow-hidden">
      <StarfieldBackground />

      <div className="relative z-10 min-h-screen flex flex-col">
        {/* Nav Bar */}
        <nav className="border-b border-white/5 bg-black/20 backdrop-blur-md">
          <div className="container mx-auto px-6 py-4 flex items-center justify-between">
            <div className="flex items-center gap-3 cursor-pointer" onClick={() => router.push('/')}>
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-cyan-500 to-violet-600 flex items-center justify-center">
                <Zap className="w-4 h-4 text-white" />
              </div>
              <span className="text-lg font-bold tracking-tight">
                <span className="text-cyan-400">Solo</span>
                <span className="text-white">Agent</span>
              </span>
            </div>
            <div className="flex items-center gap-3">
              <Button
                variant="ghost"
                onClick={() => router.push('/gallery')}
                className="text-zinc-400 hover:text-cyan-400 hover:bg-cyan-400/5"
              >
                <LayoutGrid className="w-4 h-4 mr-2" />
                Gallery
              </Button>
              <Button
                variant="ghost"
                onClick={() => router.push('/settings')}
                className="text-zinc-400 hover:text-violet-400 hover:bg-violet-400/5"
              >
                <Settings className="w-4 h-4 mr-2" />
                Settings
              </Button>
            </div>
          </div>
        </nav>

        {/* Main Content */}
        <div className="flex-1 flex items-center justify-center px-6 py-12">
          <div className="w-full max-w-2xl">
            {/* Title */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="text-center mb-10"
            >
              <h1 className="text-3xl font-black text-white mb-3">
                {video?.status === 'completed' ? (
                  <span className="text-green-400">Generation Complete!</span>
                ) : video?.status === 'failed' ? (
                  <span className="text-red-400">Generation Failed</span>
                ) : (
                  <span>Generating Your <span className="text-cyan-400">Short</span></span>
                )}
              </h1>
              <p className="text-zinc-500 text-sm max-w-md mx-auto line-clamp-2">
                {video?.topic || 'Loading...'}
              </p>
            </motion.div>

            {/* Progress Bar */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.2 }}
              className="mb-10"
            >
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs text-zinc-500">Progress</span>
                <span className="text-xs font-mono text-cyan-400">{Math.round(progress)}%</span>
              </div>
              <div className="h-1.5 bg-white/5 rounded-full overflow-hidden">
                <motion.div
                  className="h-full rounded-full bg-gradient-to-r from-cyan-500 to-violet-500"
                  initial={{ width: 0 }}
                  animate={{ width: `${progress}%` }}
                  transition={{ duration: 0.5, ease: 'easeOut' }}
                  style={{ boxShadow: '0 0 10px rgba(0, 217, 255, 0.5)' }}
                />
              </div>
            </motion.div>

            {/* Animated Stepper */}
            <div className="space-y-3 mb-10">
              {STEPS.map((step, idx) => {
                const status = getStepStatus(step.id)
                const StepIcon = step.icon
                const isActive = status === 'active'
                const isCompleted = status === 'completed'
                const isError = status === 'error'

                return (
                  <motion.div
                    key={step.id}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 0.3 + idx * 0.1 }}
                  >
                    <div
                      className={`relative flex items-center gap-4 p-4 rounded-xl transition-all duration-500
                        ${isActive ? 'glass-card glow-cyan border-cyan-400/30' : ''}
                        ${isCompleted ? 'glass-card glow-green border-green-400/20' : ''}
                        ${isError ? 'glass-card border-red-400/20' : ''}
                        ${status === 'pending' ? 'bg-white/[0.02] border border-white/5' : ''}
                      `}
                    >
                      {/* Icon */}
                      <div className={`relative w-10 h-10 rounded-xl flex items-center justify-center shrink-0
                        ${isActive ? 'bg-cyan-400/10 border border-cyan-400/30' : ''}
                        ${isCompleted ? 'bg-green-400/10 border border-green-400/30' : ''}
                        ${isError ? 'bg-red-400/10 border border-red-400/30' : ''}
                        ${status === 'pending' ? 'bg-white/5 border border-white/10' : ''}
                      `}>
                        {isCompleted ? (
                          <CheckCircle2 className="w-5 h-5 text-green-400" />
                        ) : isActive ? (
                          <motion.div
                            animate={{ scale: [1, 1.2, 1] }}
                            transition={{ duration: 1.5, repeat: Infinity, ease: 'easeInOut' }}
                          >
                            <StepIcon className="w-5 h-5 text-cyan-400" />
                          </motion.div>
                        ) : isError ? (
                          <XCircle className="w-5 h-5 text-red-400" />
                        ) : (
                          <StepIcon className="w-5 h-5 text-zinc-600" />
                        )}

                        {/* Pulse ring for active */}
                        {isActive && (
                          <motion.div
                            className="absolute inset-0 rounded-xl border-2 border-cyan-400/40"
                            animate={{ scale: [1, 1.3, 1], opacity: [0.5, 0, 0.5] }}
                            transition={{ duration: 2, repeat: Infinity }}
                          />
                        )}
                      </div>

                      {/* Content */}
                      <div className="flex-1 min-w-0">
                        <div className={`font-semibold text-sm
                          ${isActive ? 'text-cyan-400' : ''}
                          ${isCompleted ? 'text-green-400' : ''}
                          ${isError ? 'text-red-400' : ''}
                          ${status === 'pending' ? 'text-zinc-500' : ''}
                        `}>
                          {step.name}
                        </div>
                        <div className="text-xs text-zinc-500">{step.desc}</div>
                      </div>

                      {/* Duration / Status */}
                      <div className="shrink-0">
                        {isActive && (
                          <div className="flex items-center gap-1.5">
                            <Loader2 className="w-3.5 h-3.5 text-cyan-400 animate-spin" />
                            <span className="text-xs text-cyan-400">{step.duration}</span>
                          </div>
                        )}
                        {isCompleted && (
                          <span className="text-xs text-green-400">Done</span>
                        )}
                        {isError && (
                          <span className="text-xs text-red-400">Error</span>
                        )}
                        {status === 'pending' && (
                          <span className="text-xs text-zinc-600">{step.duration}</span>
                        )}
                      </div>
                    </div>
                  </motion.div>
                )
              })}
            </div>

            {/* Error Details */}
            <AnimatePresence>
              {error && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: 10 }}
                  className="glass-card rounded-xl p-5 border-red-400/20 mb-6"
                >
                  <div className="flex items-start gap-3">
                    <AlertCircle className="w-5 h-5 text-red-400 shrink-0 mt-0.5" />
                    <div className="flex-1">
                      <div className="font-semibold text-red-400 text-sm mb-1">Pipeline Error</div>
                      <div className="text-xs text-red-300/70 break-words">{error}</div>
                    </div>
                  </div>
                  <Button
                    size="sm"
                    onClick={() => router.push('/')}
                    className="mt-4 w-full h-9 bg-red-500/10 text-red-400 border border-red-500/20 hover:bg-red-500/20 text-xs"
                  >
                    <RefreshCw className="w-3 h-3 mr-1.5" />
                    Try Again with New Topic
                  </Button>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Success Actions */}
            <AnimatePresence>
              {video?.status === 'completed' && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="glass-card rounded-xl p-6 glow-green border-green-400/20 text-center"
                >
                  <CheckCircle2 className="w-12 h-12 text-green-400 mx-auto mb-3" />
                  <h3 className="text-lg font-bold text-white mb-1">Your Short is Ready!</h3>
                  <p className="text-sm text-zinc-500 mb-5">Head to the gallery to preview and publish.</p>
                  <Button
                    onClick={() => router.push('/gallery')}
                    className="w-full h-11 bg-gradient-to-r from-green-600 to-cyan-600 hover:from-green-500 hover:to-cyan-500 text-white font-semibold rounded-xl"
                  >
                    <LayoutGrid className="w-4 h-4 mr-2" />
                    View in Gallery
                    <ArrowRight className="w-4 h-4 ml-2" />
                  </Button>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </div>
      </div>
    </div>
  )
}
