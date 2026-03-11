function getBackendUrl() {
  return process.env.NEXT_PUBLIC_FASTAPI_URL && 
    process.env.NEXT_PUBLIC_FASTAPI_URL !== process.env.NEXT_PUBLIC_BASE_URL
    ? process.env.NEXT_PUBLIC_FASTAPI_URL
    : 'http://localhost:8001'
}

export async function POST(request) {
  try {
    const body = await request.json()
    const backendUrl = getBackendUrl()
    
    const controller = new AbortController()
    const timeoutId = setTimeout(() => controller.abort(), 15000) // 15s timeout for generation start
    
    const response = await fetch(`${backendUrl}/api/generate-video`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
      signal: controller.signal
    })
    clearTimeout(timeoutId)

    const data = await response.json()
    
    if (!response.ok) {
      return Response.json(data, { status: response.status })
    }

    return Response.json(data)
  } catch (error) {
    // If backend is not reachable, return helpful error
    if (error.name === 'AbortError') {
      return Response.json(
        { error: 'Video generation service is starting up. Please try again in a moment.' },
        { status: 503 }
      )
    }
    return Response.json(
      { error: `Video generation service unavailable: ${error.message}` },
      { status: 503 }
    )
  }
}
