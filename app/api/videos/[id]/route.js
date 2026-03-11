// Direct Supabase fallback for single video read
async function fetchVideoFromSupabase(id) {
  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL
  const supabaseKey = process.env.SUPABASE_SERVICE_ROLE_KEY || process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY
  
  if (!supabaseUrl || !supabaseKey) {
    throw new Error('Supabase configuration not available')
  }
  
  const response = await fetch(
    `${supabaseUrl}/rest/v1/videos?select=id,topic,status,script_hindi,video_url,youtube_url,error,created_at,updated_at&id=eq.${id}&limit=1`,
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
  
  const data = await response.json()
  if (!data || data.length === 0) {
    return null
  }
  return data[0]
}

function getBackendUrl() {
  return process.env.NEXT_PUBLIC_FASTAPI_URL && 
    process.env.NEXT_PUBLIC_FASTAPI_URL !== process.env.NEXT_PUBLIC_BASE_URL
    ? process.env.NEXT_PUBLIC_FASTAPI_URL
    : 'http://localhost:8001'
}

export async function GET(request, { params }) {
  const { id } = params
  
  // Try FastAPI backend first
  try {
    const backendUrl = getBackendUrl()
    const controller = new AbortController()
    const timeoutId = setTimeout(() => controller.abort(), 5000)
    
    const response = await fetch(`${backendUrl}/api/videos/${id}`, {
      cache: 'no-store',
      signal: controller.signal
    })
    clearTimeout(timeoutId)
    
    const data = await response.json()
    return Response.json(data, { status: response.status })
  } catch (backendError) {
    console.log('FastAPI unavailable for video lookup, falling back to Supabase:', backendError.message)
    
    // Fallback: Query Supabase directly
    try {
      const video = await fetchVideoFromSupabase(id)
      if (!video) {
        return Response.json({ detail: 'Video not found' }, { status: 404 })
      }
      return Response.json(video)
    } catch (supabaseError) {
      console.error('Supabase fallback also failed:', supabaseError.message)
      return Response.json(
        { error: 'Unable to fetch video. Backend services unavailable.' },
        { status: 503 }
      )
    }
  }
}
