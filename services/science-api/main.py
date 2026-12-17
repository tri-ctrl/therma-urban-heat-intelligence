from therma_runtime import create_app

app = create_app('science-api', ['postgres', 'redis', 'storage'])

from catalog_routes import router as catalog_router
app.include_router(catalog_router)
from artifact_routes import router as artifact_router
app.include_router(artifact_router)
from solar_routes import router as solar_router
app.include_router(solar_router)
