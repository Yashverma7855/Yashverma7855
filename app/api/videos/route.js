export async function GET() {
  try {
    const backendUrl = process.env.NEXT_PUBLIC_FASTAPI_URL
    
    if (!backendUrl) {
      return Response.json(
        { error: 'Backend URL not configured' },
        { status: 500 }
      )
    }
    
    const response = await fetch(`${backendUrl}/api/videos`)
    const data = await response.json()
    return Response.json(data)
  } catch (error) {
    return Response.json({ error: error.message }, { status: 500 })
  }
}

export async function dynamic() {
  return 'force-dynamic'
}
