export const dynamic = 'force-dynamic'

// Helper to get backend URL - tries FastAPI first, falls back to direct Supabase
function getBackendUrl() {
  return process.env.NEXT_PUBLIC_FASTAPI_URL && 
    process.env.NEXT_PUBLIC_FASTAPI_URL !== process.env.NEXT_PUBLIC_BASE_URL
    ? process.env.NEXT_PUBLIC_FASTAPI_URL
    : 'http://localhost:8001'
}

// Direct Supabase fallback for read operations
async function fetchVideosFromSupabase() {
  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL
  const supabaseKey = process.env.SUPABASE_SERVICE_ROLE_KEY || process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY
  
  if (!supabaseUrl || !supabaseKey) {
    throw new Error('Supabase configuration not available')
  }
  
  const response = await fetch(
    `${supabaseUrl}/rest/v1/videos?select=id,topic,status,script_hindi,video_url,youtube_url,error,created_at,updated_at&order=created_at.desc&limit=100`,
    {
      headers: {
        'apikey': supabaseKey,
        'Authorization': `Bearer ${supabaseKey}`,
        'Content-Type': 'application/json'
      },
      cache: 'no-store'
    }
  )
  
  if (!response.ok) {
    throw new Error(`Supabase error: ${response.status}`)
  }
  
  return response.json()
}

export async function GET() {
  // Try FastAPI backend first
  try {
    const backendUrl = getBackendUrl()
    const controller = new AbortController()
    const timeoutId = setTimeout(() => controller.abort(), 5000)
    
    const response = await fetch(`${backendUrl}/api/videos`, {
      cache: 'no-store',
      signal: controller.signal
    })
    clearTimeout(timeoutId)
    
    const data = await response.json()
    return Response.json(data)
  } catch (backendError) {
    console.log('FastAPI unavailable, falling back to Supabase:', backendError.message)
    
    // Fallback: Query Supabase directly
    try {
      const data = await fetchVideosFromSupabase()
      return Response.json(data)
    } catch (supabaseError) {
      console.error('Supabase fallback also failed:', supabaseError.message)
      return Response.json(
        { error: 'Unable to fetch videos. Backend services unavailable.' },
        { status: 503 }
      )
    }
  }
}
