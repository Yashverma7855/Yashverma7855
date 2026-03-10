export async function GET() {
  try {
    const response = await fetch('http://localhost:8001/api/videos')
    const data = await response.json()
    return Response.json(data)
  } catch (error) {
    return Response.json({ error: error.message }, { status: 500 })
  }
}

export async function dynamic() {
  return 'force-dynamic'
}
