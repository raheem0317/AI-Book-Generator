import os
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_FILE)

supabase_url = os.getenv("SUPABASE_URL")
supabase_key = os.getenv("SUPABASE_KEY")

if not supabase_url or not supabase_key:
    raise ValueError("Missing environment variables: SUPABASE_URL and SUPABASE_KEY. Please check your .env file.")

supabase = create_client(supabase_url, supabase_key)
