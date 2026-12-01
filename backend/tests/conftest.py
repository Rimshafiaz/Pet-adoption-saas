import os

os.environ["SUPABASE_URL"] = "https://test-project.supabase.co"
os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/test"
)
