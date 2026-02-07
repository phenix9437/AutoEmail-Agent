"""
Celery application configuration.
"""
from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    'email_agent',
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        'app.workers.tasks.inbox_poller',
        'app.workers.tasks.automation_runner',
        'app.workers.tasks.style_trainer'
    ]
)

# Celery configuration
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes max per task
    worker_prefetch_multiplier=1,
    worker_concurrency=4,
)

# Beat schedule for periodic tasks
celery_app.conf.beat_schedule = {
    # Poll inbox every 5 minutes
    'poll-inbox-every-5-minutes': {
        'task': 'app.workers.tasks.inbox_poller.poll_all_users_inbox',
        'schedule': crontab(minute='*/5'),
    },
    # Run automation rules every 10 minutes
    'run-automation-every-10-minutes': {
        'task': 'app.workers.tasks.automation_runner.run_automation_for_all_users',
        'schedule': crontab(minute='*/10'),
    },
    # Update style models daily at 2 AM
    'update-style-models-daily': {
        'task': 'app.workers.tasks.style_trainer.update_all_user_styles',
        'schedule': crontab(hour=2, minute=0),
    },
    # Reset daily rule counters at midnight
    'reset-rule-counters-daily': {
        'task': 'app.workers.tasks.automation_runner.reset_daily_counters',
        'schedule': crontab(hour=0, minute=0),
    },
}

