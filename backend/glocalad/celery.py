import os
from celery import Celery
from django.conf import settings

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'glocalad.settings')

app = Celery('glocalad')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks from all installed apps
app.autodiscover_tasks()

# Configure logging
import logging
logging.basicConfig(level=logging.INFO)

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
    return f'Debug task executed: {self.request!r}'

# Test connection to Redis
@app.task(bind=True)
def test_redis_connection(self):
    try:
        from django.core.cache import cache
        cache.set('test_key', 'test_value', 10)
        result = cache.get('test_key')
        return {'status': 'success', 'redis_test': result}
    except Exception as e:
        return {'status': 'error', 'message': str(e)}
