export async function POST(request) {
  try {
    const body = await request.json()
    
    // Use environment variable for backend URL (no fallback for production safety)
    const backendUrl = process.env.NEXT_PUBLIC_FASTAPI_URL
    
    if (!backendUrl) {
      return Response.json(
        { error: 'Backend URL not configured. Please set NEXT_PUBLIC_FASTAPI_URL environment variable.' },
        { status: 500 }
      )
    }
    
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
