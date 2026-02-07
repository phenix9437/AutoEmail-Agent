"""
Inbox polling background tasks.
"""
import asyncio
from datetime import datetime
import structlog

from app.workers.celery_app import celery_app
from app.db.session import SessionLocal
from app.models.user import User
from app.models.email import Email
from app.models.audit_log import AuditLog, AuditEventType
from app.services.gmail_service import GmailService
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


@celery_app.task(name='app.workers.tasks.inbox_poller.poll_all_users_inbox')
def poll_all_users_inbox():
    """Poll inbox for all active users."""
    return run_async(_poll_all_users_inbox())


async def _poll_all_users_inbox():
    """Async implementation of inbox polling."""
    async with SessionLocal() as db:
        # Get all active users with valid tokens
        result = await db.execute(
            select(User).where(
                User.is_active == True,
                User.oauth_token.isnot(None)
            )
        )
        users = result.scalars().all()
        
        logger.info(f"Starting inbox poll for {len(users)} users")
        
        for user in users:
            try:
                await poll_user_inbox(user, db)
            except Exception as e:
                logger.error(f"Failed to poll inbox for user {user.id}: {e}")
        
        return {'polled_users': len(users)}


@celery_app.task(name='app.workers.tasks.inbox_poller.poll_user_inbox_task')
def poll_user_inbox_task(user_id: int):
    """Poll inbox for a specific user."""
    return run_async(_poll_user_inbox_task(user_id))


async def _poll_user_inbox_task(user_id: int):
    """Async implementation of single user inbox polling."""
    async with SessionLocal() as db:
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            return {'error': 'User not found'}
        
        return await poll_user_inbox(user, db)


async def poll_user_inbox(user: User, db) -> dict:
    """Poll inbox for a single user and sync new emails."""
    logger.info(f"Polling inbox for user {user.id}")
    
    try:
        gmail = GmailService(user)
        
        # Determine sync date
        since_date = user.last_sync_at
        
        # Fetch new messages
        messages_data = await gmail.get_messages(
            max_results=50,
            query=f"after:{since_date.strftime('%Y/%m/%d')}" if since_date else None
        )
        
        message_ids = [m['id'] for m in messages_data.get('messages', [])]
        
        new_count = 0
        updated_count = 0
        
        for msg_id in message_ids:
            try:
                # Check if email already exists
                existing = await db.execute(
                    select(Email).where(
                        Email.gmail_message_id == msg_id,
                        Email.user_id == user.id
                    )
                )
                existing_email = existing.scalar_one_or_none()
                
                if existing_email:
                    updated_count += 1
                    continue
                
                # Fetch full message
                msg_data = await gmail.get_message(msg_id)
                
                # Create new email
                email = Email(
                    gmail_message_id=msg_data['id'],
                    gmail_thread_id=msg_data['thread_id'],
                    user_id=user.id,
                    subject=msg_data.get('subject'),
                    from_email=msg_data.get('from_email', ''),
                    from_name=msg_data.get('from_name'),
                    to_emails=msg_data.get('to_emails', []),
                    cc_emails=msg_data.get('cc_emails', []),
                    snippet=msg_data.get('snippet'),
                    body_text=msg_data.get('body_text'),
                    body_html=msg_data.get('body_html'),
                    has_attachments=msg_data.get('has_attachments', False),
                    attachments=msg_data.get('attachments', []),
                    labels=msg_data.get('label_ids', []),
                    is_unread=msg_data.get('is_unread', True),
                    is_starred=msg_data.get('is_starred', False),
                    is_important=msg_data.get('is_important', False),
                    received_at=msg_data.get('received_at')
                )
                db.add(email)
                new_count += 1
                
            except Exception as e:
                logger.warning(f"Failed to process message {msg_id}: {e}")
        
        # Update last sync time
        user.last_sync_at = datetime.utcnow()
        
        # Log audit
        audit = AuditLog(
            user_id=user.id,
            event_type=AuditEventType.EMAIL_SYNC.value,
            event_data={
                'new_emails': new_count,
                'updated_emails': updated_count,
                'total_checked': len(message_ids)
            }
        )
        db.add(audit)
        
        await db.commit()
        
        logger.info(
            f"Inbox poll complete for user {user.id}",
            new=new_count,
            updated=updated_count
        )
        
        return {
            'user_id': user.id,
            'new_emails': new_count,
            'updated_emails': updated_count
        }
        
    except Exception as e:
        logger.error(f"Inbox poll failed for user {user.id}: {e}")
        return {'user_id': user.id, 'error': str(e)}

