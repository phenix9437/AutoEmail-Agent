"""
Style training background tasks.
"""
import asyncio
from datetime import datetime, timedelta
import structlog

from app.workers.celery_app import celery_app
from app.db.session import SessionLocal
from app.models.user import User
from app.models.email import Email
from app.services.style_service import StyleService
from sqlalchemy import select

logger = structlog.get_logger()


def run_async(coro):
    """Helper to run async code in sync context."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(name='app.workers.tasks.style_trainer.update_all_user_styles')
def update_all_user_styles():
    """Update writing style models for all users."""
    return run_async(_update_all_user_styles())


async def _update_all_user_styles():
    """Async implementation."""
    async with SessionLocal() as db:
        # Get all active users
        result = await db.execute(
            select(User).where(User.is_active == True)
        )
        users = result.scalars().all()
        
        logger.info(f"Updating style models for {len(users)} users")
        
        updated = 0
        
        for user in users:
            try:
                await update_user_style(user, db)
                updated += 1
            except Exception as e:
                logger.error(f"Style update failed for user {user.id}: {e}")
        
        return {'users_updated': updated}


@celery_app.task(name='app.workers.tasks.style_trainer.update_user_style_task')
def update_user_style_task(user_id: int):
    """Update style model for a specific user."""
    return run_async(_update_user_style_task(user_id))


async def _update_user_style_task(user_id: int):
    """Async implementation."""
    async with SessionLocal() as db:
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            return {'error': 'User not found'}
        
        return await update_user_style(user, db)


async def update_user_style(user: User, db) -> dict:
    """Update writing style model for a single user."""
    logger.info(f"Updating style model for user {user.id}")
    
    try:
        # Get sent emails from the last 90 days
        since_date = datetime.utcnow() - timedelta(days=90)
        
        result = await db.execute(
            select(Email).where(
                Email.user_id == user.id,
                Email.is_sent == True,
                Email.received_at >= since_date
            ).order_by(Email.received_at.desc())
            .limit(200)
        )
        sent_emails = result.scalars().all()
        
        if not sent_emails:
            logger.info(f"No sent emails found for user {user.id}")
            return {'user_id': user.id, 'processed': 0}
        
        # Learn style
        style_service = StyleService(user, db)
        result = await style_service.learn_style_from_sent_emails(sent_emails)
        
        logger.info(
            f"Style model updated for user {user.id}",
            processed=result.get('processed', 0)
        )
        
        return {
            'user_id': user.id,
            'processed': result.get('processed', 0),
            'style_features': result.get('style_features', {})
        }
        
    except Exception as e:
        logger.error(f"Style update failed for user {user.id}: {e}")
        return {'user_id': user.id, 'error': str(e)}


@celery_app.task(name='app.workers.tasks.style_trainer.learn_from_email')
def learn_from_email(user_id: int, email_id: int):
    """Learn style from a single sent email."""
    return run_async(_learn_from_email(user_id, email_id))


async def _learn_from_email(user_id: int, email_id: int):
    """Async implementation."""
    async with SessionLocal() as db:
        # Get user
        user_result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            return {'error': 'User not found'}
        
        # Get email
        email_result = await db.execute(
            select(Email).where(
                Email.id == email_id,
                Email.user_id == user_id
            )
        )
        email = email_result.scalar_one_or_none()
        
        if not email:
            return {'error': 'Email not found'}
        
        # Learn from this email
        style_service = StyleService(user, db)
        result = await style_service.learn_style_from_sent_emails([email])
        
        return {
            'email_id': email_id,
            'processed': result.get('processed', 0)
        }

