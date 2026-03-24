'use client'

import { useState, useEffect, useCallback } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  Sparkles, Video, Mic, Film, Wand2, ChevronRight,
  LayoutDashboard, FolderPlus, Library, Settings, Zap,
  Loader2, TrendingUp, Plus, X, Play, Pause, Trash2,
  Calendar, BarChart3, Clock, CheckCircle, AlertCircle,
  ArrowRight, RefreshCw, ExternalLink, Download, Upload,
  ChevronDown, Eye, Layers, Volume2
} from 'lucide-react'

const API = '/api/backend'

const VOICES = [
  { id: 'aditya', name: 'Aditya', desc: 'Sharp & Clear', emoji: '🎙️' },
  { id: 'shubh', name: 'Shubh', desc: 'Friendly & Casual', emoji: '😊' },
  { id: 'arvind', name: 'Arvind', desc: 'Professional', emoji: '👔' },
  { id: 'mansi', name: 'Mansi', desc: 'Warm & Engaging', emoji: '🌸' },
  { id: 'amartya', name: 'Amartya', desc: 'Deep & Authoritative', emoji: '🎯' },
]

const SCHEDULES = [
  { id: '3_per_week', label: '3x / Week', desc: 'Every 2-3 days' },
  { id: 'daily', label: 'Daily', desc: 'One per day' },
  { id: '2_per_day', label: '2x / Day', desc: 'Every 12 hours' },
  { id: 'weekly', label: 'Weekly', desc: 'Once per week' },
]

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState('dashboard')
  const [series, setSeries] = useState([])
  const [videos, setVideos] = useState([])
  const [stats, setStats] = useState({})
  const [loading, setLoading] = useState(true)
  const [showCreateSeries, setShowCreateSeries] = useState(false)
  const [showCreateVideo, setShowCreateVideo] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [selectedVideo, setSelectedVideo] = useState(null)

  // Create series form
  const [newSeries, setNewSeries] = useState({
    name: '', topic_niche: '', schedule: '3_per_week', voice: 'aditya', custom_prompt: ''
  })

  // Create video form
  const [videoTopic, setVideoTopic] = useState('')
  const [videoVoice, setVideoVoice] = useState('aditya')

  const fetchAll = useCallback(async () => {
    try {
      const [seriesRes, videosRes, statsRes] = await Promise.all([
        fetch(`${API}/series`),
        fetch(`${API}/videos`),
        fetch(`${API}/series/stats`),
      ])
      if (seriesRes.ok) setSeries(await seriesRes.json())
      if (videosRes.ok) setVideos(await videosRes.json())
      if (statsRes.ok) setStats(await statsRes.json())
    } catch (e) { console.error(e) }
    setLoading(false)
  }, [])

  useEffect(() => { fetchAll() }, [fetchAll])
  useEffect(() => {
    const interval = setInterval(fetchAll, 10000)
    return () => clearInterval(interval)
  }, [fetchAll])

  const createSeries = async () => {
    if (!newSeries.name || !newSeries.topic_niche) return
    try {
      const res = await fetch(`${API}/series`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newSeries)
      })
      if (res.ok) {
        setShowCreateSeries(false)
        setNewSeries({ name: '', topic_niche: '', schedule: '3_per_week', voice: 'aditya', custom_prompt: '' })
        fetchAll()
      }
    } catch (e) { console.error(e) }
  }

  const deleteSeries = async (id) => {
    if (!confirm('Delete this series?')) return
    await fetch(`${API}/series/${id}`, { method: 'DELETE' })
    fetchAll()
  }

  const toggleSeriesStatus = async (s) => {
    const newStatus = s.status === 'active' ? 'paused' : 'active'
    await fetch(`${API}/series/${s.id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: newStatus })
    })
    fetchAll()
  }

  const generateSeriesVideo = async (seriesId) => {
    setGenerating(true)
    try {
      await fetch(`${API}/series/${seriesId}/generate`, { method: 'POST' })
      fetchAll()
    } catch (e) { console.error(e) }
    setGenerating(false)
  }

  const generateVideo = async () => {
    if (!videoTopic.trim()) return
    setGenerating(true)
    try {
      await fetch(`${API}/generate-video`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ topic: videoTopic, voice: videoVoice })
      })
      setShowCreateVideo(false)
      setVideoTopic('')
      fetchAll()
    } catch (e) { console.error(e) }
    setGenerating(false)
  }

  const deleteVideo = async (id) => {
    if (!confirm('Delete this video?')) return
    await fetch(`${API}/videos/${id}`, { method: 'DELETE' })
    fetchAll()
  }

  const completedVideos = videos.filter(v => v.status === 'completed')
  const processingVideos = videos.filter(v => v.status === 'processing')
  const failedVideos = videos.filter(v => v.status === 'failed')

  const tabs = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'series', label: 'Series', icon: Layers },
    { id: 'create', label: 'Create Video', icon: Plus },
    { id: 'library', label: 'Video Library', icon: Library },
  ]

  return (
    <div className="flex h-screen bg-[#0a0a0f] text-white overflow-hidden">
      {/* ── SIDEBAR ── */}
      <aside className="w-64 bg-[#0d0d15] border-r border-white/5 flex flex-col">
        <div className="p-5 border-b border-white/5">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center">
              <Zap className="w-4 h-4 text-white" />
            </div>
            <div>
              <h1 className="text-sm font-bold">AutoShorts</h1>
              <p className="text-[10px] text-white/40">YouTube Automation</p>
            </div>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {tabs.map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all ${
                activeTab === tab.id
                  ? 'bg-violet-500/15 text-violet-300 font-medium'
                  : 'text-white/50 hover:bg-white/5 hover:text-white/80'
              }`}
            >
              <tab.icon className="w-4 h-4" />
              {tab.label}
            </button>
          ))}
        </nav>

        <div className="p-4 border-t border-white/5">
          <div className="bg-gradient-to-r from-violet-500/10 to-fuchsia-500/10 rounded-lg p-3">
            <p className="text-xs text-white/60 mb-1">Videos Created</p>
            <p className="text-2xl font-bold text-violet-300">{completedVideos.length}</p>
          </div>
        </div>
      </aside>

      {/* ── MAIN CONTENT ── */}
      <main className="flex-1 overflow-y-auto">
        {activeTab === 'dashboard' && (
          <DashboardView
            stats={stats} series={series} videos={videos}
            completedVideos={completedVideos} processingVideos={processingVideos}
            failedVideos={failedVideos}
            onCreateSeries={() => { setActiveTab('series'); setShowCreateSeries(true) }}
            onCreateVideo={() => setActiveTab('create')}
            onViewLibrary={() => setActiveTab('library')}
          />
        )}
        {activeTab === 'series' && (
          <SeriesView
            series={series} showCreate={showCreateSeries}
            setShowCreate={setShowCreateSeries} newSeries={newSeries}
            setNewSeries={setNewSeries} createSeries={createSeries}
            deleteSeries={deleteSeries} toggleStatus={toggleSeriesStatus}
            generateVideo={generateSeriesVideo} generating={generating}
          />
        )}
        {activeTab === 'create' && (
          <CreateVideoView
            topic={videoTopic} setTopic={setVideoTopic}
            voice={videoVoice} setVoice={setVideoVoice}
            generating={generating} generateVideo={generateVideo}
            processingVideos={processingVideos}
          />
        )}
        {activeTab === 'library' && (
          <LibraryView
            videos={videos} deleteVideo={deleteVideo}
            selectedVideo={selectedVideo} setSelectedVideo={setSelectedVideo}
          />
        )}
      </main>
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════
//  DASHBOARD VIEW
// ═══════════════════════════════════════════════════════════════

function DashboardView({ stats, series, videos, completedVideos, processingVideos, failedVideos, onCreateSeries, onCreateVideo, onViewLibrary }) {
  const activeSeries = series.filter(s => s.status === 'active')

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="mb-8">
        <h2 className="text-2xl font-bold mb-1">Dashboard</h2>
        <p className="text-white/40 text-sm">Your YouTube automation overview</p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-4 gap-4 mb-8">
        {[
          { label: 'Active Series', value: activeSeries.length, icon: Layers, color: 'violet' },
          { label: 'Videos Created', value: completedVideos.length, icon: Video, color: 'emerald' },
          { label: 'Processing', value: processingVideos.length, icon: Loader2, color: 'amber' },
          { label: 'Failed', value: failedVideos.length, icon: AlertCircle, color: 'red' },
        ].map((stat, i) => (
          <div key={i} className="bg-[#12121a] border border-white/5 rounded-xl p-4">
            <div className="flex items-center justify-between mb-3">
              <stat.icon className={`w-5 h-5 text-${stat.color}-400 ${stat.label === 'Processing' && processingVideos.length > 0 ? 'animate-spin' : ''}`} />
              <span className="text-xs text-white/30 uppercase tracking-wider">{stat.label}</span>
            </div>
            <p className="text-3xl font-bold">{stat.value}</p>
          </div>
        ))}
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-3 gap-4 mb-8">
        <button onClick={onCreateVideo} className="group bg-gradient-to-br from-violet-500/10 to-fuchsia-500/10 border border-violet-500/20 rounded-xl p-5 text-left hover:border-violet-500/40 transition-all">
          <Plus className="w-8 h-8 text-violet-400 mb-3" />
          <h3 className="font-semibold mb-1">Create Video</h3>
          <p className="text-sm text-white/40">Generate a single video from any topic</p>
        </button>
        <button onClick={onCreateSeries} className="group bg-gradient-to-br from-emerald-500/10 to-teal-500/10 border border-emerald-500/20 rounded-xl p-5 text-left hover:border-emerald-500/40 transition-all">
          <FolderPlus className="w-8 h-8 text-emerald-400 mb-3" />
          <h3 className="font-semibold mb-1">New Series</h3>
          <p className="text-sm text-white/40">Auto-generate videos on a topic niche</p>
        </button>
        <button onClick={onViewLibrary} className="group bg-gradient-to-br from-amber-500/10 to-orange-500/10 border border-amber-500/20 rounded-xl p-5 text-left hover:border-amber-500/40 transition-all">
          <Library className="w-8 h-8 text-amber-400 mb-3" />
          <h3 className="font-semibold mb-1">Video Library</h3>
          <p className="text-sm text-white/40">Browse and manage all your videos</p>
        </button>
      </div>

      {/* Recent Videos */}
      <div className="bg-[#12121a] border border-white/5 rounded-xl p-5">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-semibold">Recent Videos</h3>
          <button onClick={onViewLibrary} className="text-xs text-violet-400 hover:text-violet-300">View All →</button>
        </div>
        <div className="space-y-2">
          {videos.slice(0, 5).map(v => (
            <div key={v.id} className="flex items-center justify-between py-2 px-3 rounded-lg hover:bg-white/3">
              <div className="flex items-center gap-3">
                <StatusDot status={v.status} />
                <div>
                  <p className="text-sm font-medium">{v.topic}</p>
                  <p className="text-xs text-white/30">{new Date(v.created_at).toLocaleDateString()}</p>
                </div>
              </div>
              <span className={`text-xs px-2 py-0.5 rounded-full ${
                v.status === 'completed' ? 'bg-emerald-500/15 text-emerald-400' :
                v.status === 'processing' ? 'bg-amber-500/15 text-amber-400' :
                'bg-red-500/15 text-red-400'
              }`}>{v.status}</span>
            </div>
          ))}
          {videos.length === 0 && (
            <p className="text-sm text-white/30 text-center py-4">No videos yet. Create your first!</p>
          )}
        </div>
      </div>
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════
//  SERIES VIEW
// ═══════════════════════════════════════════════════════════════

function SeriesView({ series, showCreate, setShowCreate, newSeries, setNewSeries, createSeries, deleteSeries, toggleStatus, generateVideo, generating }) {
  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h2 className="text-2xl font-bold mb-1">Series</h2>
          <p className="text-white/40 text-sm">Auto-generate video series on any topic</p>
        </div>
        <Button onClick={() => setShowCreate(!showCreate)}
          className="bg-violet-600 hover:bg-violet-500 text-white gap-2">
          <Plus className="w-4 h-4" /> New Series
        </Button>
      </div>

      {/* Create Series Form */}
      {showCreate && (
        <div className="bg-[#12121a] border border-violet-500/20 rounded-xl p-6 mb-6">
          <h3 className="text-lg font-semibold mb-4">Create New Series</h3>
          <div className="grid grid-cols-2 gap-4 mb-4">
            <div>
              <label className="text-xs text-white/40 mb-1 block">Series Name</label>
              <Input
                value={newSeries.name}
                onChange={e => setNewSeries({...newSeries, name: e.target.value})}
                placeholder="e.g., Space Facts, Food Science"
                className="bg-[#1a1a25] border-white/10"
              />
            </div>
            <div>
              <label className="text-xs text-white/40 mb-1 block">Topic Niche</label>
              <Input
                value={newSeries.topic_niche}
                onChange={e => setNewSeries({...newSeries, topic_niche: e.target.value})}
                placeholder="e.g., Amazing space facts, Indian food origins"
                className="bg-[#1a1a25] border-white/10"
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4 mb-4">
            <div>
              <label className="text-xs text-white/40 mb-1 block">Posting Schedule</label>
              <div className="grid grid-cols-2 gap-2">
                {SCHEDULES.map(s => (
                  <button key={s.id}
                    onClick={() => setNewSeries({...newSeries, schedule: s.id})}
                    className={`p-2 rounded-lg border text-xs text-left transition-all ${
                      newSeries.schedule === s.id
                        ? 'border-violet-500 bg-violet-500/10 text-violet-300'
                        : 'border-white/10 text-white/50 hover:border-white/20'
                    }`}>
                    <p className="font-medium">{s.label}</p>
                    <p className="text-white/30 mt-0.5">{s.desc}</p>
                  </button>
                ))}
              </div>
            </div>
            <div>
              <label className="text-xs text-white/40 mb-1 block">Voice</label>
              <div className="grid grid-cols-1 gap-1.5 max-h-[140px] overflow-y-auto">
                {VOICES.map(v => (
                  <button key={v.id}
                    onClick={() => setNewSeries({...newSeries, voice: v.id})}
                    className={`flex items-center gap-2 p-2 rounded-lg border text-xs transition-all ${
                      newSeries.voice === v.id
                        ? 'border-violet-500 bg-violet-500/10 text-violet-300'
                        : 'border-white/10 text-white/50 hover:border-white/20'
                    }`}>
                    <span>{v.emoji}</span>
                    <span className="font-medium">{v.name}</span>
                    <span className="text-white/30">— {v.desc}</span>
                  </button>
                ))}
              </div>
            </div>
          </div>
          <div className="mb-4">
            <label className="text-xs text-white/40 mb-1 block">Custom Prompt (optional)</label>
            <textarea
              value={newSeries.custom_prompt}
              onChange={e => setNewSeries({...newSeries, custom_prompt: e.target.value})}
              placeholder="Custom instructions for AI topic generation..."
              className="w-full bg-[#1a1a25] border border-white/10 rounded-lg p-3 text-sm text-white resize-none h-20 focus:outline-none focus:border-violet-500/50"
            />
          </div>
          <div className="flex gap-3">
            <Button onClick={createSeries} className="bg-violet-600 hover:bg-violet-500">
              Create Series
            </Button>
            <Button onClick={() => setShowCreate(false)} variant="outline" className="border-white/10 text-white/60">
              Cancel
            </Button>
          </div>
        </div>
      )}

      {/* Series List */}
      <div className="space-y-3">
        {series.map(s => (
          <div key={s.id} className="bg-[#12121a] border border-white/5 rounded-xl p-5 hover:border-white/10 transition-all">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                  s.status === 'active' ? 'bg-emerald-500/15' : 'bg-white/5'
                }`}>
                  <Layers className={`w-5 h-5 ${s.status === 'active' ? 'text-emerald-400' : 'text-white/30'}`} />
                </div>
                <div>
                  <h4 className="font-semibold">{s.name}</h4>
                  <p className="text-xs text-white/40">{s.topic_niche}</p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <div className="text-right mr-4">
                  <p className="text-sm font-medium">{s.total_videos || 0} videos</p>
                  <p className="text-xs text-white/30">
                    {SCHEDULES.find(sc => sc.id === s.schedule)?.label || s.schedule}
                  </p>
                </div>
                <Button size="sm" variant="outline"
                  className="border-white/10 text-white/60 hover:text-white text-xs"
                  onClick={() => toggleStatus(s)}>
                  {s.status === 'active' ? <Pause className="w-3 h-3 mr-1" /> : <Play className="w-3 h-3 mr-1" />}
                  {s.status === 'active' ? 'Pause' : 'Resume'}
                </Button>
                <Button size="sm" onClick={() => generateVideo(s.id)}
                  disabled={generating}
                  className="bg-violet-600 hover:bg-violet-500 text-xs">
                  {generating ? <Loader2 className="w-3 h-3 animate-spin mr-1" /> : <Zap className="w-3 h-3 mr-1" />}
                  Generate Now
                </Button>
                <button onClick={() => deleteSeries(s.id)} className="text-white/20 hover:text-red-400 p-1">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>
        ))}
        {series.length === 0 && !showCreate && (
          <div className="text-center py-16 text-white/30">
            <Layers className="w-12 h-12 mx-auto mb-4 opacity-30" />
            <p className="text-lg mb-2">No series yet</p>
            <p className="text-sm mb-4">Create your first series to start auto-generating videos</p>
            <Button onClick={() => setShowCreate(true)} className="bg-violet-600 hover:bg-violet-500">
              <Plus className="w-4 h-4 mr-2" /> Create Series
            </Button>
          </div>
        )}
      </div>
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════
//  CREATE VIDEO VIEW
// ═══════════════════════════════════════════════════════════════

function CreateVideoView({ topic, setTopic, voice, setVoice, generating, generateVideo, processingVideos }) {
  const [suggestions, setSuggestions] = useState([])
  const [loadingSuggestions, setLoadingSuggestions] = useState(false)

  const fetchSuggestions = async () => {
    setLoadingSuggestions(true)
    try {
      const res = await fetch(`${API}/suggest-topics`)
      if (res.ok) {
        const data = await res.json()
        setSuggestions(data.topics || [])
      }
    } catch (e) { console.error(e) }
    setLoadingSuggestions(false)
  }

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <div className="mb-8">
        <h2 className="text-2xl font-bold mb-1">Create Video</h2>
        <p className="text-white/40 text-sm">Generate a professional faceless YouTube Short</p>
      </div>

      {/* Processing indicator */}
      {processingVideos.length > 0 && (
        <div className="bg-amber-500/10 border border-amber-500/20 rounded-xl p-4 mb-6 flex items-center gap-3">
          <Loader2 className="w-5 h-5 text-amber-400 animate-spin" />
          <div>
            <p className="text-sm font-medium text-amber-300">
              {processingVideos.length} video{processingVideos.length > 1 ? 's' : ''} currently processing
            </p>
            <p className="text-xs text-amber-400/60">
              {processingVideos.map(v => v.topic).join(', ')}
            </p>
          </div>
        </div>
      )}

      <div className="bg-[#12121a] border border-white/5 rounded-xl p-8">
        {/* Topic Input */}
        <div className="mb-6">
          <label className="text-sm font-medium mb-2 block">Topic</label>
          <div className="flex gap-3">
            <Input
              value={topic}
              onChange={e => setTopic(e.target.value)}
              placeholder="Enter any topic... e.g., Black Holes, Pyramids, Coffee"
              className="flex-1 bg-[#1a1a25] border-white/10 h-12 text-base"
              onKeyDown={e => e.key === 'Enter' && generateVideo()}
            />
            <Button onClick={fetchSuggestions} variant="outline"
              disabled={loadingSuggestions}
              className="border-white/10 text-white/60 hover:text-white h-12">
              {loadingSuggestions ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              <span className="ml-2">Suggest</span>
            </Button>
          </div>

          {suggestions.length > 0 && (
            <div className="flex flex-wrap gap-2 mt-3">
              {suggestions.map((s, i) => (
                <button key={i} onClick={() => setTopic(s)}
                  className="px-3 py-1.5 rounded-full bg-violet-500/10 border border-violet-500/20 text-xs text-violet-300 hover:bg-violet-500/20 transition-all">
                  {s}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Voice Selection */}
        <div className="mb-8">
          <label className="text-sm font-medium mb-2 block">Voice</label>
          <div className="grid grid-cols-5 gap-2">
            {VOICES.map(v => (
              <button key={v.id}
                onClick={() => setVoice(v.id)}
                className={`p-3 rounded-lg border text-center transition-all ${
                  voice === v.id
                    ? 'border-violet-500 bg-violet-500/10'
                    : 'border-white/10 hover:border-white/20'
                }`}>
                <span className="text-xl block mb-1">{v.emoji}</span>
                <p className="text-xs font-medium">{v.name}</p>
                <p className="text-[10px] text-white/30">{v.desc}</p>
              </button>
            ))}
          </div>
        </div>

        {/* Generate Button */}
        <Button onClick={generateVideo} disabled={!topic.trim() || generating}
          className="w-full h-14 bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 text-lg font-semibold">
          {generating ? (
            <><Loader2 className="w-5 h-5 animate-spin mr-2" /> Generating...</>
          ) : (
            <><Wand2 className="w-5 h-5 mr-2" /> Generate Video</>
          )}
        </Button>

        {/* Pipeline Info */}
        <div className="flex items-center justify-center gap-6 mt-6 text-white/30">
          {[
            { icon: Sparkles, label: 'AI Script' },
            { icon: Mic, label: 'Hindi Voice' },
            { icon: Film, label: 'Stock Images' },
            { icon: Wand2, label: 'Video Render' },
          ].map((step, i) => (
            <div key={i} className="flex items-center gap-1.5 text-xs">
              <step.icon className="w-3.5 h-3.5" />
              <span>{step.label}</span>
              {i < 3 && <ArrowRight className="w-3 h-3 ml-2" />}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════
//  LIBRARY VIEW
// ═══════════════════════════════════════════════════════════════

function LibraryView({ videos, deleteVideo, selectedVideo, setSelectedVideo }) {
  const [filter, setFilter] = useState('all')
  const filtered = filter === 'all' ? videos :
    videos.filter(v => v.status === filter)

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold mb-1">Video Library</h2>
          <p className="text-white/40 text-sm">{videos.length} total videos</p>
        </div>
        <div className="flex gap-2">
          {['all', 'completed', 'processing', 'failed'].map(f => (
            <button key={f} onClick={() => setFilter(f)}
              className={`px-3 py-1.5 rounded-lg text-xs capitalize transition-all ${
                filter === f ? 'bg-violet-500/15 text-violet-300' : 'text-white/40 hover:text-white/60'
              }`}>
              {f} {f !== 'all' && `(${videos.filter(v => v.status === f).length})`}
            </button>
          ))}
        </div>
      </div>

      {/* Video Grid */}
      <div className="grid grid-cols-3 gap-4">
        {filtered.map(v => (
          <div key={v.id} className="bg-[#12121a] border border-white/5 rounded-xl overflow-hidden hover:border-white/10 transition-all group">
            {/* Thumbnail / Preview */}
            <div className="aspect-[9/16] max-h-[280px] bg-gradient-to-b from-[#1a1a25] to-[#0d0d15] relative overflow-hidden">
              {v.status === 'completed' && v.video_url ? (
                <div className="absolute inset-0 flex items-center justify-center">
                  <button onClick={() => setSelectedVideo(v)}
                    className="w-14 h-14 rounded-full bg-white/10 backdrop-blur flex items-center justify-center hover:bg-white/20 transition-all">
                    <Play className="w-6 h-6 text-white ml-1" />
                  </button>
                </div>
              ) : v.status === 'processing' ? (
                <div className="absolute inset-0 flex flex-col items-center justify-center">
                  <Loader2 className="w-8 h-8 text-violet-400 animate-spin mb-2" />
                  <p className="text-xs text-white/40">Generating...</p>
                </div>
              ) : (
                <div className="absolute inset-0 flex flex-col items-center justify-center">
                  <AlertCircle className="w-8 h-8 text-red-400 mb-2" />
                  <p className="text-xs text-red-400/60">Failed</p>
                </div>
              )}
            </div>

            {/* Info */}
            <div className="p-3">
              <div className="flex items-center justify-between mb-1">
                <h4 className="text-sm font-medium truncate flex-1">{v.topic}</h4>
                <StatusDot status={v.status} />
              </div>
              <p className="text-xs text-white/30 mb-2">
                {new Date(v.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}
              </p>
              <div className="flex gap-1.5">
                {v.status === 'completed' && v.video_url && (
                  <a href={v.video_url} download
                    className="flex-1 text-center px-2 py-1 rounded text-xs bg-white/5 text-white/50 hover:text-white hover:bg-white/10 transition-all">
                    <Download className="w-3 h-3 inline mr-1" />Download
                  </a>
                )}
                <button onClick={() => deleteVideo(v.id)}
                  className="px-2 py-1 rounded text-xs bg-white/5 text-white/30 hover:text-red-400 hover:bg-red-500/10 transition-all">
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {filtered.length === 0 && (
        <div className="text-center py-16 text-white/30">
          <Video className="w-12 h-12 mx-auto mb-4 opacity-30" />
          <p>No videos found</p>
        </div>
      )}

      {/* Video Player Modal */}
      {selectedVideo && (
        <VideoPlayerModal video={selectedVideo} onClose={() => setSelectedVideo(null)} />
      )}
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════
//  VIDEO PLAYER MODAL
// ═══════════════════════════════════════════════════════════════

function VideoPlayerModal({ video, onClose }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm"
      onClick={onClose}>
      <div className="bg-[#12121a] rounded-2xl overflow-hidden max-w-sm w-full mx-4 border border-white/10"
        onClick={e => e.stopPropagation()}>
        <div className="flex items-center justify-between p-4 border-b border-white/5">
          <h3 className="font-semibold text-sm truncate">{video.topic}</h3>
          <button onClick={onClose} className="text-white/40 hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="aspect-[9/16] bg-black">
          <video
            src={video.video_url}
            controls
            autoPlay
            className="w-full h-full object-contain"
          />
        </div>
        <div className="p-4 flex gap-2">
          <a href={video.video_url} download
            className="flex-1 text-center px-3 py-2 rounded-lg bg-violet-600 hover:bg-violet-500 text-sm font-medium transition-all">
            <Download className="w-4 h-4 inline mr-1" /> Download
          </a>
        </div>
      </div>
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════
//  COMPONENTS
// ═══════════════════════════════════════════════════════════════

function StatusDot({ status }) {
  const colors = {
    completed: 'bg-emerald-400',
    processing: 'bg-amber-400 animate-pulse',
    failed: 'bg-red-400',
  }
  return <div className={`w-2 h-2 rounded-full ${colors[status] || 'bg-white/20'}`} />
}
