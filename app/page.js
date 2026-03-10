'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Loader2, Video, CheckCircle2, AlertCircle, Lightbulb } from 'lucide-react'

export default function Dashboard() {
  const router = useRouter()
  const [topic, setTopic] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [showSuggestions, setShowSuggestions] = useState(false)

  const topicSuggestions = [
    "How precision grinding wheels are manufactured in Uttarakhand India",
    "Manufacturing process of banjo bolts for automotive industry",
    "How brake pads are made in Indian factories - complete process",
    "Production of engine pistons for automobiles in India",
    "Manufacturing spark plugs - step by step factory tour",
    "How clutch plates are manufactured for heavy vehicles",
    "Ball bearing production process in Indian automobile industry",
    "Making of shock absorbers for cars and trucks in India",
    "Automobile suspension springs manufacturing process explained",
    "How fuel injectors are made for modern engines"
  ]

  const handleGenerate = async () => {
    if (!topic.trim()) {
      setError('Please enter a topic')
      return
    }

    setLoading(true)
    setError('')

    try {
      // Use Next.js API proxy to avoid CORS issues
      const response = await fetch('/api/generate-video', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ topic: topic.trim() })
      })

      if (!response.ok) {
        throw new Error('Failed to start video generation')
      }

      const data = await response.json()
      
      // Redirect to tracking page
      router.push(`/track/${data.id}`)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-zinc-900 via-zinc-800 to-zinc-900">
      <div className="container mx-auto px-4 py-12">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-5xl font-bold text-white mb-4">
            Hindi YouTube Shorts Generator
          </h1>
          <p className="text-zinc-400 text-lg">
            Automated video creation for manufacturing content
          </p>
        </div>

        {/* Main Input Card */}
        <div className="max-w-3xl mx-auto mb-12">
          <Card className="bg-zinc-800/50 border-zinc-700">
            <CardHeader>
              <CardTitle className="text-white flex items-center gap-2">
                <Video className="w-6 h-6 text-blue-500" />
                Generate New Video
              </CardTitle>
              <CardDescription className="text-zinc-400">
                Enter a topic about grinding wheels or industrial manufacturing
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Input
                  placeholder="e.g., How precision grinding wheels are manufactured in Uttarakhand"
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                  onKeyPress={(e) => e.key === 'Enter' && handleGenerate()}
                  onFocus={() => setShowSuggestions(true)}
                  className="bg-zinc-900 border-zinc-700 text-white placeholder:text-zinc-500"
                  disabled={loading}
                />
                
                {/* Topic Suggestions Dropdown */}
                {showSuggestions && !topic && (
                  <div className="mt-2 bg-zinc-900 border border-zinc-700 rounded-lg p-2 max-h-64 overflow-y-auto">
                    <div className="text-xs text-zinc-500 mb-2 px-2">💡 Popular Topics:</div>
                    {topicSuggestions.map((suggestion, idx) => (
                      <button
                        key={idx}
                        onClick={() => {
                          setTopic(suggestion)
                          setShowSuggestions(false)
                        }}
                        className="w-full text-left px-3 py-2 text-sm text-zinc-300 hover:bg-zinc-800 rounded transition-colors"
                      >
                        {suggestion}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {error && (
                <div className="flex items-center gap-2 text-red-400 text-sm">
                  <AlertCircle className="w-4 h-4" />
                  {error}
                </div>
              )}

              <Button
                onClick={handleGenerate}
                disabled={loading}
                className="w-full bg-blue-600 hover:bg-blue-700 text-white"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Starting Generation...
                  </>
                ) : (
                  'Generate Video'
                )}
              </Button>
            </CardContent>
          </Card>
        </div>

        {/* Quick Stats */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 max-w-5xl mx-auto mb-12">
          <Card className="bg-zinc-800/30 border-zinc-700">
            <CardContent className="pt-6">
              <div className="text-center">
                <CheckCircle2 className="w-12 h-12 text-green-500 mx-auto mb-2" />
                <div className="text-3xl font-bold text-white">6</div>
                <div className="text-zinc-400 text-sm">AI Services</div>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-zinc-800/30 border-zinc-700">
            <CardContent className="pt-6">
              <div className="text-center">
                <Video className="w-12 h-12 text-blue-500 mx-auto mb-2" />
                <div className="text-3xl font-bold text-white">~10min</div>
                <div className="text-zinc-400 text-sm">Per Video</div>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-zinc-800/30 border-zinc-700">
            <CardContent className="pt-6">
              <div className="text-center">
                <CheckCircle2 className="w-12 h-12 text-purple-500 mx-auto mb-2" />
                <div className="text-3xl font-bold text-white">100%</div>
                <div className="text-zinc-400 text-sm">Automated</div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Navigation */}
        <div className="flex justify-center gap-4">
          <Button
            variant="outline"
            onClick={() => router.push('/gallery')}
            className="border-zinc-700 text-white hover:bg-zinc-800"
          >
            View Gallery
          </Button>
          <Button
            variant="outline"
            onClick={() => router.push('/settings')}
            className="border-zinc-700 text-white hover:bg-zinc-800"
          >
            Settings
          </Button>
        </div>
      </div>
    </div>
  )
}
