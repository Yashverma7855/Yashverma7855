-- Create videos table for storing video metadata
CREATE TABLE IF NOT EXISTS videos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    topic TEXT NOT NULL,
    script_hindi TEXT,
    status TEXT NOT NULL DEFAULT 'processing' CHECK (status IN ('processing', 'completed', 'failed', 'draft')),
    video_url TEXT,
    youtube_url TEXT,
    error TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create index on status for faster queries
CREATE INDEX IF NOT EXISTS idx_videos_status ON videos(status);
CREATE INDEX IF NOT EXISTS idx_videos_created_at ON videos(created_at DESC);

-- Create youtube_credentials table for storing OAuth tokens
CREATE TABLE IF NOT EXISTS youtube_credentials (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    credentials JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Enable Row Level Security (RLS) - Optional for production
-- ALTER TABLE videos ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE youtube_credentials ENABLE ROW LEVEL SECURITY;

-- Create updated_at trigger function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger for videos table
DROP TRIGGER IF EXISTS update_videos_updated_at ON videos;
CREATE TRIGGER update_videos_updated_at
    BEFORE UPDATE ON videos
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Create trigger for youtube_credentials table
DROP TRIGGER IF EXISTS update_youtube_credentials_updated_at ON youtube_credentials;
CREATE TRIGGER update_youtube_credentials_updated_at
    BEFORE UPDATE ON youtube_credentials
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();