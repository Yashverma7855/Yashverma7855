'use client'

import { useState, useEffect, useRef } from 'react'
import { useRouter } from 'next/navigation'
import { motion, AnimatePresence } from 'framer-motion'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import StarfieldBackground from '@/components/StarfieldBackground'
import {
  Play, Pause, Calendar, TrendingUp, DollarSign, Youtube, Home,
  RefreshCw, Film, Zap, LayoutGrid, Settings, XCircle,
  ExternalLink, AlertTriangle, Clock, CheckCircle2
} from 'lucide-react'

function TiltCard({ children, className = '' }) {
  const cardRef = useRef(null)
  const [transform, setTransform] = useState('')

  const handleMouseMove = (e) => {
    if (!cardRef.current) return
    const rect = cardRef.current.getBoundingClientRect()
    const x = e.clientX - rect.left
    const y = e.clientY - rect.top
    const centerX = rect.width / 2
    const centerY = rect.height / 2
    const rotateX = (y - centerY) / centerY * -8
    const rotateY = (x - centerX) / centerX * 8
    setTransform(`perspective(1000px) rotateX(${rotateX}deg) rotateY(${rotateY}deg) scale3d(1.02, 1.02, 1.02)`)
  }

  const handleMouseLeave = () => {
    setTransform('perspective(1000px) rotateX(0deg) rotateY(0deg) scale3d(1, 1, 1)')
  }

  return (
    <div
      ref={cardRef}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      className={`transition-transform duration-200 ease-out ${className}`}
      style={{ transform, transformStyle: 'preserve-3d' }}
    >
      {children}
    </div>
  )
}

function VideoPreviewPlayer({ videoUrl, status }) {
  const videoRef = useRef(null)
  const [playing, setPlaying] = useState(false)
  const [hasError, setHasError] = useState(false)

  const togglePlay = () => {
    if (!videoRef.current || hasError) return
    if (playing) {
      videoRef.current.pause()
    } else {
      videoRef.current.play().catch(() => setHasError(true))
    }
    setPlaying(!playing)
  }

  if (status !== 'completed' || !videoUrl) {
    return (
      <div className="aspect-[9/16] max-h-[200px] bg-black/40 rounded-xl flex items-center justify-center border border-white/5">
        <div className="text-center">
          {status === 'processing' ? (
            <>
              <div className="w-10 h-10 rounded-full border-2 border-cyan-400 border-t-transparent animate-spin mx-auto mb-2" />
              <span className="text-xs text-zinc-500">Generating...</span>
            </>
          ) : status === 'failed' ? (
            <>
              <XCircle className="w-8 h-8 text-red-500/50 mx-auto mb-2" />
              <span className="text-xs text-red-400/70">Failed</span>
            </>
          ) : (
            <>
              <Film className="w-8 h-8 text-zinc-700 mx-auto mb-2" />
              <span className="text-xs text-zinc-600">No Preview</span>
            </>
          )}
        </div>
      </div>
    )
  }

  return (
    <div
      className="aspect-[9/16] max-h-[200px] bg-black rounded-xl overflow-hidden relative cursor-pointer group border border-white/5"
      onClick={togglePlay}
    >
      <video
        ref={videoRef}
        src={videoUrl}
        className="w-full h-full object-cover"
        loop
        muted
        playsInline
        onError={() => setHasError(true)}
      />
      {hasError ? (
        <div className="absolute inset-0 flex items-center justify-center bg-black/80">
          <div className="text-center">
            <AlertTriangle className="w-6 h-6 text-yellow-500 mx-auto mb-1" />
            <span className="text-xs text-zinc-400">Preview unavailable</span>
          </div>
        </div>
      ) : (
        <div className={`absolute inset-0 flex items-center justify-center bg-black/30 transition-opacity ${playing ? 'opacity-0 group-hover:opacity-100' : 'opacity-100'}`}>
          <div className="w-10 h-10 rounded-full bg-white/10 backdrop-blur-sm flex items-center justify-center border border-white/20">
            {playing ? (
              <Pause className="w-4 h-4 text-white" />
            ) : (
              <Play className="w-4 h-4 text-white ml-0.5" />
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default function Gallery() {
  const router = useRouter()
  const [videos, setVideos] = useState([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)

  useEffect(() => {
    fetchVideos()
  }, [])

  const fetchVideos = async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true)
    try {
      const response = await fetch('/api/videos')
      if (!response.ok) throw new Error('Failed to fetch videos')
      const data = await response.json()
      setVideos(data)
    } catch (err) {
      console.error('Error fetching videos:', err)
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  const getStatusConfig = (status) => {
    switch (status) {
      case 'completed': return { color: 'text-green-400', bg: 'bg-green-400/10', border: 'border-green-400/20', glow: 'glow-green', icon: CheckCircle2, label: 'Completed' }
      case 'processing': return { color: 'text-cyan-400', bg: 'bg-cyan-400/10', border: 'border-cyan-400/20', glow: 'glow-cyan', icon: Clock, label: 'Processing' }
      case 'failed': return { color: 'text-red-400', bg: 'bg-red-400/10', border: 'border-red-400/20', glow: '', icon: XCircle, label: 'Failed' }
      default: return { color: 'text-zinc-400', bg: 'bg-zinc-400/10', border: 'border-zinc-400/20', glow: '', icon: Clock, label: status }
    }
  }

  const completedCount = videos.filter(v => v.status === 'completed').length

  return (
    <div className="min-h-screen relative overflow-hidden">
      <StarfieldBackground />

      <div className="relative z-10 min-h-screen">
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
                onClick={() => router.push('/')}
                className="text-zinc-400 hover:text-cyan-400 hover:bg-cyan-400/5"
              >
                <Home className="w-4 h-4 mr-2" />
                Dashboard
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

        <div className="container mx-auto px-6 py-8">
          {/* Header */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-8 flex flex-col md:flex-row md:items-end justify-between gap-4"
          >
            <div>
              <h1 className="text-4xl font-black text-white mb-2 flex items-center gap-3">
                <LayoutGrid className="w-8 h-8 text-cyan-400" />
                Video Gallery
              </h1>
              <p className="text-zinc-500">
                {videos.length} total &middot; {completedCount} completed
              </p>
            </div>
            <Button
              onClick={() => fetchVideos(true)}
              variant="outline"
              disabled={refreshing}
              className="border-white/10 bg-white/5 text-white hover:bg-cyan-400/10 hover:text-cyan-400 hover:border-cyan-400/30"
            >
              <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
          </motion.div>

          {/* Gallery Grid */}
          {loading ? (
            <div className="flex items-center justify-center py-24">
              <div className="w-12 h-12 rounded-full border-2 border-cyan-400 border-t-transparent animate-spin" />
            </div>
          ) : videos.length === 0 ? (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="glass-card rounded-2xl p-16 text-center glow-cyan"
            >
              <Film className="w-16 h-16 text-zinc-700 mx-auto mb-4" />
              <h3 className="text-xl font-bold text-white mb-2">No Videos Yet</h3>
              <p className="text-zinc-500 mb-6 max-w-md mx-auto">
                Generate your first Hindi YouTube Short to see it here.
              </p>
              <Button
                onClick={() => router.push('/')}
                className="bg-gradient-to-r from-cyan-600 to-violet-600 hover:from-cyan-500 hover:to-violet-500 text-white"
              >
                <Zap className="w-4 h-4 mr-2" />
                Create Your First Video
              </Button>
            </motion.div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              <AnimatePresence>
                {videos.map((video, idx) => {
                  const statusConfig = getStatusConfig(video.status)
                  return (
                    <motion.div
                      key={video.id}
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: idx * 0.05 }}
                    >
                      <TiltCard>
                        <div className={`glass-card rounded-2xl overflow-hidden ${statusConfig.glow} hover:border-cyan-400/20 transition-all duration-300`}>
                          <div className="p-5">
                            {/* Header */}
                            <div className="flex items-start justify-between gap-3 mb-4">
                              <h3 className="text-sm font-semibold text-white line-clamp-2 flex-1 leading-snug">
                                {video.topic}
                              </h3>
                              <Badge className={`${statusConfig.bg} ${statusConfig.color} ${statusConfig.border} border text-[10px] px-2 py-0.5 shrink-0`}>
                                {statusConfig.label}
                              </Badge>
                            </div>

                            {/* Video Preview */}
                            <div className="mb-4">
                              <VideoPreviewPlayer videoUrl={video.video_url} status={video.status} />
                            </div>

                            {/* Error Display */}
                            {video.status === 'failed' && video.error && (
                              <div className="mb-3 p-2.5 bg-red-500/5 border border-red-500/10 rounded-lg">
                                <p className="text-xs text-red-400/80 line-clamp-2">{video.error}</p>
                              </div>
                            )}

                            {/* Meta Info */}
                            <div className="flex items-center gap-4 mb-4 text-xs text-zinc-500">
                              <div className="flex items-center gap-1.5">
                                <Calendar className="w-3 h-3" />
                                {new Date(video.created_at).toLocaleDateString()}
                              </div>
                              {video.youtube_url && (
                                <div className="flex items-center gap-1.5 text-red-400">
                                  <Youtube className="w-3 h-3" />
                                  Published
                                </div>
                              )}
                            </div>

                            {/* Revenue Badge + Credits Used */}
                            {video.status === 'completed' && (
                              <div className="flex items-center gap-2 mb-4">
                                <div className="flex-1 glass-card rounded-lg p-2.5 flex items-center gap-2">
                                  <TrendingUp className="w-3.5 h-3.5 text-green-400" />
                                  <div>
                                    <div className="text-[10px] text-zinc-500">Est. Revenue</div>
                                    <div className="text-xs font-semibold text-green-400">$0.00</div>
                                  </div>
                                </div>
                                <div className="flex-1 glass-card rounded-lg p-2.5 flex items-center gap-2">
                                  <DollarSign className="w-3.5 h-3.5 text-cyan-400" />
                                  <div>
                                    <div className="text-[10px] text-zinc-500">Views</div>
                                    <div className="text-xs font-semibold text-cyan-400">--</div>
                                  </div>
                                </div>
                              </div>
                            )}

                            {/* Credits Used Badge - visible on all cards */}
                            <div className="flex items-center gap-2 mb-4">
                              <div className="w-full glass-card rounded-lg p-2 flex items-center justify-between">
                                <div className="flex items-center gap-2">
                                  <Zap className="w-3 h-3 text-yellow-400" />
                                  <span className="text-[10px] text-zinc-500">Credits Used</span>
                                </div>
                                <span className="text-xs font-mono font-semibold text-yellow-400">
                                  {video.status === 'completed' ? '~$1.80' : video.status === 'failed' ? '~$0.30' : '...'}
                                </span>
                              </div>
                            </div>

                            {/* Actions */}
                            <div className="flex gap-2">
                              {video.status === 'processing' && (
                                <Button
                                  size="sm"
                                  onClick={() => router.push(`/track/${video.id}`)}
                                  className="flex-1 h-8 bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 hover:bg-cyan-500/20 text-xs"
                                >
                                  <Clock className="w-3 h-3 mr-1.5" />
                                  Track Progress
                                </Button>
                              )}
                              {video.youtube_url && (
                                <Button
                                  size="sm"
                                  onClick={() => window.open(video.youtube_url, '_blank')}
                                  className="h-8 bg-red-500/10 text-red-400 border border-red-500/20 hover:bg-red-500/20 text-xs"
                                >
                                  <ExternalLink className="w-3 h-3 mr-1.5" />
                                  YouTube
                                </Button>
                              )}
                              {video.status === 'failed' && (
                                <Button
                                  size="sm"
                                  onClick={() => router.push('/')}
                                  className="flex-1 h-8 bg-violet-500/10 text-violet-400 border border-violet-500/20 hover:bg-violet-500/20 text-xs"
                                >
                                  <RefreshCw className="w-3 h-3 mr-1.5" />
                                  Retry Topic
                                </Button>
                              )}
                            </div>
                          </div>
                        </div>
                      </TiltCard>
                    </motion.div>
                  )
                })}
              </AnimatePresence>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
