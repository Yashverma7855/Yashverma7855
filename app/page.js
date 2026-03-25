'use client'

import React, { useState, useEffect, useCallback, useRef } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  Sparkles, Video, Mic, Film, Wand2, ChevronRight,
  LayoutDashboard, FolderPlus, Library, Settings, Zap,
  Loader2, TrendingUp, Plus, X, Play, Pause, Trash2,
  Calendar, BarChart3, Clock, CheckCircle, AlertCircle,
  ArrowRight, RefreshCw, ExternalLink, Download, Upload,
  ChevronDown, Eye, Layers, Volume2, Shield, Send,
  Youtube, FileText, Tag, Edit3, Check, Search
} from 'lucide-react'

const API = '/api/backend'

const VOICES = [
  { id: 'shubh', name: 'Shubh', desc: 'Friendly Male', emoji: '😊', gender: 'M' },
  { id: 'aditya', name: 'Aditya', desc: 'Sharp & Clear', emoji: '🎙️', gender: 'M' },
  { id: 'arvind', name: 'Arvind', desc: 'Professional', emoji: '👔', gender: 'M' },
  { id: 'amartya', name: 'Amartya', desc: 'Deep Voice', emoji: '🎯', gender: 'M' },
  { id: 'ritu', name: 'Ritu', desc: 'Warm Female', emoji: '🌸', gender: 'F' },
  { id: 'mansi', name: 'Mansi', desc: 'Engaging', emoji: '✨', gender: 'F' },
]

const SCHEDULES = [
  { id: 'daily', label: 'Daily', desc: 'Every 24h' },
  { id: '3_per_week', label: '3x / Week', desc: 'Mon, Wed, Fri' },
  { id: '2_per_day', label: '2x / Day', desc: 'Every 12h' },
  { id: 'weekly', label: 'Weekly', desc: 'Once / week' },
]

// ═══════════════════════════════════════════════════════════════
//  MAIN APP
// ═══════════════════════════════════════════════════════════════

export default function LogicLabApp() {
  const [activeTab, setActiveTab] = useState('dashboard')
  const [series, setSeries] = useState([])
  const [videos, setVideos] = useState([])
  const [stats, setStats] = useState({})
  const [ytStatus, setYtStatus] = useState({})
  const [loading, setLoading] = useState(true)
  const [showCreateSeries, setShowCreateSeries] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [selectedVideo, setSelectedVideo] = useState(null)
  const [schedulerStatus, setSchedulerStatus] = useState({ running: false, jobs: [] })
  const [schedulerLog, setSchedulerLog] = useState([])

  const [newSeries, setNewSeries] = useState({
    name: '', topic_niche: '', schedule: 'daily', voice: 'shubh', master_prompt: ''
  })
  const [videoTopic, setVideoTopic] = useState('')
  const [videoVoice, setVideoVoice] = useState('shubh')

  const fetchAll = useCallback(async () => {
    try {
      const [seriesRes, videosRes, statsRes, ytRes] = await Promise.all([
        fetch(`${API}/series`),
        fetch(`${API}/videos`),
        fetch(`${API}/series/stats`),
        fetch(`${API}/youtube/status`).catch(() => null),
      ])
      if (seriesRes.ok) setSeries(await seriesRes.json())
      if (videosRes.ok) {
        const vids = await videosRes.json()
        setVideos(Array.isArray(vids) ? vids : [])
      }
      if (statsRes.ok) setStats(await statsRes.json())
      if (ytRes && ytRes.ok) setYtStatus(await ytRes.json())

      // Fetch scheduler data
      try {
        const [schStatusRes, schLogRes] = await Promise.all([
          fetch(`${API}/scheduler/status`),
          fetch(`${API}/scheduler/log`),
        ])
        if (schStatusRes.ok) setSchedulerStatus(await schStatusRes.json())
        if (schLogRes.ok) setSchedulerLog(await schLogRes.json())
      } catch {}
    } catch (e) { console.error(e) }
    setLoading(false)
  }, [])

  useEffect(() => { fetchAll() }, [fetchAll])
  useEffect(() => {
    const interval = setInterval(fetchAll, 8000)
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
        setNewSeries({ name: '', topic_niche: '', schedule: 'daily', voice: 'shubh', master_prompt: '' })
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
      setVideoTopic('')
      fetchAll()
    } catch (e) { console.error(e) }
    setGenerating(false)
  }

  const deleteVideo = async (id) => {
    if (!confirm('Delete this video?')) return
    await fetch(`${API}/videos/${id}`, { method: 'DELETE' })
    if (selectedVideo && selectedVideo.id === id) setSelectedVideo(null)
    fetchAll()
  }

  const completedVideos = videos.filter(v => v.status === 'completed')
  const processingVideos = videos.filter(v => v.status === 'processing')
  const failedVideos = videos.filter(v => v.status === 'failed')

  const tabs = [
    { id: 'dashboard', label: 'Command Center', icon: LayoutDashboard },
    { id: 'review', label: 'Review Queue', icon: Eye, badge: completedVideos.filter(v => !v.youtube_url).length },
    { id: 'schedule', label: 'Auto-Pilot', icon: Calendar, badge: schedulerStatus.running ? 0 : -1 },
    { id: 'series', label: 'Series', icon: Layers },
    { id: 'create', label: 'Generate', icon: Zap },
    { id: 'library', label: 'All Videos', icon: Library },
  ]

  if (loading) return (
    <div className="flex h-screen bg-[#08090d] items-center justify-center">
      <div className="text-center">
        <div className="w-12 h-12 mx-auto mb-3 border-2 border-cyan-500/30 border-t-cyan-500 rounded-full animate-spin" />
        <p className="text-cyan-400/60 text-sm tracking-wider">LOGIC LAB INITIALIZING...</p>
      </div>
    </div>
  )

  return (
    <div className="flex h-screen bg-[#08090d] text-white overflow-hidden">
      {/* ── SIDEBAR ── */}
      <aside className="w-60 bg-[#0b0c12] border-r border-cyan-500/10 flex flex-col">
        <div className="p-4 border-b border-cyan-500/10">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg shadow-cyan-500/20">
              <Zap className="w-4.5 h-4.5 text-white" />
            </div>
            <div>
              <h1 className="text-sm font-bold tracking-wide bg-gradient-to-r from-cyan-400 to-blue-400 bg-clip-text text-transparent">Logic Lab</h1>
              <p className="text-[9px] text-white/30 tracking-widest uppercase">@LogicLabAI</p>
            </div>
          </div>
        </div>

        <nav className="flex-1 p-2 space-y-0.5 mt-1">
          {tabs.map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs transition-all ${
                activeTab === tab.id
                  ? 'bg-cyan-500/10 text-cyan-300 font-medium border border-cyan-500/20'
                  : 'text-white/40 hover:bg-white/3 hover:text-white/60'
              }`}
            >
              <div className="flex items-center gap-2.5">
                <tab.icon className="w-3.5 h-3.5" />
                {tab.label}
              </div>
              {tab.badge > 0 && (
                <span className="bg-cyan-500/20 text-cyan-400 text-[10px] px-1.5 py-0.5 rounded-full font-medium min-w-[18px] text-center">
                  {tab.badge}
                </span>
              )}
              {tab.badge === -1 && (
                <span className="bg-amber-500/20 text-amber-400 text-[9px] px-1 py-0.5 rounded-full">OFF</span>
              )}
            </button>
          ))}
        </nav>

        {/* YouTube Status */}
        <div className="p-3 border-t border-cyan-500/10">
          <YouTubeConnect ytStatus={ytStatus} fetchAll={fetchAll} />
        </div>

        {/* Stats */}
        <div className="p-3 border-t border-cyan-500/10">
          <div className="grid grid-cols-2 gap-2">
            <div className="bg-[#0e0f16] rounded-lg p-2 text-center border border-white/5">
              <p className="text-lg font-bold text-cyan-400">{completedVideos.length}</p>
              <p className="text-[9px] text-white/30">Ready</p>
            </div>
            <div className="bg-[#0e0f16] rounded-lg p-2 text-center border border-white/5">
              <p className="text-lg font-bold text-amber-400">{processingVideos.length}</p>
              <p className="text-[9px] text-white/30">In Lab</p>
            </div>
          </div>
        </div>
      </aside>

      {/* ── MAIN CONTENT ── */}
      <main className="flex-1 overflow-y-auto bg-[#08090d]">
        {activeTab === 'dashboard' && (
          <DashboardView
            stats={stats} series={series} videos={videos}
            completedVideos={completedVideos} processingVideos={processingVideos}
            failedVideos={failedVideos} ytStatus={ytStatus}
            onCreateSeries={() => { setActiveTab('series'); setShowCreateSeries(true) }}
            onCreateVideo={() => setActiveTab('create')}
            onViewLibrary={() => setActiveTab('library')}
            onReview={() => setActiveTab('review')}
          />
        )}
        {activeTab === 'review' && (
          <ReviewQueueView
            videos={completedVideos} ytStatus={ytStatus}
            deleteVideo={deleteVideo} fetchAll={fetchAll}
          />
        )}
        {activeTab === 'schedule' && (
          <ScheduleView
            schedulerStatus={schedulerStatus}
            schedulerLog={schedulerLog}
            series={series}
            fetchAll={fetchAll}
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

function DashboardView({ stats, series, videos, completedVideos, processingVideos, failedVideos, ytStatus, onCreateSeries, onCreateVideo, onViewLibrary, onReview }) {
  const activeSeries = series.filter(s => s.status === 'active')
  const pendingReview = completedVideos.filter(v => !v.youtube_url)

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="mb-6">
        <h2 className="text-xl font-bold mb-0.5 tracking-wide">Command Center</h2>
        <p className="text-white/30 text-xs tracking-wide">Logic Lab Engine Status</p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-5 gap-3 mb-6">
        {[
          { label: 'Active Series', value: activeSeries.length, icon: Layers, color: 'cyan' },
          { label: 'Videos Ready', value: completedVideos.length, icon: Video, color: 'emerald' },
          { label: 'Processing', value: processingVideos.length, icon: Loader2, color: 'amber', spin: processingVideos.length > 0 },
          { label: 'Review Queue', value: pendingReview.length, icon: Eye, color: 'blue' },
          { label: 'Failed', value: failedVideos.length, icon: AlertCircle, color: 'red' },
        ].map((stat, i) => (
          <div key={i} className="bg-[#0d0e14] border border-white/5 rounded-xl p-3.5 hover:border-cyan-500/10 transition-all">
            <div className="flex items-center justify-between mb-2">
              <stat.icon className={`w-4 h-4 text-${stat.color}-400 ${stat.spin ? 'animate-spin' : ''}`} />
              <span className="text-[9px] text-white/25 uppercase tracking-wider">{stat.label}</span>
            </div>
            <p className="text-2xl font-bold">{stat.value}</p>
          </div>
        ))}
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-4 gap-3 mb-6">
        <button onClick={onCreateVideo} className="group bg-gradient-to-br from-cyan-500/5 to-blue-500/5 border border-cyan-500/10 rounded-xl p-4 text-left hover:border-cyan-500/30 transition-all">
          <Zap className="w-6 h-6 text-cyan-400 mb-2" />
          <h3 className="text-sm font-semibold mb-0.5">Generate</h3>
          <p className="text-[10px] text-white/30">Create a new video</p>
        </button>
        <button onClick={onCreateSeries} className="group bg-gradient-to-br from-emerald-500/5 to-teal-500/5 border border-emerald-500/10 rounded-xl p-4 text-left hover:border-emerald-500/30 transition-all">
          <FolderPlus className="w-6 h-6 text-emerald-400 mb-2" />
          <h3 className="text-sm font-semibold mb-0.5">New Series</h3>
          <p className="text-[10px] text-white/30">Auto-pilot content</p>
        </button>
        <button onClick={onReview} className="group bg-gradient-to-br from-blue-500/5 to-indigo-500/5 border border-blue-500/10 rounded-xl p-4 text-left hover:border-blue-500/30 transition-all relative">
          <Eye className="w-6 h-6 text-blue-400 mb-2" />
          <h3 className="text-sm font-semibold mb-0.5">Review Queue</h3>
          <p className="text-[10px] text-white/30">Preview & approve</p>
          {pendingReview.length > 0 && (
            <span className="absolute top-3 right-3 bg-cyan-500 text-[9px] text-white px-1.5 py-0.5 rounded-full font-bold">{pendingReview.length}</span>
          )}
        </button>
        <button onClick={onViewLibrary} className="group bg-gradient-to-br from-amber-500/5 to-orange-500/5 border border-amber-500/10 rounded-xl p-4 text-left hover:border-amber-500/30 transition-all">
          <Library className="w-6 h-6 text-amber-400 mb-2" />
          <h3 className="text-sm font-semibold mb-0.5">Library</h3>
          <p className="text-[10px] text-white/30">All videos</p>
        </button>
      </div>

      {/* Processing Activity */}
      {processingVideos.length > 0 && (
        <div className="bg-amber-500/5 border border-amber-500/15 rounded-xl p-4 mb-6">
          <div className="flex items-center gap-2 mb-2">
            <Loader2 className="w-4 h-4 text-amber-400 animate-spin" />
            <span className="text-xs font-semibold text-amber-300">Lab Active — {processingVideos.length} video{processingVideos.length > 1 ? 's' : ''} in pipeline</span>
          </div>
          {processingVideos.map(v => (
            <div key={v.id} className="flex items-center gap-2 py-1">
              <div className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />
              <span className="text-xs text-white/50">{v.topic}</span>
            </div>
          ))}
        </div>
      )}

      {/* Recent Videos */}
      <div className="bg-[#0d0e14] border border-white/5 rounded-xl p-4">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold">Recent Output</h3>
          <button onClick={onViewLibrary} className="text-[10px] text-cyan-400 hover:text-cyan-300">View All →</button>
        </div>
        <div className="space-y-1">
          {videos.slice(0, 6).map(v => (
            <div key={v.id} className="flex items-center justify-between py-1.5 px-2 rounded-lg hover:bg-white/2">
              <div className="flex items-center gap-2.5">
                <StatusDot status={v.status} />
                <div>
                  <p className="text-xs font-medium">{v.topic}</p>
                  <p className="text-[10px] text-white/20">{new Date(v.created_at).toLocaleDateString()}</p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {v.youtube_url && <Youtube className="w-3 h-3 text-red-400" />}
                <StatusBadge status={v.status} />
              </div>
            </div>
          ))}
          {videos.length === 0 && (
            <p className="text-xs text-white/20 text-center py-6">No videos yet. Generate your first one!</p>
          )}
        </div>
      </div>
    </div>
  )
}


// ═══════════════════════════════════════════════════════════════
//  REVIEW QUEUE VIEW
// ═══════════════════════════════════════════════════════════════

function ReviewQueueView({ videos, ytStatus, deleteVideo, fetchAll }) {
  const pendingReview = videos.filter(v => !v.youtube_url)
  const uploaded = videos.filter(v => v.youtube_url)
  const [selected, setSelected] = useState(null)
  const [seo, setSeo] = useState({})
  const [uploading, setUploading] = useState(false)
  const [editMode, setEditMode] = useState(false)
  const [loadingSeo, setLoadingSeo] = useState(false)

  // Load SEO data when a video is selected
  const selectVideo = async (video) => {
    setSelected(video)
    setEditMode(false)
    setLoadingSeo(true)
    try {
      const res = await fetch(`${API}/videos/${video.id}/seo`)
      if (res.ok) {
        const data = await res.json()
        setSeo({
          title: data.title || video.topic,
          description: data.description || '',
          tags: data.tags || '',
        })
      } else {
        setSeo({ title: video.topic, description: '', tags: '' })
      }
    } catch {
      setSeo({ title: video.topic, description: '', tags: '' })
    }
    setLoadingSeo(false)
  }

  const uploadToYoutube = async () => {
    if (!selected || !ytStatus.authenticated) return
    setUploading(true)
    try {
      const res = await fetch(`${API}/youtube/upload`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          video_id: selected.id,
          title: seo.title,
          description: seo.description,
          tags: seo.tags,
          privacy: 'unlisted',
        })
      })
      if (res.ok) {
        setTimeout(() => {
          fetchAll()
          setSelected(null)
          setUploading(false)
        }, 3000)
      } else {
        setUploading(false)
        alert('Upload failed. Check YouTube connection.')
      }
    } catch {
      setUploading(false)
    }
  }

  return (
    <div className="p-6 max-w-7xl mx-auto">
      <div className="mb-6">
        <h2 className="text-xl font-bold mb-0.5 tracking-wide">Review Queue</h2>
        <p className="text-white/30 text-xs">Preview, edit metadata, and approve videos for YouTube upload</p>
      </div>

      <div className="flex gap-5">
        {/* Left: Video List */}
        <div className="w-80 flex-shrink-0">
          <div className="mb-3">
            <h3 className="text-xs font-semibold text-cyan-400/80 tracking-wider uppercase mb-2">
              Pending Review ({pendingReview.length})
            </h3>
            <div className="space-y-1.5">
              {pendingReview.map(v => (
                <button
                  key={v.id}
                  onClick={() => selectVideo(v)}
                  className={`w-full text-left p-3 rounded-xl border transition-all ${
                    selected?.id === v.id
                      ? 'bg-cyan-500/10 border-cyan-500/30'
                      : 'bg-[#0d0e14] border-white/5 hover:border-white/10'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <p className="text-xs font-medium truncate flex-1 mr-2">{v.topic}</p>
                    <StatusBadge status="ready" />
                  </div>
                  <p className="text-[10px] text-white/25">{new Date(v.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}</p>
                </button>
              ))}
              {pendingReview.length === 0 && (
                <div className="text-center py-8">
                  <CheckCircle className="w-8 h-8 text-emerald-400/30 mx-auto mb-2" />
                  <p className="text-xs text-white/25">All caught up!</p>
                </div>
              )}
            </div>
          </div>

          {uploaded.length > 0 && (
            <div>
              <h3 className="text-xs font-semibold text-emerald-400/80 tracking-wider uppercase mb-2">
                Uploaded ({uploaded.length})
              </h3>
              <div className="space-y-1.5">
                {uploaded.slice(0, 5).map(v => (
                  <div key={v.id} className="flex items-center justify-between p-2.5 bg-[#0d0e14] border border-white/5 rounded-lg">
                    <div className="flex items-center gap-2">
                      <Youtube className="w-3 h-3 text-red-400" />
                      <p className="text-[10px] text-white/50 truncate max-w-[160px]">{v.topic}</p>
                    </div>
                    <a href={v.youtube_url} target="_blank" rel="noopener noreferrer" className="text-[10px] text-cyan-400 hover:text-cyan-300">
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right: Preview + Metadata Editor */}
        <div className="flex-1">
          {selected ? (
            <div className="bg-[#0d0e14] border border-white/5 rounded-xl overflow-hidden">
              {/* Video Player */}
              <div className="bg-black aspect-video max-h-[360px] relative">
                <video
                  key={selected.id}
                  src={selected.video_url}
                  controls
                  className="w-full h-full object-contain"
                />
              </div>

              {/* Metadata Editor */}
              <div className="p-5">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-sm font-semibold">Video Metadata</h3>
                  <button
                    onClick={() => setEditMode(!editMode)}
                    className="flex items-center gap-1.5 text-[10px] text-cyan-400 hover:text-cyan-300"
                  >
                    <Edit3 className="w-3 h-3" />
                    {editMode ? 'Done Editing' : 'Edit'}
                  </button>
                </div>

                {loadingSeo ? (
                  <div className="flex items-center gap-2 py-4">
                    <Loader2 className="w-4 h-4 text-cyan-400 animate-spin" />
                    <span className="text-xs text-white/40">Generating SEO metadata...</span>
                  </div>
                ) : (
                  <div className="space-y-3">
                    <div>
                      <label className="text-[10px] text-white/30 uppercase tracking-wider mb-1 block">Title</label>
                      {editMode ? (
                        <Input
                          value={seo.title || ''}
                          onChange={e => setSeo({...seo, title: e.target.value})}
                          className="bg-[#12131a] border-white/10 text-sm h-9"
                          maxLength={100}
                        />
                      ) : (
                        <p className="text-sm font-medium px-3 py-1.5 bg-[#12131a] rounded-lg border border-white/5">{seo.title || 'No title'}</p>
                      )}
                    </div>

                    <div>
                      <label className="text-[10px] text-white/30 uppercase tracking-wider mb-1 block">Description</label>
                      {editMode ? (
                        <textarea
                          value={seo.description || ''}
                          onChange={e => setSeo({...seo, description: e.target.value})}
                          className="w-full bg-[#12131a] border border-white/10 rounded-lg p-2.5 text-xs text-white resize-none h-24 focus:outline-none focus:border-cyan-500/30"
                          maxLength={5000}
                        />
                      ) : (
                        <p className="text-xs text-white/60 px-3 py-2 bg-[#12131a] rounded-lg border border-white/5 min-h-[60px] whitespace-pre-wrap">{seo.description || 'No description'}</p>
                      )}
                    </div>

                    <div>
                      <label className="text-[10px] text-white/30 uppercase tracking-wider mb-1 block">Tags (comma-separated)</label>
                      {editMode ? (
                        <Input
                          value={seo.tags || ''}
                          onChange={e => setSeo({...seo, tags: e.target.value})}
                          className="bg-[#12131a] border-white/10 text-xs h-9"
                          placeholder="#shorts, hindi, facts"
                        />
                      ) : (
                        <div className="flex flex-wrap gap-1 px-3 py-2 bg-[#12131a] rounded-lg border border-white/5 min-h-[32px]">
                          {(seo.tags || '').split(',').filter(Boolean).map((tag, i) => (
                            <span key={i} className="px-2 py-0.5 bg-cyan-500/10 text-cyan-400 text-[10px] rounded-full">{tag.trim()}</span>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {/* Action Buttons */}
                <div className="flex items-center gap-3 mt-5 pt-4 border-t border-white/5">
                  {ytStatus.authenticated ? (
                    <Button
                      onClick={uploadToYoutube}
                      disabled={uploading || !seo.title}
                      className="flex-1 h-10 bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-sm font-semibold gap-2"
                    >
                      {uploading ? (
                        <><Loader2 className="w-4 h-4 animate-spin" /> Uploading to YouTube...</>
                      ) : (
                        <><Upload className="w-4 h-4" /> Approve & Upload (Unlisted)</>
                      )}
                    </Button>
                  ) : (
                    <Button
                      onClick={async () => {
                        const res = await fetch(`${API}/youtube/auth-url`)
                        const data = await res.json()
                        if (data.auth_url) window.open(data.auth_url, '_blank', 'noopener,noreferrer')
                        alert('After authorizing with Google, copy the code from the URL bar and paste it in the YouTube Connect panel in the sidebar.')
                      }}
                      className="flex-1 h-10 bg-red-600 hover:bg-red-500 text-sm font-semibold gap-2"
                    >
                      <Youtube className="w-4 h-4" /> Connect YouTube First
                    </Button>
                  )}
                  <Button
                    onClick={() => {
                      if (selected.video_url) {
                        const a = document.createElement('a')
                        a.href = selected.video_url
                        a.download = `${selected.topic}.mp4`
                        a.click()
                      }
                    }}
                    variant="outline"
                    className="h-10 border-white/10 text-white/60 hover:text-white"
                  >
                    <Download className="w-4 h-4" />
                  </Button>
                  <Button
                    onClick={() => deleteVideo(selected.id)}
                    variant="outline"
                    className="h-10 border-white/10 text-red-400/60 hover:text-red-400 hover:border-red-500/20"
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                </div>
              </div>
            </div>
          ) : (
            <div className="flex items-center justify-center h-full min-h-[400px]">
              <div className="text-center">
                <Eye className="w-12 h-12 text-white/10 mx-auto mb-3" />
                <p className="text-sm text-white/30 mb-1">Select a video to review</p>
                <p className="text-[10px] text-white/15">Preview, edit metadata, and approve for YouTube upload</p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}



// ═══════════════════════════════════════════════════════════════
//  SCHEDULE (AUTO-PILOT) VIEW
// ═══════════════════════════════════════════════════════════════

function ScheduleView({ schedulerStatus, schedulerLog, series, fetchAll }) {
  const [toggling, setToggling] = useState(false)

  const toggleScheduler = async () => {
    setToggling(true)
    try {
      const action = schedulerStatus.running ? 'stop' : 'start'
      await fetch(`${API}/scheduler/${action}`, { method: 'POST' })
      setTimeout(fetchAll, 1000)
    } catch (e) { console.error(e) }
    setToggling(false)
  }

  const triggerNow = async (seriesId) => {
    try {
      await fetch(`${API}/scheduler/trigger/${seriesId}`, { method: 'POST' })
      fetchAll()
    } catch (e) { console.error(e) }
  }

  const jobs = schedulerStatus.jobs || []
  const currentGen = schedulerStatus.current_generation

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-xl font-bold mb-0.5 tracking-wide">Auto-Pilot</h2>
          <p className="text-white/30 text-xs">Automated video generation scheduler</p>
        </div>
        <Button
          onClick={toggleScheduler}
          disabled={toggling}
          className={`text-xs h-8 gap-1.5 ${
            schedulerStatus.running
              ? 'bg-red-600/80 hover:bg-red-500'
              : 'bg-emerald-600 hover:bg-emerald-500'
          }`}
        >
          {toggling ? <Loader2 className="w-3 h-3 animate-spin" /> :
            schedulerStatus.running ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
          {schedulerStatus.running ? 'Stop Auto-Pilot' : 'Start Auto-Pilot'}
        </Button>
      </div>

      {/* Engine Status Banner */}
      <div className={`rounded-xl p-4 mb-5 border ${
        schedulerStatus.running
          ? 'bg-emerald-500/5 border-emerald-500/15'
          : 'bg-white/3 border-white/5'
      }`}>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
              schedulerStatus.running ? 'bg-emerald-500/15' : 'bg-white/5'
            }`}>
              <Zap className={`w-5 h-5 ${schedulerStatus.running ? 'text-emerald-400' : 'text-white/25'}`} />
            </div>
            <div>
              <h3 className="text-sm font-semibold">
                {schedulerStatus.running ? 'Auto-Pilot Active' : 'Auto-Pilot Paused'}
              </h3>
              <p className="text-[10px] text-white/30">
                {jobs.length} series scheduled • Videos land in Review Queue for approval
              </p>
            </div>
          </div>
          {schedulerStatus.running && (
            <div className="flex items-center gap-1.5">
              <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
              <span className="text-[10px] text-emerald-400">Running</span>
            </div>
          )}
        </div>
      </div>

      {/* Currently Generating */}
      {currentGen && (
        <div className="bg-cyan-500/5 border border-cyan-500/15 rounded-xl p-4 mb-5">
          <div className="flex items-center gap-2 mb-1">
            <Loader2 className="w-4 h-4 text-cyan-400 animate-spin" />
            <span className="text-xs font-semibold text-cyan-300">Generating Now</span>
          </div>
          <p className="text-xs text-white/50 ml-6">
            Series: {currentGen.series_name} — Started {new Date(currentGen.started_at).toLocaleTimeString()}
          </p>
        </div>
      )}

      {/* Scheduled Jobs */}
      <div className="mb-6">
        <h3 className="text-xs font-semibold text-white/50 uppercase tracking-wider mb-3">Upcoming Generations</h3>
        {jobs.length > 0 ? (
          <div className="space-y-2">
            {jobs.map(job => (
              <div key={job.series_id} className="bg-[#0d0e14] border border-white/5 rounded-xl p-4 hover:border-cyan-500/10 transition-all">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-9 h-9 rounded-lg bg-cyan-500/10 flex items-center justify-center">
                      <Calendar className="w-4 h-4 text-cyan-400" />
                    </div>
                    <div>
                      <h4 className="text-sm font-medium">{job.series_name}</h4>
                      <div className="flex items-center gap-3 mt-0.5">
                        <span className="text-[10px] text-white/30">
                          {SCHEDULES.find(s => s.id === job.schedule)?.label || job.schedule}
                        </span>
                        <span className="text-[10px] text-white/20">•</span>
                        <span className="text-[10px] text-white/30">Voice: {job.voice}</span>
                        {job.last_run && (
                          <>
                            <span className="text-[10px] text-white/20">•</span>
                            <span className="text-[10px] text-white/30">
                              Last: {new Date(job.last_run).toLocaleString()}
                            </span>
                          </>
                        )}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="text-right">
                      <p className="text-xs font-medium text-cyan-400">{job.time_until_next}</p>
                      <p className="text-[9px] text-white/20">until next</p>
                    </div>
                    <Button
                      size="sm"
                      onClick={() => triggerNow(job.series_id)}
                      className="bg-cyan-600 hover:bg-cyan-500 text-[10px] h-7 px-2.5"
                    >
                      <Zap className="w-3 h-3 mr-1" /> Now
                    </Button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-10 bg-[#0d0e14] border border-white/5 rounded-xl">
            <Calendar className="w-8 h-8 text-white/10 mx-auto mb-2" />
            <p className="text-xs text-white/25 mb-1">No scheduled jobs</p>
            <p className="text-[10px] text-white/15">Create an Active series to start auto-pilot</p>
          </div>
        )}
      </div>

      {/* Activity Log */}
      <div>
        <h3 className="text-xs font-semibold text-white/50 uppercase tracking-wider mb-3">Activity Log</h3>
        <div className="bg-[#0d0e14] border border-white/5 rounded-xl overflow-hidden">
          {schedulerLog.length > 0 ? (
            <div className="divide-y divide-white/3">
              {schedulerLog.map((entry, i) => (
                <div key={i} className="flex items-center justify-between px-4 py-2.5">
                  <div className="flex items-center gap-2.5">
                    <div className={`w-1.5 h-1.5 rounded-full ${
                      entry.status === 'ok' ? 'bg-emerald-400' :
                      entry.status === 'failed' ? 'bg-red-400' : 'bg-amber-400'
                    }`} />
                    <div>
                      <span className="text-xs font-medium">{entry.series_name}</span>
                      <span className="text-[10px] text-white/25 ml-2">{entry.action}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    {entry.details && (
                      <span className="text-[10px] text-white/20 max-w-[200px] truncate">{entry.details}</span>
                    )}
                    <span className="text-[10px] text-white/15">
                      {new Date(entry.timestamp).toLocaleTimeString()}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <p className="text-xs text-white/20">No activity yet</p>
            </div>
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
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-xl font-bold mb-0.5 tracking-wide">Series</h2>
          <p className="text-white/30 text-xs">Auto-pilot video generation</p>
        </div>
        <Button onClick={() => setShowCreate(!showCreate)}
          className="bg-cyan-600 hover:bg-cyan-500 text-white text-xs gap-1.5 h-8">
          <Plus className="w-3.5 h-3.5" /> New Series
        </Button>
      </div>

      {/* Create Series Form */}
      {showCreate && (
        <div className="bg-[#0d0e14] border border-cyan-500/15 rounded-xl p-5 mb-6">
          <h3 className="text-sm font-semibold mb-4 text-cyan-300">Create New Series</h3>
          <div className="grid grid-cols-2 gap-4 mb-4">
            <div>
              <label className="text-[10px] text-white/30 mb-1 block uppercase tracking-wider">Series Name</label>
              <Input
                value={newSeries.name}
                onChange={e => setNewSeries({...newSeries, name: e.target.value})}
                placeholder="e.g., Hidden History of India"
                className="bg-[#12131a] border-white/10 text-sm h-9"
              />
            </div>
            <div>
              <label className="text-[10px] text-white/30 mb-1 block uppercase tracking-wider">Topic Niche</label>
              <Input
                value={newSeries.topic_niche}
                onChange={e => setNewSeries({...newSeries, topic_niche: e.target.value})}
                placeholder="e.g., Indian history, science mysteries"
                className="bg-[#12131a] border-white/10 text-sm h-9"
              />
            </div>
          </div>

          {/* Master Prompt - Large Text Area */}
          <div className="mb-4">
            <label className="text-[10px] text-white/30 mb-1 block uppercase tracking-wider">
              Master Prompt <span className="text-cyan-400">(defines the series personality)</span>
            </label>
            <textarea
              value={newSeries.master_prompt}
              onChange={e => setNewSeries({...newSeries, master_prompt: e.target.value})}
              placeholder={`Define the unique "Logic Lab" persona for this series. Example:\n\n"You are a curious, dramatic Hindi narrator revealing untold stories about India. Use a Hook → Mystery → Revelation format. Every video must start with 'Kya aapko pata hai...' and end with a mind-blowing twist. Speak in casual Hinglish. Target audience: 18-35 curious Indians."`}
              className="w-full bg-[#12131a] border border-white/10 rounded-lg p-3 text-xs text-white resize-none h-32 focus:outline-none focus:border-cyan-500/30 placeholder:text-white/15"
            />
            <p className="text-[10px] text-white/15 mt-1">This prompt is sent to Gemini for every video to maintain the series&apos; unique voice</p>
          </div>

          <div className="grid grid-cols-2 gap-4 mb-4">
            <div>
              <label className="text-[10px] text-white/30 mb-1 block uppercase tracking-wider">Schedule</label>
              <div className="grid grid-cols-2 gap-1.5">
                {SCHEDULES.map(s => (
                  <button key={s.id}
                    onClick={() => setNewSeries({...newSeries, schedule: s.id})}
                    className={`p-2 rounded-lg border text-[10px] text-left transition-all ${
                      newSeries.schedule === s.id
                        ? 'border-cyan-500 bg-cyan-500/10 text-cyan-300'
                        : 'border-white/10 text-white/40 hover:border-white/20'
                    }`}>
                    <p className="font-medium">{s.label}</p>
                    <p className="text-white/25 mt-0.5">{s.desc}</p>
                  </button>
                ))}
              </div>
            </div>
            <div>
              <label className="text-[10px] text-white/30 mb-1 block uppercase tracking-wider">Voice</label>
              <div className="grid grid-cols-2 gap-1.5">
                {VOICES.map(v => (
                  <button key={v.id}
                    onClick={() => setNewSeries({...newSeries, voice: v.id})}
                    className={`flex items-center gap-1.5 p-2 rounded-lg border text-[10px] transition-all ${
                      newSeries.voice === v.id
                        ? 'border-cyan-500 bg-cyan-500/10 text-cyan-300'
                        : 'border-white/10 text-white/40 hover:border-white/20'
                    }`}>
                    <span>{v.emoji}</span>
                    <div>
                      <span className="font-medium">{v.name}</span>
                      <span className="text-white/25 ml-1">({v.gender})</span>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className="flex gap-2">
            <Button onClick={createSeries} className="bg-cyan-600 hover:bg-cyan-500 text-xs h-8">
              Create Series
            </Button>
            <Button onClick={() => setShowCreate(false)} variant="outline" className="border-white/10 text-white/50 text-xs h-8">
              Cancel
            </Button>
          </div>
        </div>
      )}

      {/* Series List */}
      <div className="space-y-2">
        {series.map(s => (
          <div key={s.id} className="bg-[#0d0e14] border border-white/5 rounded-xl p-4 hover:border-cyan-500/10 transition-all">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className={`w-9 h-9 rounded-lg flex items-center justify-center ${
                  s.status === 'active' ? 'bg-cyan-500/10' : 'bg-white/5'
                }`}>
                  <Layers className={`w-4 h-4 ${s.status === 'active' ? 'text-cyan-400' : 'text-white/25'}`} />
                </div>
                <div>
                  <h4 className="text-sm font-semibold">{s.name}</h4>
                  <p className="text-[10px] text-white/30">{s.topic_niche}</p>
                  {s.master_prompt && (
                    <p className="text-[9px] text-cyan-400/40 mt-0.5 truncate max-w-[300px]">📝 {s.master_prompt.substring(0, 60)}...</p>
                  )}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <div className="text-right mr-3">
                  <p className="text-xs font-medium">{s.total_videos || 0} videos</p>
                  <p className="text-[10px] text-white/25">
                    {SCHEDULES.find(sc => sc.id === s.schedule)?.label || s.schedule}
                  </p>
                </div>
                <Button size="sm" variant="outline"
                  className="border-white/10 text-white/50 hover:text-white text-[10px] h-7 px-2"
                  onClick={() => toggleStatus(s)}>
                  {s.status === 'active' ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
                </Button>
                <Button size="sm" onClick={() => generateVideo(s.id)}
                  disabled={generating}
                  className="bg-cyan-600 hover:bg-cyan-500 text-[10px] h-7 px-2.5">
                  {generating ? <Loader2 className="w-3 h-3 animate-spin" /> : <Zap className="w-3 h-3 mr-1" />}
                  Generate
                </Button>
                <button onClick={() => deleteSeries(s.id)} className="text-white/15 hover:text-red-400 p-1">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </div>
        ))}
        {series.length === 0 && !showCreate && (
          <div className="text-center py-16 text-white/20">
            <Layers className="w-10 h-10 mx-auto mb-3 opacity-20" />
            <p className="text-sm mb-1">No series yet</p>
            <p className="text-[10px] text-white/15 mb-3">Create a series to auto-generate videos</p>
            <Button onClick={() => setShowCreate(true)} className="bg-cyan-600 hover:bg-cyan-500 text-xs h-8">
              <Plus className="w-3 h-3 mr-1" /> Create Series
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
    <div className="p-6 max-w-3xl mx-auto">
      <div className="mb-6">
        <h2 className="text-xl font-bold mb-0.5 tracking-wide">Generate Video</h2>
        <p className="text-white/30 text-xs">Enter a topic and Logic Lab will handle the rest</p>
      </div>

      {processingVideos.length > 0 && (
        <div className="bg-amber-500/5 border border-amber-500/15 rounded-xl p-3 mb-5 flex items-center gap-2">
          <Loader2 className="w-4 h-4 text-amber-400 animate-spin" />
          <span className="text-xs text-amber-300">
            {processingVideos.length} video{processingVideos.length > 1 ? 's' : ''} in pipeline: {processingVideos.map(v => v.topic).join(', ')}
          </span>
        </div>
      )}

      <div className="bg-[#0d0e14] border border-white/5 rounded-xl p-6">
        {/* Topic Input */}
        <div className="mb-5">
          <label className="text-xs font-medium mb-2 block">Topic</label>
          <div className="flex gap-2">
            <Input
              value={topic}
              onChange={e => setTopic(e.target.value)}
              placeholder="Enter any topic... e.g., Black Holes, Samosa Origins, Pyramids"
              className="flex-1 bg-[#12131a] border-white/10 h-11 text-sm"
              onKeyDown={e => e.key === 'Enter' && generateVideo()}
            />
            <Button onClick={fetchSuggestions} variant="outline"
              disabled={loadingSuggestions}
              className="border-white/10 text-white/50 h-11">
              {loadingSuggestions ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            </Button>
          </div>
          {suggestions.length > 0 && (
            <div className="flex flex-wrap gap-1.5 mt-2.5">
              {suggestions.map((s, i) => (
                <button key={i} onClick={() => setTopic(s)}
                  className="px-2.5 py-1 rounded-full bg-cyan-500/10 border border-cyan-500/15 text-[10px] text-cyan-300 hover:bg-cyan-500/20 transition-all">
                  {s}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Voice Selection */}
        <div className="mb-6">
          <label className="text-xs font-medium mb-2 block">Voice</label>
          <div className="grid grid-cols-3 gap-2">
            {VOICES.map(v => (
              <button key={v.id}
                onClick={() => setVoice(v.id)}
                className={`p-2.5 rounded-lg border text-center transition-all ${
                  voice === v.id
                    ? 'border-cyan-500 bg-cyan-500/10'
                    : 'border-white/10 hover:border-white/15'
                }`}>
                <span className="text-lg block mb-0.5">{v.emoji}</span>
                <p className="text-[10px] font-medium">{v.name}</p>
                <p className="text-[9px] text-white/25">{v.desc}</p>
              </button>
            ))}
          </div>
        </div>

        {/* Generate Button */}
        <Button onClick={generateVideo} disabled={!topic.trim() || generating}
          className="w-full h-12 bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-sm font-semibold">
          {generating ? (
            <><Loader2 className="w-4 h-4 animate-spin mr-2" /> Pipeline Active...</>
          ) : (
            <><Zap className="w-4 h-4 mr-2" /> Generate Video</>
          )}
        </Button>

        {/* Pipeline Steps */}
        <div className="flex items-center justify-center gap-4 mt-5 text-white/20">
          {[
            { icon: Sparkles, label: 'Gemini Script' },
            { icon: Mic, label: 'Sarvam Voice' },
            { icon: Film, label: 'Hypernatural' },
            { icon: Volume2, label: 'ffmpeg Mix' },
          ].map((step, i) => (
            <div key={i} className="flex items-center gap-1 text-[10px]">
              <step.icon className="w-3 h-3" />
              <span>{step.label}</span>
              {i < 3 && <ArrowRight className="w-2.5 h-2.5 ml-1.5" />}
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
      <div className="flex items-center justify-between mb-5">
        <div>
          <h2 className="text-xl font-bold mb-0.5 tracking-wide">All Videos</h2>
          <p className="text-white/30 text-xs">{videos.length} total videos</p>
        </div>
        <div className="flex gap-1.5">
          {['all', 'completed', 'processing', 'failed'].map(f => (
            <button key={f} onClick={() => setFilter(f)}
              className={`px-2.5 py-1 rounded-lg text-[10px] capitalize transition-all ${
                filter === f ? 'bg-cyan-500/10 text-cyan-300 border border-cyan-500/20' : 'text-white/30 hover:text-white/50'
              }`}>
              {f} {f !== 'all' && `(${videos.filter(v => v.status === f).length})`}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-4 gap-3">
        {filtered.map(v => (
          <div key={v.id} className="bg-[#0d0e14] border border-white/5 rounded-xl overflow-hidden hover:border-cyan-500/10 transition-all group">
            <div className="aspect-[9/16] max-h-[220px] bg-gradient-to-b from-[#12131a] to-[#08090d] relative overflow-hidden">
              {v.status === 'completed' && v.video_url ? (
                <div className="absolute inset-0 flex items-center justify-center">
                  <button onClick={() => setSelectedVideo(v)}
                    className="w-10 h-10 rounded-full bg-white/10 backdrop-blur flex items-center justify-center hover:bg-white/20 transition-all">
                    <Play className="w-4 h-4 text-white ml-0.5" />
                  </button>
                </div>
              ) : v.status === 'processing' ? (
                <div className="absolute inset-0 flex flex-col items-center justify-center">
                  <Loader2 className="w-6 h-6 text-cyan-400 animate-spin mb-1.5" />
                  <p className="text-[10px] text-white/30">Generating...</p>
                </div>
              ) : (
                <div className="absolute inset-0 flex flex-col items-center justify-center">
                  <AlertCircle className="w-6 h-6 text-red-400 mb-1.5" />
                  <p className="text-[10px] text-red-400/50">Failed</p>
                </div>
              )}
              {v.youtube_url && (
                <div className="absolute top-2 right-2">
                  <Youtube className="w-4 h-4 text-red-400" />
                </div>
              )}
            </div>
            <div className="p-2.5">
              <div className="flex items-center justify-between mb-0.5">
                <h4 className="text-[11px] font-medium truncate flex-1 mr-1">{v.topic}</h4>
                <StatusDot status={v.status} />
              </div>
              <p className="text-[9px] text-white/20 mb-1.5">
                {new Date(v.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
              </p>
              <div className="flex gap-1">
                {v.status === 'completed' && v.video_url && (
                  <a href={v.video_url} download
                    className="flex-1 text-center px-1.5 py-0.5 rounded text-[9px] bg-white/5 text-white/40 hover:text-white hover:bg-white/10 transition-all">
                    <Download className="w-2.5 h-2.5 inline mr-0.5" />DL
                  </a>
                )}
                <button onClick={() => deleteVideo(v.id)}
                  className="px-1.5 py-0.5 rounded text-[9px] bg-white/5 text-white/20 hover:text-red-400 hover:bg-red-500/10 transition-all">
                  <Trash2 className="w-2.5 h-2.5" />
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {filtered.length === 0 && (
        <div className="text-center py-16 text-white/20">
          <Video className="w-10 h-10 mx-auto mb-3 opacity-20" />
          <p className="text-xs">No videos found</p>
        </div>
      )}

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
      <div className="bg-[#0d0e14] rounded-xl overflow-hidden max-w-sm w-full mx-4 border border-cyan-500/20"
        onClick={e => e.stopPropagation()}>
        <div className="flex items-center justify-between p-3 border-b border-white/5">
          <h3 className="font-semibold text-xs truncate">{video.topic}</h3>
          <button onClick={onClose} className="text-white/30 hover:text-white">
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="aspect-[9/16] bg-black">
          <video src={video.video_url} controls autoPlay className="w-full h-full object-contain" />
        </div>
        <div className="p-3 flex gap-2">
          <a href={video.video_url} download
            className="flex-1 text-center px-3 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-xs font-medium transition-all">
            <Download className="w-3.5 h-3.5 inline mr-1" /> Download
          </a>
        </div>
      </div>
    </div>
  )
}


// ═══════════════════════════════════════════════════════════════
//  SHARED COMPONENTS
// ═══════════════════════════════════════════════════════════════


// ═══════════════════════════════════════════════════════════════
//  YOUTUBE CONNECT (Manual OAuth Code Flow)
// ═══════════════════════════════════════════════════════════════

function YouTubeConnect({ ytStatus, fetchAll }) {
  const [showCodeInput, setShowCodeInput] = useState(false)
  const [authUrl, setAuthUrl] = useState('')
  const [code, setCode] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const startAuth = async () => {
    try {
      const res = await fetch(`${API}/youtube/auth-url`)
      const data = await res.json()
      if (data.auth_url) {
        setAuthUrl(data.auth_url)
        setShowCodeInput(true)
        setError('')
        // Open Google consent in a new tab
        window.open(data.auth_url, '_blank', 'noopener,noreferrer')
      }
    } catch (e) {
      setError('Failed to generate auth URL')
    }
  }

  const submitCode = async () => {
    if (!code.trim()) return
    setSubmitting(true)
    setError('')
    try {
      const res = await fetch(`${API}/youtube/callback?code=${encodeURIComponent(code.trim())}`, {
        method: 'POST',
      })
      if (res.ok) {
        setShowCodeInput(false)
        setCode('')
        fetchAll()
      } else {
        setError('Invalid code. Please try again.')
      }
    } catch {
      setError('Connection error.')
    }
    setSubmitting(false)
  }

  return (
    <div className="bg-[#0e0f16] rounded-lg p-3 border border-white/5">
      <div className="flex items-center gap-2 mb-2">
        <Youtube className="w-3.5 h-3.5 text-red-400" />
        <span className="text-[10px] text-white/40 uppercase tracking-wider">YouTube</span>
      </div>
      {ytStatus.authenticated ? (
        <div className="flex items-center gap-1.5">
          <div className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
          <span className="text-[10px] text-emerald-400">Connected</span>
        </div>
      ) : showCodeInput ? (
        <div className="space-y-2">
          <p className="text-[9px] text-white/30 leading-relaxed">
            1. A Google sign-in tab opened<br/>
            2. Authorize Logic Lab<br/>
            3. Copy the <b className="text-cyan-400">code</b> from the URL bar<br/>
            <span className="text-white/15">(The page will show an error — that&apos;s normal. Copy the code= value from the URL)</span>
          </p>
          <Input
            value={code}
            onChange={e => setCode(e.target.value)}
            placeholder="Paste code here..."
            className="bg-[#12131a] border-white/10 text-[10px] h-7"
            onKeyDown={e => e.key === 'Enter' && submitCode()}
          />
          {error && <p className="text-[9px] text-red-400">{error}</p>}
          <div className="flex gap-1">
            <Button size="sm" onClick={submitCode} disabled={submitting || !code.trim()}
              className="bg-cyan-600 hover:bg-cyan-500 text-[9px] h-6 px-2 flex-1">
              {submitting ? <Loader2 className="w-3 h-3 animate-spin" /> : 'Connect'}
            </Button>
            <Button size="sm" variant="outline" onClick={() => { setShowCodeInput(false); setCode('') }}
              className="border-white/10 text-white/40 text-[9px] h-6 px-2">
              Cancel
            </Button>
          </div>
          <button onClick={() => window.open(authUrl, '_blank', 'noopener,noreferrer')}
            className="text-[9px] text-cyan-400/60 hover:text-cyan-400 underline">
            Re-open Google sign-in →
          </button>
        </div>
      ) : (
        <button onClick={startAuth}
          className="text-[10px] text-cyan-400 hover:text-cyan-300 underline underline-offset-2">
          Connect Account
        </button>
      )}
    </div>
  )
}


function StatusDot({ status }) {
  const colors = {
    completed: 'bg-emerald-400',
    processing: 'bg-amber-400 animate-pulse',
    failed: 'bg-red-400',
  }
  return <div className={`w-1.5 h-1.5 rounded-full ${colors[status] || 'bg-white/15'}`} />
}

function StatusBadge({ status }) {
  const styles = {
    completed: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/15',
    processing: 'bg-amber-500/10 text-amber-400 border-amber-500/15',
    failed: 'bg-red-500/10 text-red-400 border-red-500/15',
    ready: 'bg-cyan-500/10 text-cyan-400 border-cyan-500/15',
  }
  return (
    <span className={`text-[9px] px-1.5 py-0.5 rounded-full border ${styles[status] || styles.completed}`}>
      {status === 'ready' ? 'Ready' : status}
    </span>
  )
}
