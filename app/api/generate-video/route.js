export async function POST(request) {
  try {
    const body = await request.json()
    
    // Use internal URL for server-to-server communication
    // FastAPI runs on port 8001 internally
    const backendUrl = 'http://localhost:8001'
    
    const response = await fetch(`${backendUrl}/api/generate-video`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body)
    })

    const data = await response.json()
    
    if (!response.ok) {
      return Response.json(data, { status: response.status })
    }

    return Response.json(data)
  } catch (error) {
    return Response.json(
      { error: error.message },
      { status: 500 }
    )
  }
}
