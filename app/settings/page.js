'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { motion } from 'framer-motion'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import StarfieldBackground from '@/components/StarfieldBackground'
import {
  CheckCircle2, XCircle, Youtube, Zap, LayoutGrid, Home,
  Settings as SettingsIcon, Sparkles, Mic, Film, Database,
  Globe, Cpu, Shield
} from 'lucide-react'

export default function SettingsPage() {
  const router = useRouter()
  const [youtubeConnected, setYoutubeConnected] = useState(false)

  const handleYouTubeConnect = () => {
    // Use window.location.origin for production compatibility across all domains
    const backendUrl = typeof window !== 'undefined' ? window.location.origin : ''
    if (!backendUrl) {
      alert('Unable to determine application URL')
      return
    }
    window.location.href = `${backendUrl}/auth/google`
  }

  const services = [
    { name: 'Gemini 3.1 Flash Lite', icon: Sparkles, desc: 'Hindi script generation', status: 'active', color: 'cyan' },
    { name: 'ElevenLabs', icon: Mic, desc: 'Hindi voiceover synthesis', status: 'active', color: 'violet' },
    { name: 'fal.ai Luma Ray 2', icon: Film, desc: 'Video clip generation', status: 'active', color: 'cyan' },
    { name: 'MoviePy', icon: Cpu, desc: 'Video assembly & rendering', status: 'active', color: 'green' },
    { name: 'Supabase', icon: Database, desc: 'PostgreSQL database', status: 'active', color: 'green' },
    { name: 'YouTube API', icon: Youtube, desc: 'Video uploads & publishing', status: youtubeConnected ? 'active' : 'inactive', color: 'red' }
  ]

  const getStatusBadge = (status) => {
    if (status === 'active') {
      return <Badge className="bg-green-400/10 text-green-400 border-green-400/20 border text-[10px]">Active</Badge>
    }
    return <Badge className="bg-zinc-400/10 text-zinc-500 border-zinc-500/20 border text-[10px]">Inactive</Badge>
  }

  const getIconColor = (color) => {
    switch (color) {
      case 'cyan': return 'text-cyan-400'
      case 'violet': return 'text-violet-400'
      case 'green': return 'text-green-400'
      case 'red': return 'text-red-400'
      default: return 'text-zinc-400'
    }
  }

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
                onClick={() => router.push('/gallery')}
                className="text-zinc-400 hover:text-cyan-400 hover:bg-cyan-400/5"
              >
                <LayoutGrid className="w-4 h-4 mr-2" />
                Gallery
              </Button>
            </div>
          </div>
        </nav>

        <div className="container mx-auto px-6 py-8 max-w-3xl">
          {/* Header */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-8"
          >
            <h1 className="text-4xl font-black text-white mb-2 flex items-center gap-3">
              <SettingsIcon className="w-8 h-8 text-violet-400" />
              Settings
            </h1>
            <p className="text-zinc-500">Manage integrations and system configuration</p>
          </motion.div>

          <div className="space-y-6">
            {/* YouTube Connection */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="glass-card rounded-2xl p-6"
            >
              <div className="flex items-center gap-3 mb-5">
                <div className="w-10 h-10 rounded-xl bg-red-500/10 border border-red-500/20 flex items-center justify-center">
                  <Youtube className="w-5 h-5 text-red-400" />
                </div>
                <div>
                  <h2 className="text-lg font-bold text-white">YouTube Connection</h2>
                  <p className="text-xs text-zinc-500">Connect your account to enable auto-publishing</p>
                </div>
              </div>

              <div className="flex items-center justify-between p-4 bg-white/[0.02] rounded-xl border border-white/5">
                <div>
                  <div className="text-sm font-medium text-white mb-1">Connection Status</div>
                  <div className="flex items-center gap-2">
                    {youtubeConnected ? (
                      <><CheckCircle2 className="w-4 h-4 text-green-400" /><span className="text-xs text-green-400">Authenticated</span></>
                    ) : (
                      <><XCircle className="w-4 h-4 text-zinc-500" /><span className="text-xs text-zinc-500">Not Connected</span></>
                    )}
                  </div>
                </div>
                <Button
                  onClick={handleYouTubeConnect}
                  className="bg-red-600 hover:bg-red-500 text-white text-sm"
                >
                  {youtubeConnected ? 'Reconnect' : 'Connect YouTube'}
                </Button>
              </div>
            </motion.div>

            {/* AI Services */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="glass-card rounded-2xl p-6"
            >
              <div className="flex items-center gap-3 mb-5">
                <div className="w-10 h-10 rounded-xl bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center">
                  <Shield className="w-5 h-5 text-cyan-400" />
                </div>
                <div>
                  <h2 className="text-lg font-bold text-white">AI Services</h2>
                  <p className="text-xs text-zinc-500">Status of all integrated services</p>
                </div>
              </div>

              <div className="space-y-2">
                {services.map((service) => (
                  <div key={service.name} className="flex items-center justify-between p-3.5 bg-white/[0.02] rounded-xl border border-white/5 hover:border-white/10 transition-colors">
                    <div className="flex items-center gap-3">
                      <service.icon className={`w-4 h-4 ${getIconColor(service.color)}`} />
                      <div>
                        <div className="text-sm font-medium text-white">{service.name}</div>
                        <div className="text-[11px] text-zinc-500">{service.desc}</div>
                      </div>
                    </div>
                    {getStatusBadge(service.status)}
                  </div>
                ))}
              </div>
            </motion.div>

            {/* System Info */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              className="glass-card rounded-2xl p-6"
            >
              <div className="flex items-center gap-3 mb-5">
                <div className="w-10 h-10 rounded-xl bg-violet-500/10 border border-violet-500/20 flex items-center justify-center">
                  <Globe className="w-5 h-5 text-violet-400" />
                </div>
                <div>
                  <h2 className="text-lg font-bold text-white">System Information</h2>
                  <p className="text-xs text-zinc-500">Infrastructure details</p>
                </div>
              </div>

              <div className="space-y-3">
                {[
                  { label: 'Backend API', value: typeof window !== 'undefined' ? `${window.location.origin}/api` : 'Loading...' },
                  { label: 'Frontend', value: typeof window !== 'undefined' ? window.location.origin : 'Loading...' },
                  { label: 'Database', value: 'Supabase (PostgreSQL)' },
                  { label: 'Video Storage', value: '/app/backend/temp/' },
                  { label: 'Pipeline Mode', value: '2 clips (optimized for reliability)' }
                ].map((item) => (
                  <div key={item.label} className="flex items-center justify-between py-2 border-b border-white/5 last:border-0">
                    <span className="text-xs text-zinc-500">{item.label}</span>
                    <span className="text-xs font-mono text-zinc-300">{item.value}</span>
                  </div>
                ))}
              </div>
            </motion.div>
          </div>
        </div>
      </div>
    </div>
  )
}
