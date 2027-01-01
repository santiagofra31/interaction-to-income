"""
Cloudflare Python Worker entrypoint.
Wraps the existing FastAPI app using workers.asgi.
"""
from workers import asgi
from api.main import app

# Cloudflare Workers entrypoint
Default = asgi.entrypoint(app)
