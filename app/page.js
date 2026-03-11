'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { motion, AnimatePresence } from 'framer-motion'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import StarfieldBackground from '@/components/StarfieldBackground'
import { 
  Sparkles, Video, Mic, Film, Wand2, ChevronRight, 
  Lightbulb, ArrowRight, LayoutGrid, Settings, Zap,
  AlertCircle, Loader2, TrendingUp
} from 'lucide-react'

const PIPELINE_STEPS = [
  { icon: Sparkles, label: 'Script', desc: 'AI Hindi Script' },
  { icon: Mic, label: 'Voice', desc: 'ElevenLabs TTS' },
  { icon: Film, label: 'Video', desc: 'Cinematic Clips' },
  { icon: Wand2, label: 'Assembly', desc: 'Final Render' }
]

const TOPIC_SUGGESTIONS = [
  "How carbon fiber revolutionized the aerospace industry",
  "The invention of stainless steel and its global impact",
  "Discovery of silicon that sparked the computer revolution",
  "How Kevlar was accidentally invented and saves lives",
  "The story of graphene - world's strongest material",
  "How titanium alloys changed modern engineering",
  "The invention of vulcanized rubber by Charles Goodyear",
  "How optical fiber cables connect the entire world",
  "Discovery of lithium-ion batteries and energy revolution",
  "The amazing invention of gorilla glass for smartphones"
]

export default function Dashboard() {
  const router = useRouter()
  const [topic, setTopic] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [showSuggestions, setShowSuggestions] = useState(false)
  const [videoCount, setVideoCount] = useState(null)
  const [mounted, setMounted] = useState(false)

  useEffect(() => {
    setMounted(true)
    fetchVideoCount()
  }, [])

  const fetchVideoCount = async () => {
    try {
      const response = await fetch('/api/videos')
      if (response.ok) {
        const data = await response.json()
        setVideoCount(data.length || 0)
      }
    } catch (err) {
      console.error('Failed to fetch video count:', err)
    }
  }

  const handleGenerate = async () => {
    if (!topic.trim()) {
      setError('Please enter a topic')
      return
    }

    setLoading(true)
    setError('')

    try {
      const response = await fetch('/api/generate-video', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ topic: topic.trim() })
      })

      const data = await response.json()

      if (!response.ok) {
        if (response.status === 409) {
          setError(data.detail?.message || 'A video with this topic already exists')
        } else {
          setError(data.detail || data.error || 'Failed to start video generation')
        }
        return
      }

      router.push(`/track/${data.id}`)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  if (!mounted) return null

  return (
    <div className="min-h-screen relative overflow-hidden">
      <StarfieldBackground />
      
      <div className="relative z-10 min-h-screen flex flex-col">
        {/* Nav Bar */}
        <nav className="border-b border-white/5 bg-black/20 backdrop-blur-md">
          <div className="container mx-auto px-6 py-4 flex items-center justify-between">
            <div className="flex items-center gap-3">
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
                className="text-zinc-400 hover:text-cyan-400 hover:bg-cyan-400/5 transition-all"
              >
                <LayoutGrid className="w-4 h-4 mr-2" />
                Gallery
              </Button>
              <Button
                variant="ghost"
                onClick={() => router.push('/settings')}
                className="text-zinc-400 hover:text-violet-400 hover:bg-violet-400/5 transition-all"
              >
                <Settings className="w-4 h-4 mr-2" />
                Settings
              </Button>
            </div>
          </div>
        </nav>

        {/* Hero Section */}
        <div className="flex-1 flex items-center justify-center px-6 py-12">
          <div className="w-full max-w-4xl">
            {/* Title */}
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8, ease: 'easeOut' }}
              className="text-center mb-12"
            >
              <h1 className="text-5xl md:text-6xl font-black tracking-tight mb-4">
                <span className="text-glow-cyan text-cyan-400">Hindi</span>{' '}
                <span className="text-white">YouTube</span>{' '}
                <span className="text-glow-violet text-violet-400">Shorts</span>
              </h1>
              <p className="text-zinc-500 text-lg max-w-xl mx-auto">
                Generate 60-second animated Hindi Shorts from a single topic. 
                Powered by Gemini, ElevenLabs & Luma AI.
              </p>
            </motion.div>

            {/* Pipeline Steps Visualization */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8, delay: 0.2 }}
              className="flex items-center justify-center gap-2 md:gap-4 mb-12"
            >
              {PIPELINE_STEPS.map((step, idx) => (
                <div key={idx} className="flex items-center gap-2 md:gap-4">
                  <motion.div
                    initial={{ scale: 0.8 }}
                    animate={{ scale: 1 }}
                    transition={{ delay: 0.3 + idx * 0.1 }}
                    className="flex flex-col items-center"
                  >
                    <div className="w-12 h-12 md:w-14 md:h-14 rounded-xl glass-card glow-cyan flex items-center justify-center mb-2 group hover:border-cyan-400/40 transition-all">
                      <step.icon className="w-5 h-5 md:w-6 md:h-6 text-cyan-400" />
                    </div>
                    <span className="text-xs font-medium text-zinc-400">{step.label}</span>
                  </motion.div>
                  {idx < PIPELINE_STEPS.length - 1 && (
                    <ChevronRight className="w-4 h-4 text-zinc-600 mt-[-20px]" />
                  )}
                </div>
              ))}
            </motion.div>

            {/* Main Input Card */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8, delay: 0.4 }}
              className="glass-card rounded-2xl p-8 glow-cyan animate-border-glow mb-8"
            >
              <div className="flex items-center gap-3 mb-6">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500/20 to-violet-500/20 border border-cyan-500/20 flex items-center justify-center">
                  <Video className="w-5 h-5 text-cyan-400" />
                </div>
                <div>
                  <h2 className="text-xl font-bold text-white">Generate New Short</h2>
                  <p className="text-sm text-zinc-500">Enter a topic about material inventions & discoveries</p>
                </div>
              </div>

              <div className="relative mb-4">
                <Input
                  placeholder="e.g., How carbon fiber revolutionized the aerospace industry"
                  value={topic}
                  onChange={(e) => { setTopic(e.target.value); setError('') }}
                  onKeyDown={(e) => e.key === 'Enter' && !loading && handleGenerate()}
                  onFocus={() => setShowSuggestions(true)}
                  onBlur={() => setTimeout(() => setShowSuggestions(false), 200)}
                  className="h-14 bg-black/40 border-white/10 text-white placeholder:text-zinc-600 text-base rounded-xl glow-input focus:border-cyan-500/50 transition-all pr-4"
                  disabled={loading}
                />

                {/* Topic Suggestions Dropdown */}
                <AnimatePresence>
                  {showSuggestions && !topic && (
                    <motion.div
                      initial={{ opacity: 0, y: -5 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -5 }}
                      className="absolute top-full left-0 right-0 mt-2 glass-card rounded-xl p-2 max-h-64 overflow-y-auto z-50 border border-cyan-500/10"
                    >
                      <div className="flex items-center gap-2 px-3 py-2 text-xs text-zinc-500">
                        <Lightbulb className="w-3 h-3 text-yellow-500" />
                        Popular Topics
                      </div>
                      {TOPIC_SUGGESTIONS.map((suggestion, idx) => (
                        <button
                          key={idx}
                          onMouseDown={() => {
                            setTopic(suggestion)
                            setShowSuggestions(false)
                          }}
                          className="w-full text-left px-3 py-2.5 text-sm text-zinc-300 hover:text-cyan-400 hover:bg-cyan-400/5 rounded-lg transition-all"
                        >
                          {suggestion}
                        </button>
                      ))}
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>

              <AnimatePresence>
                {error && (
                  <motion.div
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: 'auto' }}
                    exit={{ opacity: 0, height: 0 }}
                    className="flex items-center gap-2 text-red-400 text-sm mb-4 bg-red-500/5 border border-red-500/20 rounded-lg p-3"
                  >
                    <AlertCircle className="w-4 h-4 flex-shrink-0" />
                    <span>{error}</span>
                  </motion.div>
                )}
              </AnimatePresence>

              <Button
                onClick={handleGenerate}
                disabled={loading}
                className="w-full h-12 bg-gradient-to-r from-cyan-600 to-violet-600 hover:from-cyan-500 hover:to-violet-500 text-white font-semibold rounded-xl text-base transition-all duration-300 shadow-lg shadow-cyan-500/20 hover:shadow-cyan-500/30"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                    Initializing Pipeline...
                  </>
                ) : (
                  <>
                    <Zap className="w-5 h-5 mr-2" />
                    Generate Short
                    <ArrowRight className="w-5 h-5 ml-2" />
                  </>
                )}
              </Button>
            </motion.div>

            {/* Stats Cards */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8, delay: 0.6 }}
              className="grid grid-cols-3 gap-4"
            >
              <div className="glass-card rounded-xl p-5 text-center hover:glow-cyan transition-all duration-300 cursor-pointer group" onClick={() => router.push('/gallery')}>
                <div className="text-3xl font-bold text-cyan-400 mb-1 group-hover:text-glow-cyan">
                  {videoCount !== null ? videoCount : '...'}
                </div>
                <div className="text-xs text-zinc-500 font-medium">Videos Created</div>
              </div>
              <div className="glass-card rounded-xl p-5 text-center hover:glow-violet transition-all duration-300">
                <div className="text-3xl font-bold text-violet-400 mb-1">4</div>
                <div className="text-xs text-zinc-500 font-medium">AI Services</div>
              </div>
              <div className="glass-card rounded-xl p-5 text-center hover:glow-green transition-all duration-300">
                <div className="flex items-center justify-center gap-1">
                  <TrendingUp className="w-5 h-5 text-green-400" />
                  <span className="text-3xl font-bold text-green-400 mb-1">60s</span>
                </div>
                <div className="text-xs text-zinc-500 font-medium">Per Short</div>
              </div>
            </motion.div>
          </div>
        </div>
      </div>
    </div>
  )
}
