export async function GET(request, { params }) {
  try {
    const { id } = params
    const response = await fetch(`http://localhost:8001/api/videos/${id}`)
    const data = await response.json()
    return Response.json(data, { status: response.status })
  } catch (error) {
    return Response.json({ error: error.message }, { status: 500 })
  }
}
