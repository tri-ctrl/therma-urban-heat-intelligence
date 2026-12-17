"""Additive private population routes on the existing science API application."""
from main import app
from population_routes import router
app.include_router(router)
