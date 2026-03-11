import { NextResponse } from 'next/server'

// MongoDB connection with lazy initialization and error handling
let client = null
let db = null
let connectionFailed = false

async function connectToMongo() {
  if (connectionFailed) return null
  if (db) return db
  
  try {
    const mongoUrl = process.env.MONGO_URL
    if (!mongoUrl) {
      connectionFailed = true
      return null
    }
    
    const { MongoClient } = await import('mongodb')
    client = new MongoClient(mongoUrl, {
      connectTimeoutMS: 3000,
      serverSelectionTimeoutMS: 3000
    })
    await client.connect()
    db = client.db(process.env.DB_NAME || 'hindi_shorts_db')
    return db
  } catch (error) {
    console.warn('MongoDB connection not available:', error.message)
    connectionFailed = true
    return null
  }
}

// Helper function to handle CORS
function handleCORS(response) {
  response.headers.set('Access-Control-Allow-Origin', process.env.CORS_ORIGINS || '*')
  response.headers.set('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
  response.headers.set('Access-Control-Allow-Headers', 'Content-Type, Authorization')
  response.headers.set('Access-Control-Allow-Credentials', 'true')
  return response
}

// OPTIONS handler for CORS
export async function OPTIONS() {
  return handleCORS(new NextResponse(null, { status: 200 }))
}

// Route handler function
async function handleRoute(request, { params }) {
  const { path = [] } = params
  const route = `/${path.join('/')}`
  const method = request.method

  try {
    // Root endpoint
    if ((route === '/root' || route === '/') && method === 'GET') {
      return handleCORS(NextResponse.json({ message: 'Hindi YouTube Shorts Generator API' }))
    }

    // Status endpoints require MongoDB
    if (route === '/status') {
      const db = await connectToMongo()
      
      if (!db) {
        return handleCORS(NextResponse.json(
          { message: 'Status endpoint not available (database not connected)' },
          { status: 503 }
        ))
      }

      if (method === 'POST') {
        const body = await request.json()
        if (!body.client_name) {
          return handleCORS(NextResponse.json(
            { error: 'client_name is required' },
            { status: 400 }
          ))
        }

        const { v4: uuidv4 } = await import('uuid')
        const statusObj = {
          id: uuidv4(),
          client_name: body.client_name,
          timestamp: new Date()
        }

        await db.collection('status_checks').insertOne(statusObj)
        return handleCORS(NextResponse.json(statusObj))
      }

      if (method === 'GET') {
        const statusChecks = await db.collection('status_checks')
          .find({}, { projection: { id: 1, client_name: 1, timestamp: 1 } })
          .limit(1000)
          .toArray()

        const cleanedStatusChecks = statusChecks.map(({ _id, ...rest }) => rest)
        return handleCORS(NextResponse.json(cleanedStatusChecks))
      }
    }

    // Route not found
    return handleCORS(NextResponse.json(
      { error: `Route ${route} not found` },
      { status: 404 }
    ))

  } catch (error) {
    console.error('API Error:', error)
    return handleCORS(NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    ))
  }
}

// Export all HTTP methods
export const GET = handleRoute
export const POST = handleRoute
export const PUT = handleRoute
export const DELETE = handleRoute
export const PATCH = handleRoute
