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
  ExternalLink, AlertTriangle, Clock, CheckCircle2,
  X, Volume2, VolumeX, Download, FileText, Trash2,
  Package, Hash
} from 'lucide-react'

// ═══════════════════════════════════════════════════════
// 3D Tilt Card Component
// ═══════════════════════════════════════════════════════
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

// ═══════════════════════════════════════════════════════
// Video Thumbnail (Gallery Card Preview)
// ═══════════════════════════════════════════════════════
function VideoThumbnail({ videoUrl, status, onClick }) {
  if (status !== 'completed' || !videoUrl) {
    return (
      <div className="aspect-[9/16] max-h-[200px] bg-black/40 rounded-xl flex items-center justify-center border border-white/5 cursor-pointer" onClick={onClick}>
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
      className="aspect-[9/16] max-h-[200px] bg-gradient-to-br from-cyan-950/50 to-violet-950/50 rounded-xl overflow-hidden relative cursor-pointer group border border-white/5"
      onClick={onClick}
    >
      <div className="absolute inset-0 flex items-center justify-center">
        <div className="text-center">
          <div className="w-12 h-12 rounded-full bg-cyan-500/20 backdrop-blur-sm flex items-center justify-center border border-cyan-400/30 group-hover:scale-110 transition-transform mx-auto mb-2">
            <Play className="w-5 h-5 text-cyan-400 ml-0.5" />
          </div>
          <span className="text-xs text-cyan-400/70">Click to Watch</span>
        </div>
      </div>
    </div>
  )
}

// ═══════════════════════════════════════════════════════
// Delete Confirmation Modal
// ═══════════════════════════════════════════════════════
function DeleteConfirmModal({ video, onConfirm, onCancel, deleting }) {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm"
      onClick={onCancel}
    >
      <motion.div
        initial={{ scale: 0.9, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        exit={{ scale: 0.9, opacity: 0 }}
        className="glass-card rounded-2xl p-6 max-w-md w-full mx-4 border border-red-500/20"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="text-center">
          <div className="w-14 h-14 rounded-full bg-red-500/10 flex items-center justify-center mx-auto mb-4">
            <Trash2 className="w-7 h-7 text-red-400" />
          </div>
          <h3 className="text-lg font-bold text-white mb-2">Delete Video?</h3>
          <p className="text-sm text-zinc-400 mb-1">
            This will permanently delete:
          </p>
          <p className="text-sm text-cyan-400 font-medium mb-4 line-clamp-2">
            "{video?.topic}"
          </p>
          <p className="text-xs text-zinc-500 mb-6">
            This action cannot be undone. All associated files will be removed.
          </p>
          <div className="flex gap-3">
            <Button
              onClick={onCancel}
              variant="outline"
              className="flex-1 h-10 border-white/10 bg-white/5 text-white hover:bg-white/10"
              disabled={deleting}
            >
              Cancel
            </Button>
            <Button
              onClick={onConfirm}
              className="flex-1 h-10 bg-red-600 hover:bg-red-500 text-white"
              disabled={deleting}
            >
              {deleting ? (
                <>
                  <div className="w-4 h-4 rounded-full border-2 border-white border-t-transparent animate-spin mr-2" />
                  Deleting...
                </>
              ) : (
                <>
                  <Trash2 className="w-4 h-4 mr-2" />
                  Delete
                </>
              )}
            </Button>
          </div>
        </div>
      </motion.div>
    </motion.div>
  )
}

// ═══════════════════════════════════════════════════════
// Full Video Player Modal with Audio + Subtitles
// ═══════════════════════════════════════════════════════
function VideoPlayerModal({ video, onClose }) {
  const videoRef = useRef(null)
  const [isPlaying, setIsPlaying] = useState(false)
  const [isMuted, setIsMuted] = useState(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const [showSubtitles, setShowSubtitles] = useState(true)
  const [isLoaded, setIsLoaded] = useState(false)
  const [loadError, setLoadError] = useState(false)
  const [retryCount, setRetryCount] = useState(0)
  const [seoData, setSeoData] = useState(null)

  // Fetch SEO data
  useEffect(() => {
    if (video?.id) {
      fetch(`/api/backend/videos/${video.id}/seo`)
        .then(r => r.ok ? r.json() : null)
        .then(data => setSeoData(data))
        .catch(() => {})
    }
  }, [video?.id])

  // Parse script into subtitle segments
  const subtitleSegments = (() => {
    if (!video?.script_hindi) return []
    const script = video.script_hindi
    const sentences = script.split(/(?<=[।!?])\s*/).filter(s => s.trim())
    if (sentences.length === 0) return []
    
    const segmentDuration = duration > 0 ? duration / sentences.length : 5
    return sentences.map((text, idx) => ({
      text: text.trim(),
      start: idx * segmentDuration,
      end: (idx + 1) * segmentDuration
    }))
  })()

  const currentSubtitle = subtitleSegments.find(
    seg => currentTime >= seg.start && currentTime < seg.end
  )

  useEffect(() => {
    const videoEl = videoRef.current
    if (!videoEl) return

    setIsLoaded(false)
    setLoadError(false)

    const updateTime = () => setCurrentTime(videoEl.currentTime)
    const updateDuration = () => setDuration(videoEl.duration)
    const onLoaded = () => setIsLoaded(true)
    const onCanPlay = () => setIsLoaded(true)
    const onError = (e) => {
      // Only set error if the video source is actually set and it's a real error
      const mediaError = videoEl.error
      if (mediaError) {
        console.warn('Video error:', mediaError.code, mediaError.message)
        // MEDIA_ERR_SRC_NOT_SUPPORTED = 4, MEDIA_ERR_NETWORK = 2
        if (mediaError.code === 4 || mediaError.code === 2) {
          setLoadError(true)
        }
      }
    }

    videoEl.addEventListener('timeupdate', updateTime)
    videoEl.addEventListener('loadedmetadata', updateDuration)
    videoEl.addEventListener('loadeddata', onLoaded)
    videoEl.addEventListener('canplay', onCanPlay)
    videoEl.addEventListener('error', onError)

    // Force load the video
    videoEl.load()

    return () => {
      videoEl.removeEventListener('timeupdate', updateTime)
      videoEl.removeEventListener('loadedmetadata', updateDuration)
      videoEl.removeEventListener('loadeddata', onLoaded)
      videoEl.removeEventListener('canplay', onCanPlay)
      videoEl.removeEventListener('error', onError)
    }
  }, [retryCount])

  const togglePlay = () => {
    if (!videoRef.current) return
    if (isPlaying) {
      videoRef.current.pause()
    } else {
      videoRef.current.play().catch((e) => {
        console.warn('Play failed:', e.message)
        // Don't set error for autoplay policy - only for actual failures
        if (e.name !== 'NotAllowedError') {
          setLoadError(true)
        }
      })
    }
    setIsPlaying(!isPlaying)
  }

  const toggleMute = () => {
    if (!videoRef.current) return
    videoRef.current.muted = !isMuted
    setIsMuted(!isMuted)
  }

  const seekTo = (e) => {
    if (!videoRef.current || !duration) return
    const rect = e.currentTarget.getBoundingClientRect()
    const x = e.clientX - rect.left
    const percent = x / rect.width
    videoRef.current.currentTime = percent * duration
  }

  const formatTime = (time) => {
    const mins = Math.floor(time / 60)
    const secs = Math.floor(time % 60)
    return `${mins}:${secs.toString().padStart(2, '0')}`
  }

  const handleDownload = () => {
    if (video?.video_url) {
      const a = document.createElement('a')
      a.href = video.video_url
      a.download = `${video.topic.replace(/[^a-zA-Z0-9]/g, '_')}.mp4`
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/90 backdrop-blur-lg"
      onClick={onClose}
    >
      <motion.div
        initial={{ scale: 0.9, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        exit={{ scale: 0.9, opacity: 0 }}
        className="relative max-w-4xl w-full mx-4 glass-card rounded-2xl overflow-hidden glow-cyan"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-white/5">
          <div className="flex-1 min-w-0 mr-4">
            <h3 className="text-base font-bold text-white truncate">{video?.topic}</h3>
            <p className="text-xs text-zinc-500">
              {video?.created_at ? new Date(video.created_at).toLocaleDateString() : ''} &middot; Hindi YouTube Short
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Button
              size="sm"
              variant="ghost"
              onClick={handleDownload}
              className="text-zinc-400 hover:text-cyan-400 h-8 w-8 p-0"
              title="Download"
            >
              <Download className="w-4 h-4" />
            </Button>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => setShowSubtitles(!showSubtitles)}
              className={`h-8 w-8 p-0 ${showSubtitles ? 'text-cyan-400' : 'text-zinc-400'}`}
              title="Toggle Subtitles"
            >
              <FileText className="w-4 h-4" />
            </Button>
            <Button
              size="sm"
              variant="ghost"
              onClick={onClose}
              className="text-zinc-400 hover:text-white h-8 w-8 p-0"
            >
              <X className="w-4 h-4" />
            </Button>
          </div>
        </div>

        {/* Video Container */}
        <div className="relative bg-black flex items-center justify-center" style={{ minHeight: '400px', maxHeight: '70vh' }}>
          {loadError ? (
            <div className="text-center p-8">
              <AlertTriangle className="w-12 h-12 text-yellow-500 mx-auto mb-3" />
              <p className="text-zinc-400 text-sm">Unable to load video in browser</p>
              <p className="text-zinc-600 text-xs mt-1">Try downloading the video directly</p>
              <div className="flex gap-3 justify-center mt-4">
                <button
                  onClick={() => { setLoadError(false); setRetryCount(c => c + 1) }}
                  className="px-4 py-2 text-xs bg-cyan-500/20 text-cyan-400 rounded-lg hover:bg-cyan-500/30 border border-cyan-500/30"
                >
                  Retry
                </button>
                <a
                  href={video?.video_url}
                  download={`${video?.topic?.replace(/[^a-zA-Z0-9]/g, '_')}.mp4`}
                  className="px-4 py-2 text-xs bg-green-500/20 text-green-400 rounded-lg hover:bg-green-500/30 border border-green-500/30"
                >
                  Download MP4
                </a>
              </div>
            </div>
          ) : (
            <>
              <video
                ref={videoRef}
                src={video?.video_url}
                className="max-h-[70vh] max-w-full"
                playsInline
                controls
                preload="auto"
                onClick={togglePlay}
                style={{ cursor: 'pointer' }}
              />

              {/* Loading overlay */}
              {!isLoaded && (
                <div className="absolute inset-0 flex items-center justify-center bg-black">
                  <div className="text-center">
                    <div className="w-10 h-10 rounded-full border-2 border-cyan-400 border-t-transparent animate-spin mx-auto mb-3" />
                    <span className="text-sm text-zinc-400">Loading video...</span>
                  </div>
                </div>
              )}

              {/* Play/Pause overlay */}
              {isLoaded && !isPlaying && (
                <div
                  className="absolute inset-0 flex items-center justify-center bg-black/30 cursor-pointer"
                  onClick={togglePlay}
                >
                  <div className="w-16 h-16 rounded-full bg-cyan-500/20 backdrop-blur-md flex items-center justify-center border border-cyan-400/30">
                    <Play className="w-7 h-7 text-cyan-400 ml-1" />
                  </div>
                </div>
              )}

              {/* Subtitles overlay */}
              {showSubtitles && currentSubtitle && isPlaying && (
                <div className="absolute bottom-16 left-4 right-4 text-center">
                  <motion.div
                    key={currentSubtitle.text}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="inline-block bg-black/70 backdrop-blur-sm rounded-lg px-4 py-2 max-w-lg"
                  >
                    <p className="text-white text-sm font-medium leading-relaxed">
                      {currentSubtitle.text}
                    </p>
                  </motion.div>
                </div>
              )}
            </>
          )}
        </div>

        {/* Controls */}
        {!loadError && (
          <div className="p-4 border-t border-white/5">
            {/* Progress bar */}
            <div
              className="h-1.5 bg-white/10 rounded-full cursor-pointer mb-3 group"
              onClick={seekTo}
            >
              <div
                className="h-full bg-gradient-to-r from-cyan-500 to-violet-500 rounded-full relative"
                style={{ width: duration ? `${(currentTime / duration) * 100}%` : '0%' }}
              >
                <div className="absolute right-0 top-1/2 -translate-y-1/2 w-3 h-3 bg-cyan-400 rounded-full opacity-0 group-hover:opacity-100 transition-opacity shadow-lg shadow-cyan-400/50" />
              </div>
            </div>

            {/* Control buttons */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={togglePlay}
                  className="text-white hover:text-cyan-400 h-8 w-8 p-0"
                >
                  {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={toggleMute}
                  className="text-white hover:text-cyan-400 h-8 w-8 p-0"
                >
                  {isMuted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
                </Button>
                <span className="text-xs font-mono text-zinc-500">
                  {formatTime(currentTime)} / {formatTime(duration)}
                </span>
              </div>

              <div className="flex items-center gap-2">
                {video?.youtube_url && (
                  <Button
                    size="sm"
                    onClick={() => window.open(video.youtube_url, '_blank')}
                    className="h-8 bg-red-500/10 text-red-400 border border-red-500/20 hover:bg-red-500/20 text-xs"
                  >
                    <Youtube className="w-3.5 h-3.5 mr-1.5" />
                    Open on YouTube
                  </Button>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Script Section (Collapsible) */}
        {video?.script_hindi && (
          <details className="border-t border-white/5">
            <summary className="p-4 text-xs text-zinc-400 cursor-pointer hover:text-cyan-400 transition-colors flex items-center gap-2">
              <FileText className="w-3.5 h-3.5" />
              View Full Hindi Script
            </summary>
            <div className="px-4 pb-4">
              <div className="bg-white/[0.02] rounded-xl p-4 border border-white/5 max-h-40 overflow-y-auto">
                <p className="text-sm text-zinc-300 leading-relaxed whitespace-pre-wrap">
                  {video.script_hindi}
                </p>
              </div>
            </div>
          </details>
        )}

        {/* SEO Metadata Section */}
        {seoData && (
          <details className="border-t border-white/5">
            <summary className="p-4 text-xs text-zinc-400 cursor-pointer hover:text-violet-400 transition-colors flex items-center gap-2">
              <Hash className="w-3.5 h-3.5" />
              SEO Metadata (Title, Tags, Description)
            </summary>
            <div className="px-4 pb-4 space-y-3">
              <div className="bg-white/[0.02] rounded-xl p-4 border border-white/5">
                <div className="mb-3">
                  <span className="text-[10px] text-zinc-500 uppercase tracking-wider">Viral Title</span>
                  <p className="text-sm font-semibold text-violet-400 mt-1">{seoData.viral_title}</p>
                </div>
                <div className="mb-3">
                  <span className="text-[10px] text-zinc-500 uppercase tracking-wider">Description</span>
                  <p className="text-xs text-zinc-300 mt-1 whitespace-pre-wrap">{seoData.description}</p>
                </div>
                <div>
                  <span className="text-[10px] text-zinc-500 uppercase tracking-wider">Hashtags</span>
                  <div className="flex flex-wrap gap-1.5 mt-1">
                    {(seoData.hashtags || []).map((tag, i) => (
                      <span key={i} className="text-xs bg-violet-500/10 text-violet-400 px-2 py-0.5 rounded-full border border-violet-500/20">
                        {tag}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
              <Button
                size="sm"
                onClick={() => window.open(`/api/backend/videos/${video.id}/download-seo`, '_blank')}
                className="w-full h-9 bg-gradient-to-r from-violet-600/20 to-pink-600/20 text-violet-400 border border-violet-500/20 hover:from-violet-600/30 hover:to-pink-600/30 text-xs"
              >
                <Package className="w-3.5 h-3.5 mr-2" />
                Download SEO Package (.zip)
              </Button>
            </div>
          </details>
        )}
      </motion.div>
    </motion.div>
  )
}

// ═══════════════════════════════════════════════════════
// Main Gallery Page
// ═══════════════════════════════════════════════════════
export default function Gallery() {
  const router = useRouter()
  const [videos, setVideos] = useState([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [selectedVideo, setSelectedVideo] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [deleting, setDeleting] = useState(false)
  const [selectMode, setSelectMode] = useState(false)
  const [selectedIds, setSelectedIds] = useState(new Set())
  const [bulkDeleting, setBulkDeleting] = useState(false)

  useEffect(() => {
    fetchVideos()
  }, [])

  // Close modal on Escape key
  useEffect(() => {
    const handleEsc = (e) => {
      if (e.key === 'Escape') {
        setSelectedVideo(null)
        setDeleteTarget(null)
      }
    }
    window.addEventListener('keydown', handleEsc)
    return () => window.removeEventListener('keydown', handleEsc)
  }, [])

  const fetchVideos = async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true)
    try {
      const response = await fetch('/api/backend/videos')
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

  const handleDelete = async (video) => {
    setDeleting(true)
    try {
      const response = await fetch(`/api/backend/videos/${video.id}`, {
        method: 'DELETE'
      })
      
      if (!response.ok) {
        const data = await response.json()
        throw new Error(data.detail || 'Failed to delete video')
      }
      
      // Remove from local state
      setVideos(prev => prev.filter(v => v.id !== video.id))
      setDeleteTarget(null)
    } catch (err) {
      console.error('Error deleting video:', err)
      alert(`Failed to delete: ${err.message}`)
    } finally {
      setDeleting(false)
    }
  }

  const toggleSelect = (videoId) => {
    setSelectedIds(prev => {
      const next = new Set(prev)
      if (next.has(videoId)) {
        next.delete(videoId)
      } else {
        next.add(videoId)
      }
      return next
    })
  }

  const selectAll = () => {
    if (selectedIds.size === videos.length) {
      setSelectedIds(new Set())
    } else {
      setSelectedIds(new Set(videos.map(v => v.id)))
    }
  }

  const handleBulkDelete = async () => {
    if (selectedIds.size === 0) return
    setBulkDeleting(true)
    
    let deleted = 0
    let failed = 0
    const idsToDelete = [...selectedIds]
    
    for (const id of idsToDelete) {
      try {
        const res = await fetch(`/api/backend/videos/${id}`, { method: 'DELETE' })
        if (res.ok) {
          deleted++
        } else {
          failed++
        }
      } catch {
        failed++
      }
    }
    
    // Refresh the list
    setSelectedIds(new Set())
    setSelectMode(false)
    setBulkDeleting(false)
    fetchVideos(true)
    
    if (failed > 0) {
      alert(`Deleted ${deleted} videos. ${failed} failed.`)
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

  // Helper: get displayable error (filter out step: prefix)
  const getDisplayError = (video) => {
    const error = video.error
    if (!error) return null
    if (error.startsWith('step:')) return null // This is step tracking, not an error
    return error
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
            <div className="flex items-center gap-2">
              <Button
                onClick={() => {
                  setSelectMode(!selectMode)
                  if (selectMode) setSelectedIds(new Set())
                }}
                variant="outline"
                className={`border-white/10 bg-white/5 hover:bg-violet-400/10 hover:text-violet-400 hover:border-violet-400/30 ${selectMode ? 'text-violet-400 border-violet-400/30 bg-violet-400/10' : 'text-white'}`}
              >
                {selectMode ? (
                  <>
                    <X className="w-4 h-4 mr-2" />
                    Cancel
                  </>
                ) : (
                  <>
                    <Trash2 className="w-4 h-4 mr-2" />
                    Select & Delete
                  </>
                )}
              </Button>
              <Button
                onClick={() => fetchVideos(true)}
                variant="outline"
                disabled={refreshing}
                className="border-white/10 bg-white/5 text-white hover:bg-cyan-400/10 hover:text-cyan-400 hover:border-cyan-400/30"
              >
                <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
                Refresh
              </Button>
            </div>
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
                  const displayError = getDisplayError(video)
                  return (
                    <motion.div
                      key={video.id}
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, scale: 0.9 }}
                      transition={{ delay: idx * 0.05 }}
                    >
                      <TiltCard>
                        <div className={`glass-card rounded-2xl overflow-hidden ${statusConfig.glow} hover:border-cyan-400/20 transition-all duration-300 ${selectMode && selectedIds.has(video.id) ? 'ring-2 ring-violet-400/60' : ''}`}>
                          <div className="p-5">
                            {/* Header */}
                            <div className="flex items-start justify-between gap-3 mb-4">
                              {selectMode && (
                                <button
                                  onClick={(e) => {
                                    e.stopPropagation()
                                    toggleSelect(video.id)
                                  }}
                                  className={`w-5 h-5 rounded border-2 flex items-center justify-center shrink-0 mt-0.5 transition-all ${
                                    selectedIds.has(video.id) 
                                      ? 'bg-violet-500 border-violet-500' 
                                      : 'border-zinc-600 hover:border-violet-400'
                                  }`}
                                >
                                  {selectedIds.has(video.id) && (
                                    <CheckCircle2 className="w-3 h-3 text-white" />
                                  )}
                                </button>
                              )}
                              <h3 className="text-sm font-semibold text-white line-clamp-2 flex-1 leading-snug">
                                {video.topic}
                              </h3>
                              <div className="flex items-center gap-2 shrink-0">
                                <Badge className={`${statusConfig.bg} ${statusConfig.color} ${statusConfig.border} border text-[10px] px-2 py-0.5`}>
                                  {statusConfig.label}
                                </Badge>
                                <button
                                  onClick={(e) => {
                                    e.stopPropagation()
                                    setDeleteTarget(video)
                                  }}
                                  className="p-1.5 rounded-lg hover:bg-red-500/10 text-zinc-500 hover:text-red-400 transition-all"
                                  title="Delete video"
                                >
                                  <Trash2 className="w-3.5 h-3.5" />
                                </button>
                              </div>
                            </div>

                            {/* Video Thumbnail - Click to open player */}
                            <div className="mb-4">
                              <VideoThumbnail
                                videoUrl={video.video_url}
                                status={video.status}
                                onClick={() => {
                                  if (video.status === 'completed' && video.video_url) {
                                    setSelectedVideo(video)
                                  }
                                }}
                              />
                            </div>

                            {/* Error Display - only show real errors, not step tracking */}
                            {video.status === 'failed' && displayError && (
                              <div className="mb-3 p-2.5 bg-red-500/5 border border-red-500/10 rounded-lg">
                                <p className="text-xs text-red-400/80 line-clamp-2">{displayError}</p>
                              </div>
                            )}

                            {/* Processing step indicator */}
                            {video.status === 'processing' && video.error && video.error.startsWith('step:') && (
                              <div className="mb-3 p-2.5 bg-cyan-500/5 border border-cyan-500/10 rounded-lg">
                                <div className="flex items-center gap-2">
                                  <div className="w-3 h-3 rounded-full border-2 border-cyan-400 border-t-transparent animate-spin" />
                                  <p className="text-xs text-cyan-400/80">
                                    {video.error === 'step:script' && 'Generating script...'}
                                    {video.error === 'step:voiceover' && 'Creating voiceover...'}
                                    {video.error === 'step:video_clips' && 'Generating video clips...'}
                                    {video.error === 'step:assembly' && 'Assembling final video...'}
                                  </p>
                                </div>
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

                            {/* Credits Used Badge */}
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
                            <div className="flex gap-2 flex-wrap">
                              {video.status === 'completed' && (
                                <>
                                  <Button
                                    size="sm"
                                    onClick={() => setSelectedVideo(video)}
                                    className="flex-1 h-8 bg-gradient-to-r from-cyan-600/20 to-violet-600/20 text-cyan-400 border border-cyan-500/20 hover:from-cyan-600/30 hover:to-violet-600/30 text-xs"
                                  >
                                    <Play className="w-3 h-3 mr-1.5" />
                                    Watch
                                  </Button>
                                  <Button
                                    size="sm"
                                    onClick={() => {
                                      window.open(`/api/backend/videos/${video.id}/download-seo`, '_blank')
                                    }}
                                    className="h-8 bg-gradient-to-r from-violet-600/20 to-pink-600/20 text-violet-400 border border-violet-500/20 hover:from-violet-600/30 hover:to-pink-600/30 text-xs"
                                    title="Download video + SEO package (.zip)"
                                  >
                                    <Package className="w-3 h-3 mr-1.5" />
                                    SEO Pack
                                  </Button>
                                  {!video.youtube_url && (
                                    <Button
                                      size="sm"
                                      onClick={async () => {
                                        try {
                                          const res = await fetch(`/api/backend/youtube/upload?video_id=${video.id}`, { method: 'POST' })
                                          if (res.ok) {
                                            alert('YouTube upload started! Check back soon.')
                                          } else {
                                            const data = await res.json()
                                            if (data?.detail?.includes('authenticate')) {
                                              window.location.href = '/api/backend/auth/google'
                                            } else {
                                              alert(data?.detail || 'Upload failed')
                                            }
                                          }
                                        } catch (err) {
                                          window.location.href = '/api/backend/auth/google'
                                        }
                                      }}
                                      className="h-8 bg-red-500/10 text-red-400 border border-red-500/20 hover:bg-red-500/20 text-xs"
                                      title="Upload to YouTube"
                                    >
                                      <Youtube className="w-3 h-3 mr-1.5" />
                                      Upload
                                    </Button>
                                  )}
                                </>
                              )}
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

      {/* Video Player Modal */}
      <AnimatePresence>
        {selectedVideo && (
          <VideoPlayerModal
            video={selectedVideo}
            onClose={() => setSelectedVideo(null)}
          />
        )}
      </AnimatePresence>

      {/* Bulk Delete Floating Action Bar */}
      <AnimatePresence>
        {selectMode && selectedIds.size > 0 && (
          <motion.div
            initial={{ y: 100, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: 100, opacity: 0 }}
            className="fixed bottom-6 left-1/2 -translate-x-1/2 z-50"
          >
            <div className="glass-card rounded-2xl px-6 py-3 flex items-center gap-4 border border-violet-400/30 shadow-2xl shadow-violet-900/40">
              <button
                onClick={selectAll}
                className="text-xs text-zinc-400 hover:text-white transition-colors underline"
              >
                {selectedIds.size === videos.length ? 'Deselect All' : 'Select All'}
              </button>
              <span className="text-sm font-semibold text-violet-400">
                {selectedIds.size} selected
              </span>
              <Button
                onClick={handleBulkDelete}
                disabled={bulkDeleting}
                className="h-9 bg-red-600 hover:bg-red-500 text-white text-sm px-5"
              >
                {bulkDeleting ? (
                  <>
                    <div className="w-4 h-4 rounded-full border-2 border-white border-t-transparent animate-spin mr-2" />
                    Deleting...
                  </>
                ) : (
                  <>
                    <Trash2 className="w-4 h-4 mr-2" />
                    Delete {selectedIds.size}
                  </>
                )}
              </Button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Delete Confirmation Modal */}
      <AnimatePresence>
        {deleteTarget && (
          <DeleteConfirmModal
            video={deleteTarget}
            onConfirm={() => handleDelete(deleteTarget)}
            onCancel={() => setDeleteTarget(null)}
            deleting={deleting}
          />
        )}
      </AnimatePresence>
    </div>
  )
}
