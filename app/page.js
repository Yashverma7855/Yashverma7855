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
  AlertCircle, Loader2, TrendingUp, Plus, X, Layers,
  Volume2, Brain, Shuffle
} from 'lucide-react'

const PIPELINE_STEPS = [
  { icon: Sparkles, label: 'Script', desc: 'AI Hindi Script' },
  { icon: Mic, label: 'Voice', desc: 'Sarvam AI TTS' },
  { icon: Film, label: 'Visuals', desc: '2D Animation' },
  { icon: Wand2, label: 'Assembly', desc: 'Final Render' }
]

const VOICES = [
  { id: 'aditya', name: 'Aditya', desc: 'Sharp & Clear (Male)', emoji: '🎙️' },
  { id: 'shubh', name: 'Shubh', desc: 'Friendly & Casual (Male)', emoji: '😊' },
  { id: 'arvind', name: 'Arvind', desc: 'Professional (Male)', emoji: '👔' },
  { id: 'mansi', name: 'Mansi', desc: 'Warm & Engaging (Female)', emoji: '🌸' },
  { id: 'amartya', name: 'Amartya', desc: 'Deep & Authoritative (Male)', emoji: '🎯' },
]

const TOPIC_SUGGESTIONS = [
  "Black Holes", "Samosa", "Bitcoin", "Honey", "WiFi", "Diamond",
  "Sleep", "Rubber", "Compass", "Mirror", "DNA", "Chocolate",
  "Coffee", "Pyramids", "Internet", "Gravity", "Fire", "Music"
]

export default function Dashboard() {
  const router = useRouter()
  const [topic, setTopic] = useState('')
  const [batchTopics, setBatchTopics] = useState([])
  const [batchMode, setBatchMode] = useState(false)
  const [selectedVoice, setSelectedVoice] = useState('aditya')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [showSuggestions, setShowSuggestions] = useState(false)
  const [showVoices, setShowVoices] = useState(false)
  const [videoCount, setVideoCount] = useState(null)
  const [mounted, setMounted] = useState(false)
  const [aiTopics, setAiTopics] = useState([])
  const [loadingAiTopics, setLoadingAiTopics] = useState(false)
  const [seriesTheme, setSeriesTheme] = useState('')
  const [seriesCount, setSeriesCount] = useState(5)
  const [showSeries, setShowSeries] = useState(false)
  const [seriesLoading, setSeriesLoading] = useState(false)

  useEffect(() => {
    setMounted(true)
    fetchVideoCount()
  }, [])

  const fetchVideoCount = async () => {
    try {
      const response = await fetch('/api/backend/videos')
      if (response.ok) {
        const data = await response.json()
        setVideoCount(data.length || 0)
      }
    } catch (err) {
      console.error('Failed to fetch video count:', err)
    }
  }

  const fetchAiTopics = async () => {
    setLoadingAiTopics(true)
    try {
      const response = await fetch('/api/backend/suggest-topics')
      if (response.ok) {
        const data = await response.json()
        setAiTopics(data.topics || [])
      }
    } catch (err) {
      console.error('Failed to fetch AI topics:', err)
    } finally {
      setLoadingAiTopics(false)
    }
  }

  const addToBatch = () => {
    if (topic.trim() && batchTopics.length < 10) {
      setBatchTopics([...batchTopics, topic.trim()])
      setTopic('')
    }
  }

  const removeBatchTopic = (idx) => {
    setBatchTopics(batchTopics.filter((_, i) => i !== idx))
  }

  const handleGenerate = async () => {
    const topics = batchMode ? batchTopics : [topic.trim()]
    if (topics.length === 0 || (topics.length === 1 && !topics[0])) {
      setError('Please enter a topic')
      return
    }

    setLoading(true)
    setError('')

    try {
      if (batchMode && topics.length > 1) {
        // Batch generation
        const results = []
        for (const t of topics) {
          const response = await fetch('/api/backend/generate-video', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ topic: t, voice: selectedVoice })
          })
          const data = await response.json()
          if (response.ok) results.push(data)
        }
        if (results.length > 0) {
          router.push('/gallery')
        } else {
          setError('Failed to start batch generation')
        }
      } else {
        // Single generation
        const response = await fetch('/api/backend/generate-video', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ topic: topics[0], voice: selectedVoice })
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
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleGenerateSeries = async () => {
    if (!seriesTheme.trim()) return
    setSeriesLoading(true)
    try {
      const response = await fetch('/api/backend/auto-series', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          theme: seriesTheme.trim(), 
          count: seriesCount,
          voice: selectedVoice 
        })
      })
      const data = await response.json()
      if (response.ok && data.total_videos > 0) {
        router.push('/gallery')
      } else {
        setError(data.error || 'Failed to create series')
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setSeriesLoading(false)
    }
  }

  if (!mounted) return null

  const currentVoice = VOICES.find(v => v.id === selectedVoice) || VOICES[0]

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
            </div>
          </div>
        </nav>

        {/* Hero Section */}
        <div className="flex-1 flex items-center justify-center px-6 py-8">
          <div className="w-full max-w-4xl">
            {/* Title */}
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8, ease: 'easeOut' }}
              className="text-center mb-10"
            >
              <h1 className="text-5xl md:text-6xl font-black tracking-tight mb-4">
                <span className="text-glow-cyan text-cyan-400">Hindi</span>{' '}
                <span className="text-white">YouTube</span>{' '}
                <span className="text-glow-violet text-violet-400">Shorts</span>
              </h1>
              <p className="text-zinc-500 text-lg max-w-xl mx-auto">
                Type ANY word or phrase. Get a high-retention Hindi/Hinglish YouTube Short 
                using the How, When, Where, Why framework.
              </p>
            </motion.div>

            {/* Pipeline Steps */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8, delay: 0.2 }}
              className="flex items-center justify-center gap-2 md:gap-4 mb-10"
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
              className="glass-card rounded-2xl p-8 glow-cyan animate-border-glow mb-6"
            >
              <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500/20 to-violet-500/20 border border-cyan-500/20 flex items-center justify-center">
                    <Video className="w-5 h-5 text-cyan-400" />
                  </div>
                  <div>
                    <h2 className="text-xl font-bold text-white">Generate New Short</h2>
                    <p className="text-sm text-zinc-500">Enter any word or phrase — How, When, Where, Why</p>
                  </div>
                </div>
                {/* Batch Mode Toggle */}
                <button
                  onClick={() => setBatchMode(!batchMode)}
                  className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                    batchMode 
                      ? 'bg-violet-500/20 text-violet-400 border border-violet-500/30' 
                      : 'bg-zinc-800/50 text-zinc-500 border border-zinc-700/50 hover:text-violet-400'
                  }`}
                >
                  <Layers className="w-3.5 h-3.5" />
                  Batch ({batchMode ? 'ON' : 'OFF'})
                </button>
              </div>

              {/* Voice Selector */}
              <div className="mb-4">
                <button
                  onClick={() => setShowVoices(!showVoices)}
                  className="flex items-center gap-2 px-4 py-2 rounded-xl bg-black/30 border border-white/5 hover:border-cyan-500/30 transition-all w-full"
                >
                  <Volume2 className="w-4 h-4 text-cyan-400" />
                  <span className="text-sm text-zinc-300">Voice: <span className="text-cyan-400 font-medium">{currentVoice.emoji} {currentVoice.name}</span></span>
                  <span className="text-xs text-zinc-600 ml-1">— {currentVoice.desc}</span>
                  <ChevronRight className={`w-4 h-4 text-zinc-600 ml-auto transition-transform ${showVoices ? 'rotate-90' : ''}`} />
                </button>
                <AnimatePresence>
                  {showVoices && (
                    <motion.div
                      initial={{ opacity: 0, height: 0 }}
                      animate={{ opacity: 1, height: 'auto' }}
                      exit={{ opacity: 0, height: 0 }}
                      className="mt-2 grid grid-cols-2 md:grid-cols-3 gap-2"
                    >
                      {VOICES.map((voice) => (
                        <button
                          key={voice.id}
                          onClick={() => { setSelectedVoice(voice.id); setShowVoices(false) }}
                          className={`p-3 rounded-xl text-left transition-all border ${
                            selectedVoice === voice.id
                              ? 'bg-cyan-500/10 border-cyan-500/30 text-cyan-400'
                              : 'bg-black/20 border-white/5 text-zinc-400 hover:border-cyan-500/20'
                          }`}
                        >
                          <div className="text-lg mb-1">{voice.emoji}</div>
                          <div className="text-sm font-medium">{voice.name}</div>
                          <div className="text-[10px] text-zinc-500">{voice.desc}</div>
                        </button>
                      ))}
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>

              {/* Topic Input */}
              <div className="relative mb-4">
                <div className="flex gap-2">
                  <Input
                    placeholder="e.g., Bitcoin, Samosa, Black Hole, DNA, Sleep..."
                    value={topic}
                    onChange={(e) => { setTopic(e.target.value); setError('') }}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' && !loading) {
                        if (batchMode) addToBatch()
                        else handleGenerate()
                      }
                    }}
                    onFocus={() => setShowSuggestions(true)}
                    onBlur={() => setTimeout(() => setShowSuggestions(false), 200)}
                    className="h-14 bg-black/40 border-white/10 text-white placeholder:text-zinc-600 text-base rounded-xl glow-input focus:border-cyan-500/50 transition-all"
                    disabled={loading}
                  />
                  {batchMode && (
                    <Button
                      onClick={addToBatch}
                      disabled={!topic.trim() || batchTopics.length >= 10}
                      className="h-14 px-4 bg-violet-600/20 text-violet-400 border border-violet-500/20 hover:bg-violet-600/30 rounded-xl"
                    >
                      <Plus className="w-5 h-5" />
                    </Button>
                  )}
                </div>

                {/* Topic Suggestions Dropdown */}
                <AnimatePresence>
                  {showSuggestions && !topic && (
                    <motion.div
                      initial={{ opacity: 0, y: -5 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -5 }}
                      className="absolute top-full left-0 right-0 mt-2 glass-card rounded-xl p-2 max-h-64 overflow-y-auto z-50 border border-cyan-500/10"
                    >
                      {/* AI Topic Suggestions */}
                      {aiTopics.length > 0 && (
                        <>
                          <div className="flex items-center gap-2 px-3 py-2 text-xs text-violet-400">
                            <Brain className="w-3 h-3" />
                            AI Trending Topics
                          </div>
                          {aiTopics.map((t, idx) => (
                            <button
                              key={`ai-${idx}`}
                              onMouseDown={() => {
                                if (batchMode) {
                                  setBatchTopics([...batchTopics, t])
                                } else {
                                  setTopic(t)
                                }
                                setShowSuggestions(false)
                              }}
                              className="w-full text-left px-3 py-2.5 text-sm text-violet-300 hover:text-violet-400 hover:bg-violet-400/5 rounded-lg transition-all"
                            >
                              🔥 {t}
                            </button>
                          ))}
                          <div className="border-b border-white/5 my-1"></div>
                        </>
                      )}
                      <div className="flex items-center justify-between px-3 py-2">
                        <div className="flex items-center gap-2 text-xs text-zinc-500">
                          <Lightbulb className="w-3 h-3 text-yellow-500" />
                          Popular Topics
                        </div>
                        <button
                          onMouseDown={fetchAiTopics}
                          className="flex items-center gap-1 text-xs text-cyan-400 hover:text-cyan-300"
                        >
                          {loadingAiTopics ? <Loader2 className="w-3 h-3 animate-spin" /> : <Shuffle className="w-3 h-3" />}
                          AI Suggest
                        </button>
                      </div>
                      {TOPIC_SUGGESTIONS.map((suggestion, idx) => (
                        <button
                          key={idx}
                          onMouseDown={() => {
                            if (batchMode) {
                              setBatchTopics([...batchTopics, suggestion])
                            } else {
                              setTopic(suggestion)
                            }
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

              {/* Batch Topics Display */}
              {batchMode && batchTopics.length > 0 && (
                <div className="mb-4 flex flex-wrap gap-2">
                  {batchTopics.map((t, idx) => (
                    <div key={idx} className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-violet-500/10 border border-violet-500/20 text-violet-400 text-sm">
                      {t}
                      <button onClick={() => removeBatchTopic(idx)} className="hover:text-red-400">
                        <X className="w-3 h-3" />
                      </button>
                    </div>
                  ))}
                  <span className="text-xs text-zinc-600 self-center">{batchTopics.length}/10 topics</span>
                </div>
              )}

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
                disabled={loading || (batchMode && batchTopics.length === 0)}
                className="w-full h-12 bg-gradient-to-r from-cyan-600 to-violet-600 hover:from-cyan-500 hover:to-violet-500 text-white font-semibold rounded-xl text-base transition-all duration-300 shadow-lg shadow-cyan-500/20 hover:shadow-cyan-500/30"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                    {batchMode ? `Generating ${batchTopics.length} Videos...` : 'Initializing Pipeline...'}
                  </>
                ) : (
                  <>
                    <Zap className="w-5 h-5 mr-2" />
                    {batchMode ? `Generate ${batchTopics.length} Shorts` : 'Generate Short'}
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
                <div className="text-3xl font-bold text-violet-400 mb-1">5</div>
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

            {/* Auto-Series Generator */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8, delay: 0.8 }}
              className="mt-6"
            >
              <button
                onClick={() => setShowSeries(!showSeries)}
                className="w-full flex items-center justify-between px-6 py-4 glass-card rounded-xl hover:glow-violet transition-all"
              >
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-violet-500/20 to-pink-500/20 border border-violet-500/20 flex items-center justify-center">
                    <Layers className="w-5 h-5 text-violet-400" />
                  </div>
                  <div className="text-left">
                    <div className="text-white font-bold">Auto-Series Generator</div>
                    <div className="text-xs text-zinc-500">Enter a theme → AI generates 5-10 unique videos automatically</div>
                  </div>
                </div>
                <ChevronRight className={`w-5 h-5 text-zinc-600 transition-transform ${showSeries ? 'rotate-90' : ''}`} />
              </button>

              <AnimatePresence>
                {showSeries && (
                  <motion.div
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: 'auto' }}
                    exit={{ opacity: 0, height: 0 }}
                    className="glass-card rounded-xl p-6 mt-3 border border-violet-500/10"
                  >
                    <div className="flex gap-3 mb-4">
                      <Input
                        placeholder='e.g., "Indian Food Origins", "Space Mysteries", "Ancient Inventions"...'
                        value={seriesTheme}
                        onChange={(e) => setSeriesTheme(e.target.value)}
                        onKeyDown={(e) => e.key === 'Enter' && handleGenerateSeries()}
                        className="flex-1 h-12 bg-black/40 border-white/10 text-white placeholder:text-zinc-600 rounded-xl"
                        disabled={seriesLoading}
                      />
                      <select
                        value={seriesCount}
                        onChange={(e) => setSeriesCount(parseInt(e.target.value))}
                        className="h-12 px-3 bg-black/40 border border-white/10 text-white rounded-xl"
                      >
                        {[3, 5, 7, 10].map(n => (
                          <option key={n} value={n}>{n} videos</option>
                        ))}
                      </select>
                    </div>
                    <Button
                      onClick={handleGenerateSeries}
                      disabled={seriesLoading || !seriesTheme.trim()}
                      className="w-full h-11 bg-gradient-to-r from-violet-600 to-pink-600 hover:from-violet-500 hover:to-pink-500 text-white font-semibold rounded-xl"
                    >
                      {seriesLoading ? (
                        <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> Generating Series...</>
                      ) : (
                        <><Zap className="w-4 h-4 mr-2" /> Generate {seriesCount}-Video Series</>
                      )}
                    </Button>
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>
          </div>
        </div>
      </div>
    </div>
  )
}
