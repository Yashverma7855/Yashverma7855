// Force dynamic - never cache video files
export const dynamic = 'force-dynamic';
export const fetchCache = 'force-no-store';

export async function GET(request) {
  try {
    // Extract the filename from the URL
    const url = new URL(request.url);
    const pathParts = url.pathname.split('/api/video-file/');
    const filename = pathParts[1];
    
    if (!filename) {
      return new Response(JSON.stringify({ error: 'No filename provided' }), {
        status: 400,
        headers: { 'Content-Type': 'application/json' }
      });
    }
    
    // Forward the request to FastAPI with range support
    const fastapiUrl = `http://localhost:8001/api/video-file/${filename}`;
    
    const headers = {};
    const rangeHeader = request.headers.get('range');
    if (rangeHeader) {
      headers['Range'] = rangeHeader;
    }
    
    const response = await fetch(fastapiUrl, {
      headers,
      cache: 'no-store',
    });
    
    if (!response.ok && response.status !== 206) {
      return new Response(JSON.stringify({ error: 'Video not found' }), {
        status: response.status,
        headers: { 'Content-Type': 'application/json' }
      });
    }
    
    // Stream the response with proper headers
    const responseHeaders = new Headers();
    responseHeaders.set('Content-Type', 'video/mp4');
    responseHeaders.set('Accept-Ranges', 'bytes');
    responseHeaders.set('Cache-Control', 'public, max-age=3600');
    
    // Pass through content-range and content-length for range requests
    const contentRange = response.headers.get('content-range');
    const contentLength = response.headers.get('content-length');
    
    if (contentRange) {
      responseHeaders.set('Content-Range', contentRange);
    }
    if (contentLength) {
      responseHeaders.set('Content-Length', contentLength);
    }
    
    return new Response(response.body, {
      status: response.status,
      headers: responseHeaders,
    });
    
  } catch (error) {
    console.error('Video proxy error:', error);
    return new Response(JSON.stringify({ error: 'Failed to load video' }), {
      status: 500,
      headers: { 'Content-Type': 'application/json' }
    });
  }
}
