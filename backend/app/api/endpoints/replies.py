"""
Reply endpoints - Generate and manage suggested replies.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.email import Email
from app.models.action import AgentAction, ActionType, ActionStatus
from app.services.style_service import StyleService
from app.schemas.action import SuggestedReplyResponse

router = APIRouter()


@router.get("/{email_id}", response_model=SuggestedReplyResponse)
async def get_suggested_reply(
    email_id: int,
    tone: str = "professional",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get AI-suggested reply for an email.
    """
    # Get email
    email_result = await db.execute(
        select(Email).where(Email.id == email_id, Email.user_id == current_user.id)
    )
    email = email_result.scalar_one_or_none()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    # Generate reply using style service
    style_service = StyleService(current_user, db)
    reply_result = await style_service.generate_reply(
        email=email,
        tone=tone
    )
    
    return SuggestedReplyResponse(
        email_id=email_id,
        suggested_reply=reply_result.get('reply_text', ''),
        suggested_reply_html=reply_result.get('reply_html'),
        style_match_score=reply_result.get('style_match_score', 0.7),
        confidence=reply_result.get('confidence', 0.7),
        alternatives=reply_result.get('alternatives', []),
        tone=tone,
        estimated_length=reply_result.get('length', 'medium')
    )


@router.post("/{email_id}/regenerate", response_model=SuggestedReplyResponse)
async def regenerate_reply(
    email_id: int,
    tone: str = "professional",
    instructions: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Regenerate reply with different parameters.
    """
    # Get email
    email_result = await db.execute(
        select(Email).where(Email.id == email_id, Email.user_id == current_user.id)
    )
    email = email_result.scalar_one_or_none()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    # Generate reply with custom instructions
    style_service = StyleService(current_user, db)
    reply_result = await style_service.generate_reply(
        email=email,
        tone=tone,
        custom_instructions=instructions
    )
    
    return SuggestedReplyResponse(
        email_id=email_id,
        suggested_reply=reply_result.get('reply_text', ''),
        suggested_reply_html=reply_result.get('reply_html'),
        style_match_score=reply_result.get('style_match_score', 0.7),
        confidence=reply_result.get('confidence', 0.7),
        alternatives=reply_result.get('alternatives', []),
        tone=tone,
        estimated_length=reply_result.get('length', 'medium')
    )


@router.post("/{email_id}/approve")
async def approve_reply(
    email_id: int,
    reply_text: str,
    send_now: bool = False,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Approve a reply (optionally send immediately).
    """
    # Get email
    email_result = await db.execute(
        select(Email).where(Email.id == email_id, Email.user_id == current_user.id)
    )
    email = email_result.scalar_one_or_none()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    if send_now:
        # Send immediately
        from app.services.gmail_service import GmailService
        gmail = GmailService(current_user)
        
        result = await gmail.send_email(
            to=[email.from_email],
            subject=f"Re: {email.subject or ''}",
            body_text=reply_text,
            reply_to_message_id=email.gmail_message_id,
            thread_id=email.gmail_thread_id
        )
        
        return {
            "success": True,
            "sent": True,
            "message_id": result.get('message_id'),
            "thread_id": result.get('thread_id')
        }
    else:
        # Create draft
        from app.services.gmail_service import GmailService
        gmail = GmailService(current_user)
        
        result = await gmail.create_draft(
            to=[email.from_email],
            subject=f"Re: {email.subject or ''}",
            body_text=reply_text,
            reply_to_message_id=email.gmail_message_id,
            thread_id=email.gmail_thread_id
        )
        
        return {
            "success": True,
            "sent": False,
            "draft_id": result.get('draft_id'),
            "message": "Draft created"
        }


@router.put("/{email_id}")
async def update_reply(
    email_id: int,
    reply_text: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update/save a modified reply for an email.
    """
    # Find existing action for this email
    result = await db.execute(
        select(AgentAction)
        .where(
            AgentAction.email_id == email_id,
            AgentAction.user_id == current_user.id,
            AgentAction.action_type.in_([
                ActionType.AUTO_REPLY.value,
                ActionType.DRAFT_REPLY.value
            ])
        )
        .order_by(AgentAction.created_at.desc())
        .limit(1)
    )
    action = result.scalar_one_or_none()
    
    if action:
        action.suggested_reply = reply_text
        await db.commit()
        return {"success": True, "action_id": action.id}
    else:
        # Create new draft action
        from datetime import datetime
        action = AgentAction(
            email_id=email_id,
            user_id=current_user.id,
            action_type=ActionType.DRAFT_REPLY.value,
            status=ActionStatus.PENDING.value,
            confidence=1.0,
            suggested_reply=reply_text,
            decision_reasoning="User-edited reply"
        )
        db.add(action)
        await db.commit()
        await db.refresh(action)
        
        return {"success": True, "action_id": action.id}

