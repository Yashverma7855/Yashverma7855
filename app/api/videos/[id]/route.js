export async function GET(request, { params }) {
  try {
    const { id } = params
    const backendUrl = process.env.NEXT_PUBLIC_FASTAPI_URL
    
    if (!backendUrl) {
      return Response.json(
        { error: 'Backend URL not configured' },
        { status: 500 }
      )
    }
    
    const response = await fetch(`${backendUrl}/api/videos/${id}`)
    const data = await response.json()
    return Response.json(data, { status: response.status })
  } catch (error) {
    return Response.json({ error: error.message }, { status: 500 })
  }
}
