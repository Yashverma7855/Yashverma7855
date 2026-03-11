const BACKEND_URL = 'http://127.0.0.1:8001'

export async function POST(request) {
  try {
    const body = await request.json()
    
    const controller = new AbortController()
    const timeoutId = setTimeout(() => controller.abort(), 30000)
    
    const response = await fetch(`${BACKEND_URL}/api/generate-video`, {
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
    console.error('Generate video proxy error:', error.message)
    if (error.name === 'AbortError') {
      return Response.json(
        { error: 'Video generation service timed out. Please try again.' },
        { status: 503 }
      )
    }
    return Response.json(
      { error: `Video generation service unavailable: ${error.message}` },
      { status: 503 }
    )
  }
}
