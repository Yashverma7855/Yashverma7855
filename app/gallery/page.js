'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Play, Calendar, TrendingUp, DollarSign, Youtube, Home, RefreshCw } from 'lucide-react'

export default function Gallery() {
  const router = useRouter()
  const [videos, setVideos] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchVideos()
  }, [])

  const fetchVideos = async () => {
    try {
      const response = await fetch('http://localhost:8001/api/videos')
      if (!response.ok) throw new Error('Failed to fetch videos')
      const data = await response.json()
      setVideos(data)
    } catch (err) {
      console.error('Error fetching videos:', err)
    } finally {
      setLoading(false)
    }
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed': return 'bg-green-500/10 text-green-500 border-green-500/30'
      case 'processing': return 'bg-blue-500/10 text-blue-500 border-blue-500/30'
      case 'failed': return 'bg-red-500/10 text-red-500 border-red-500/30'
      default: return 'bg-zinc-500/10 text-zinc-500 border-zinc-500/30'
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-zinc-900 via-zinc-800 to-zinc-900">
      <div className="container mx-auto px-4 py-12">
        {/* Header */}
        <div className="mb-8 flex items-center justify-between">
          <div>
            <Button
              variant="ghost"
              onClick={() => router.push('/')}
              className="text-zinc-400 hover:text-white mb-4"
            >
              <Home className="w-4 h-4 mr-2" />
              Back to Dashboard
            </Button>
            <h1 className="text-4xl font-bold text-white mb-2">
              Video Gallery
            </h1>
            <p className="text-zinc-400">
              All your generated Hindi YouTube Shorts
            </p>
          </div>
          <Button
            onClick={fetchVideos}
            variant="outline"
            className="border-zinc-700 text-white hover:bg-zinc-800"
          >
            <RefreshCw className="w-4 h-4 mr-2" />
            Refresh
          </Button>
        </div>

        {/* Gallery Grid */}
        {loading ? (
          <div className="text-center text-zinc-400 py-12">
            Loading videos...
          </div>
        ) : videos.length === 0 ? (
          <Card className="bg-zinc-800/30 border-zinc-700">
            <CardContent className="text-center py-12">
              <Play className="w-16 h-16 text-zinc-600 mx-auto mb-4" />
              <h3 className="text-xl font-semibold text-white mb-2">
                No Videos Yet
              </h3>
              <p className="text-zinc-400 mb-6">
                Generate your first Hindi YouTube Short to get started!
              </p>
              <Button
                onClick={() => router.push('/')}
                className="bg-blue-600 hover:bg-blue-700 text-white"
              >
                Create Video
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {videos.map((video) => (
              <Card key={video.id} className="bg-zinc-800/50 border-zinc-700 hover:border-zinc-600 transition-colors">
                <CardHeader>
                  <div className="flex items-start justify-between gap-2 mb-2">
                    <CardTitle className="text-white text-lg line-clamp-2">
                      {video.topic}
                    </CardTitle>
                    <Badge variant="outline" className={getStatusColor(video.status)}>
                      {video.status}
                    </Badge>
                  </div>
                  <div className="flex items-center gap-2 text-sm text-zinc-400">
                    <Calendar className="w-4 h-4" />
                    {new Date(video.created_at).toLocaleDateString()}
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  {/* Video Player Placeholder */}
                  {video.status === 'completed' && video.video_url ? (
                    <div className="aspect-video bg-zinc-900 rounded-lg flex items-center justify-center border border-zinc-700">
                      <Play className="w-12 h-12 text-zinc-600" />
                    </div>
                  ) : (
                    <div className="aspect-video bg-zinc-900/50 rounded-lg flex items-center justify-center border border-zinc-700">
                      <div className="text-center">
                        <Play className="w-12 h-12 text-zinc-700 mx-auto mb-2" />
                        <div className="text-sm text-zinc-500">
                          {video.status === 'processing' ? 'Generating...' : 'Not Available'}
                        </div>
                      </div>
                    </div>
                  )}

                  {/* YouTube Stats */}
                  {video.youtube_url && (
                    <div className="grid grid-cols-2 gap-3">
                      <div className="bg-zinc-900/50 p-3 rounded-lg">
                        <div className="flex items-center gap-2 text-zinc-400 text-xs mb-1">
                          <TrendingUp className="w-3 h-3" />
                          Views
                        </div>
                        <div className="text-white font-semibold">-</div>
                      </div>
                      <div className="bg-zinc-900/50 p-3 rounded-lg">
                        <div className="flex items-center gap-2 text-zinc-400 text-xs mb-1">
                          <DollarSign className="w-3 h-3" />
                          Revenue
                        </div>
                        <div className="text-white font-semibold">$0.00</div>
                      </div>
                    </div>
                  )}

                  {/* Actions */}
                  <div className="flex gap-2">
                    {video.status === 'completed' && (
                      <Button
                        variant="outline"
                        size="sm"
                        className="flex-1 border-zinc-700 text-white hover:bg-zinc-800"
                      >
                        <Play className="w-4 h-4 mr-2" />
                        Play
                      </Button>
                    )}
                    {video.status === 'processing' && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => router.push(`/track/${video.id}`)}
                        className="flex-1 border-zinc-700 text-white hover:bg-zinc-800"
                      >
                        View Progress
                      </Button>
                    )}
                    {video.youtube_url && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => window.open(video.youtube_url, '_blank')}
                        className="border-zinc-700 text-white hover:bg-zinc-800"
                      >
                        <Youtube className="w-4 h-4" />
                      </Button>
                    )}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
