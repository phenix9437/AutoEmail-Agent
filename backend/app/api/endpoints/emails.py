"""
Email endpoints - CRUD operations for emails.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, desc
from sqlalchemy.orm import selectinload
from typing import Optional, List
from datetime import datetime

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.email import Email
from app.models.classification import Classification
from app.services.gmail_service import GmailService
from app.schemas.email import (
    EmailResponse, EmailListResponse, EmailUpdate, 
    SendEmailRequest, SendEmailResponse, EmailThreadResponse
)

router = APIRouter()


@router.get("", response_model=EmailListResponse)
async def list_emails(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    is_unread: Optional[bool] = None,
    is_starred: Optional[bool] = None,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List emails with filtering and pagination.
    """
    # Base query
    query = select(Email).where(
        Email.user_id == current_user.id,
        Email.is_deleted == False
    ).options(selectinload(Email.classification))
    
    # Apply filters
    if is_unread is not None:
        query = query.where(Email.is_unread == is_unread)
    
    if is_starred is not None:
        query = query.where(Email.is_starred == is_starred)
    
    if category:
        query = query.join(Classification).where(Classification.category == category)
    
    if search:
        search_filter = or_(
            Email.subject.ilike(f"%{search}%"),
            Email.from_email.ilike(f"%{search}%"),
            Email.from_name.ilike(f"%{search}%"),
            Email.snippet.ilike(f"%{search}%")
        )
        query = query.where(search_filter)
    
    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Apply pagination and ordering
    query = query.order_by(desc(Email.received_at))
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    # Execute
    result = await db.execute(query)
    emails = result.scalars().all()
    
    # Build response
    email_responses = []
    for email in emails:
        classification_summary = None
        if email.classification:
            classification_summary = {
                'category': email.classification.category,
                'confidence': email.classification.confidence,
                'urgency_score': email.classification.urgency_score,
                'primary_intent': email.classification.primary_intent
            }
        
        email_responses.append(EmailResponse(
            id=email.id,
            gmail_message_id=email.gmail_message_id,
            gmail_thread_id=email.gmail_thread_id,
            subject=email.subject,
            from_email=email.from_email,
            from_name=email.from_name,
            to_emails=email.to_emails or [],
            cc_emails=email.cc_emails or [],
            snippet=email.snippet,
            body_text=email.body_text,
            body_html=email.body_html,
            has_attachments=email.has_attachments,
            attachments=email.attachments or [],
            labels=email.labels or [],
            is_unread=email.is_unread,
            is_starred=email.is_starred,
            is_important=email.is_important,
            is_archived=email.is_archived,
            received_at=email.received_at,
            created_at=email.created_at,
            classification=classification_summary
        ))
    
    return EmailListResponse(
        emails=email_responses,
        total=total,
        page=page,
        page_size=page_size,
        has_more=(page * page_size) < total
    )


@router.get("/{email_id}", response_model=EmailResponse)
async def get_email(
    email_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific email by ID.
    """
    result = await db.execute(
        select(Email)
        .where(Email.id == email_id, Email.user_id == current_user.id)
        .options(selectinload(Email.classification))
    )
    email = result.scalar_one_or_none()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    classification_summary = None
    if email.classification:
        classification_summary = {
            'category': email.classification.category,
            'confidence': email.classification.confidence,
            'urgency_score': email.classification.urgency_score,
            'primary_intent': email.classification.primary_intent
        }
    
    return EmailResponse(
        id=email.id,
        gmail_message_id=email.gmail_message_id,
        gmail_thread_id=email.gmail_thread_id,
        subject=email.subject,
        from_email=email.from_email,
        from_name=email.from_name,
        to_emails=email.to_emails or [],
        cc_emails=email.cc_emails or [],
        snippet=email.snippet,
        body_text=email.body_text,
        body_html=email.body_html,
        has_attachments=email.has_attachments,
        attachments=email.attachments or [],
        labels=email.labels or [],
        is_unread=email.is_unread,
        is_starred=email.is_starred,
        is_important=email.is_important,
        is_archived=email.is_archived,
        received_at=email.received_at,
        created_at=email.created_at,
        classification=classification_summary
    )


@router.patch("/{email_id}", response_model=EmailResponse)
async def update_email(
    email_id: int,
    update: EmailUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update email properties (read status, starred, labels, etc.).
    """
    result = await db.execute(
        select(Email).where(Email.id == email_id, Email.user_id == current_user.id)
    )
    email = result.scalar_one_or_none()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    # Update Gmail first
    gmail_service = GmailService(current_user)
    
    if update.is_unread is not None:
        if update.is_unread:
            await gmail_service.mark_as_unread(email.gmail_message_id)
        else:
            await gmail_service.mark_as_read(email.gmail_message_id)
        email.is_unread = update.is_unread
    
    if update.is_starred is not None:
        if update.is_starred:
            await gmail_service.star_message(email.gmail_message_id)
        else:
            await gmail_service.unstar_message(email.gmail_message_id)
        email.is_starred = update.is_starred
    
    if update.is_archived is not None and update.is_archived:
        await gmail_service.archive_message(email.gmail_message_id)
        email.is_archived = True
    
    if update.labels is not None:
        # Calculate label changes
        current_labels = set(email.labels or [])
        new_labels = set(update.labels)
        add_labels = list(new_labels - current_labels)
        remove_labels = list(current_labels - new_labels)
        
        if add_labels or remove_labels:
            await gmail_service.modify_labels(
                email.gmail_message_id,
                add_labels=add_labels,
                remove_labels=remove_labels
            )
        email.labels = update.labels
    
    email.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(email)
    
    return await get_email(email_id, current_user, db)


@router.post("/send", response_model=SendEmailResponse)
async def send_email(
    request: SendEmailRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Send a new email.
    """
    gmail_service = GmailService(current_user)
    
    result = await gmail_service.send_email(
        to=request.to,
        subject=request.subject,
        body_text=request.body_text,
        body_html=request.body_html,
        cc=request.cc,
        bcc=request.bcc,
        reply_to_message_id=request.reply_to_message_id,
        thread_id=request.thread_id
    )
    
    return SendEmailResponse(
        success=result.get('success', False),
        message_id=result.get('message_id'),
        thread_id=result.get('thread_id')
    )


@router.post("/{email_id}/archive")
async def archive_email(
    email_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Archive an email.
    """
    result = await db.execute(
        select(Email).where(Email.id == email_id, Email.user_id == current_user.id)
    )
    email = result.scalar_one_or_none()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    gmail_service = GmailService(current_user)
    await gmail_service.archive_message(email.gmail_message_id)
    
    email.is_archived = True
    email.updated_at = datetime.utcnow()
    await db.commit()
    
    return {"success": True, "message": "Email archived"}


@router.delete("/{email_id}")
async def delete_email(
    email_id: int,
    permanent: bool = False,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete an email (move to trash or permanently delete).
    """
    result = await db.execute(
        select(Email).where(Email.id == email_id, Email.user_id == current_user.id)
    )
    email = result.scalar_one_or_none()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    gmail_service = GmailService(current_user)
    
    if permanent:
        await gmail_service.delete_message(email.gmail_message_id)
        await db.delete(email)
    else:
        await gmail_service.trash_message(email.gmail_message_id)
        email.is_deleted = True
        email.updated_at = datetime.utcnow()
    
    await db.commit()
    
    return {"success": True, "message": "Email deleted"}


@router.get("/thread/{thread_id}", response_model=EmailThreadResponse)
async def get_thread(
    thread_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all emails in a thread.
    """
    result = await db.execute(
        select(Email)
        .where(
            Email.gmail_thread_id == thread_id,
            Email.user_id == current_user.id
        )
        .options(selectinload(Email.classification))
        .order_by(Email.received_at)
    )
    emails = result.scalars().all()
    
    if not emails:
        raise HTTPException(status_code=404, detail="Thread not found")
    
    # Build email responses
    email_responses = []
    for email in emails:
        classification_summary = None
        if email.classification:
            classification_summary = {
                'category': email.classification.category,
                'confidence': email.classification.confidence,
                'urgency_score': email.classification.urgency_score,
                'primary_intent': email.classification.primary_intent
            }
        
        email_responses.append(EmailResponse(
            id=email.id,
            gmail_message_id=email.gmail_message_id,
            gmail_thread_id=email.gmail_thread_id,
            subject=email.subject,
            from_email=email.from_email,
            from_name=email.from_name,
            to_emails=email.to_emails or [],
            cc_emails=email.cc_emails or [],
            snippet=email.snippet,
            body_text=email.body_text,
            body_html=email.body_html,
            has_attachments=email.has_attachments,
            attachments=email.attachments or [],
            labels=email.labels or [],
            is_unread=email.is_unread,
            is_starred=email.is_starred,
            is_important=email.is_important,
            is_archived=email.is_archived,
            received_at=email.received_at,
            created_at=email.created_at,
            classification=classification_summary
        ))
    
    return EmailThreadResponse(
        id=emails[0].id,
        gmail_thread_id=thread_id,
        subject=emails[0].subject,
        snippet=emails[-1].snippet,
        message_count=len(emails),
        is_unread=any(e.is_unread for e in emails),
        last_message_at=emails[-1].received_at,
        emails=email_responses
    )


# Need to import func for count
from sqlalchemy import func

