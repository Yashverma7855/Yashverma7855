export const dynamic = 'force-dynamic'

export async function GET() {
  try {
    // Use internal URL for server-to-server communication
    const backendUrl = 'http://localhost:8001'
    
    const response = await fetch(`${backendUrl}/api/videos`, {
      cache: 'no-store'
    })
    const data = await response.json()
    return Response.json(data)
  } catch (error) {
    return Response.json({ error: error.message }, { status: 500 })
  }
}
