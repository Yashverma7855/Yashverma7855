export async function GET(request, { params }) {
  const { filename } = params
  
  try {
    const backendUrl = 'http://localhost:8001'
    const response = await fetch(`${backendUrl}/api/video-file/${filename}`, {
      cache: 'no-store'
    })
    
    if (!response.ok) {
      return new Response('Video not found', { status: 404 })
    }
    
    const videoBuffer = await response.arrayBuffer()
    
    return new Response(videoBuffer, {
      headers: {
        'Content-Type': 'video/mp4',
        'Accept-Ranges': 'bytes',
        'Cache-Control': 'public, max-age=3600'
      }
    })
  } catch (error) {
    return new Response('Video service unavailable', { status: 503 })
  }
}
