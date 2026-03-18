-- 002_add_projects.sql
-- Add project-level updated_at trigger and additional helper indexes

-- Auto-update updated_at on projects
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ language 'plpgsql';

DROP TRIGGER IF EXISTS update_projects_updated_at ON projects;
CREATE TRIGGER update_projects_updated_at
    BEFORE UPDATE ON projects
    FOR EACH ROW
    EXECUTE PROCEDURE update_updated_at_column();

-- Index for batch_id lookups on documents
CREATE INDEX IF NOT EXISTS idx_documents_batch ON documents (batch_id)
    WHERE batch_id IS NOT NULL;
