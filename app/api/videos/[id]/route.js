export async function GET(request, { params }) {
  try {
    const { id } = params
    // Use internal URL for server-to-server communication
    const backendUrl = 'http://localhost:8001'
    
    const response = await fetch(`${backendUrl}/api/videos/${id}`, {
      cache: 'no-store'
    })
    const data = await response.json()
    return Response.json(data, { status: response.status })
  } catch (error) {
    return Response.json({ error: error.message }, { status: 500 })
  }
}
