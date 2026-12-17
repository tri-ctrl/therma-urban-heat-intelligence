"""TH-017 extension of the existing worker, preserving its original entrypoint."""
from contextlib import asynccontextmanager
from therma_runtime import create_app
from population_consumer import PopulationConsumer
consumer = PopulationConsumer()
@asynccontextmanager
async def lifespan(app):
    consumer.start()
    try:
        yield
    finally:
        consumer.close()
app = create_app('science-worker', ['postgres', 'redis', 'storage'], lifespan=lifespan,
                 extra_checks={'consumer': consumer.check}, capabilities=['leased-input-audit-v1', 'local-population-v1'])
