from therma_runtime import create_app
from contextlib import asynccontextmanager
from consumer import Consumer

consumer = Consumer()

@asynccontextmanager
async def lifespan(app):
    consumer.start()
    try:
        yield
    finally:
        consumer.close()

app = create_app('science-worker', ['postgres', 'redis', 'storage'], lifespan=lifespan,
                 extra_checks={'consumer': consumer.check}, capabilities=['leased-input-audit-v1'])
