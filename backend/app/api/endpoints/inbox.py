"""
Inbox endpoints - Get inbox state and statistics.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta
from typing import Optional

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.email import Email
from app.models.classification import Classification
from app.services.gmail_service import GmailService
from app.schemas.email import InboxStatsResponse, EmailSyncResponse

router = APIRouter()


@router.get("/stats", response_model=InboxStatsResponse)
async def get_inbox_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get inbox statistics including counts by category.
    """
    # Total emails
    total_result = await db.execute(
        select(func.count(Email.id)).where(
            Email.user_id == current_user.id,
            Email.is_deleted == False
        )
    )
    total_emails = total_result.scalar() or 0
    
    # Unread count
    unread_result = await db.execute(
        select(func.count(Email.id)).where(
            Email.user_id == current_user.id,
            Email.is_unread == True,
            Email.is_deleted == False
        )
    )
    unread_count = unread_result.scalar() or 0
    
    # Starred count
    starred_result = await db.execute(
        select(func.count(Email.id)).where(
            Email.user_id == current_user.id,
            Email.is_starred == True,
            Email.is_deleted == False
        )
    )
    starred_count = starred_result.scalar() or 0
    
    # Category counts
    category_result = await db.execute(
        select(Classification.category, func.count(Classification.id))
        .join(Email, Email.id == Classification.email_id)
        .where(Email.user_id == current_user.id, Email.is_deleted == False)
        .group_by(Classification.category)
    )
    category_counts = {row[0]: row[1] for row in category_result.fetchall()}
    
    # Emails today
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_result = await db.execute(
        select(func.count(Email.id)).where(
            Email.user_id == current_user.id,
            Email.received_at >= today_start,
            Email.is_deleted == False
        )
    )
    emails_today = today_result.scalar() or 0
    
    # Emails this week
    week_start = today_start - timedelta(days=today_start.weekday())
    week_result = await db.execute(
        select(func.count(Email.id)).where(
            Email.user_id == current_user.id,
            Email.received_at >= week_start,
            Email.is_deleted == False
        )
    )
    emails_this_week = week_result.scalar() or 0
    
    return InboxStatsResponse(
        total_emails=total_emails,
        unread_count=unread_count,
        starred_count=starred_count,
        category_counts=category_counts,
        emails_today=emails_today,
        emails_this_week=emails_this_week,
        last_sync_at=current_user.last_sync_at
    )


@router.post("/sync", response_model=EmailSyncResponse)
async def sync_inbox(
    full_sync: bool = False,
    max_results: int = 100,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Sync emails from Gmail to local database.
    """
    try:
        gmail_service = GmailService(current_user)
        
        # Determine sync date
        since_date = None
        if not full_sync and current_user.last_sync_at:
            since_date = current_user.last_sync_at
        
        # Fetch messages
        messages = await gmail_service.sync_inbox(
            max_results=max_results,
            since_date=since_date
        )
        
        new_count = 0
        updated_count = 0
        
        for msg_data in messages:
            # Check if email already exists
            existing = await db.execute(
                select(Email).where(
                    Email.gmail_message_id == msg_data['id'],
                    Email.user_id == current_user.id
                )
            )
            existing_email = existing.scalar_one_or_none()
            
            if existing_email:
                # Update existing
                existing_email.is_unread = msg_data.get('is_unread', True)
                existing_email.is_starred = msg_data.get('is_starred', False)
                existing_email.labels = msg_data.get('label_ids', [])
                updated_count += 1
            else:
                # Create new
                email = Email(
                    gmail_message_id=msg_data['id'],
                    gmail_thread_id=msg_data['thread_id'],
                    user_id=current_user.id,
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
        
        # Update last sync time
        current_user.last_sync_at = datetime.utcnow()
        
        await db.commit()
        
        return EmailSyncResponse(
            synced_count=len(messages),
            new_emails=new_count,
            updated_emails=updated_count,
            sync_time=datetime.utcnow()
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sync failed: {str(e)}")


@router.get("/labels")
async def get_labels(
    current_user: User = Depends(get_current_user)
):
    """
    Get all Gmail labels for the user.
    """
    gmail_service = GmailService(current_user)
    labels = await gmail_service.get_labels()
    return {"labels": labels}


@router.get("/profile")
async def get_gmail_profile(
    current_user: User = Depends(get_current_user)
):
    """
    Get user's Gmail profile information.
    """
    gmail_service = GmailService(current_user)
    profile = await gmail_service.get_profile()
    return profile

