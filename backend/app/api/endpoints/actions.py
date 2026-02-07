"""
Action endpoints - Manage agent actions and their execution.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from typing import Optional, List
from datetime import datetime, timedelta

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.email import Email
from app.models.action import AgentAction, ActionStatus
from app.services.agent_service import AgentService
from app.agents.confidence_scorer import get_confidence_scorer
from app.schemas.action import (
    ActionResponse, ActionListResponse, ActionApproval,
    ActionRollback, ActionTimelineResponse, ActionTimelineEntry,
    ActionStatsResponse, AgentConfidenceResponse
)

router = APIRouter()


@router.get("", response_model=ActionListResponse)
async def list_actions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    action_type: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List agent actions with filtering.
    """
    query = select(AgentAction).where(AgentAction.user_id == current_user.id)
    
    if status:
        query = query.where(AgentAction.status == status)
    
    if action_type:
        query = query.where(AgentAction.action_type == action_type)
    
    # Count
    count_query = select(func.count(AgentAction.id)).where(
        AgentAction.user_id == current_user.id
    )
    if status:
        count_query = count_query.where(AgentAction.status == status)
    if action_type:
        count_query = count_query.where(AgentAction.action_type == action_type)
    
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Paginate
    query = query.order_by(desc(AgentAction.created_at))
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    actions = result.scalars().all()
    
    return ActionListResponse(
        actions=[ActionResponse.model_validate(a) for a in actions],
        total=total,
        page=page,
        page_size=page_size,
        has_more=(page * page_size) < total
    )


@router.get("/pending", response_model=ActionListResponse)
async def list_pending_actions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List actions pending approval.
    """
    result = await db.execute(
        select(AgentAction)
        .where(
            AgentAction.user_id == current_user.id,
            AgentAction.status == ActionStatus.PENDING.value
        )
        .order_by(desc(AgentAction.created_at))
    )
    actions = result.scalars().all()
    
    return ActionListResponse(
        actions=[ActionResponse.model_validate(a) for a in actions],
        total=len(actions),
        page=1,
        page_size=len(actions),
        has_more=False
    )


@router.get("/timeline", response_model=ActionTimelineResponse)
async def get_action_timeline(
    days: int = Query(7, ge=1, le=30),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get timeline of agent actions.
    """
    since = datetime.utcnow() - timedelta(days=days)
    
    result = await db.execute(
        select(AgentAction)
        .where(
            AgentAction.user_id == current_user.id,
            AgentAction.created_at >= since
        )
        .order_by(desc(AgentAction.created_at))
        .limit(100)
    )
    actions = result.scalars().all()
    
    # Get related emails for context
    email_ids = [a.email_id for a in actions]
    email_result = await db.execute(
        select(Email).where(Email.id.in_(email_ids))
    )
    emails = {e.id: e for e in email_result.scalars().all()}
    
    entries = []
    for action in actions:
        email = emails.get(action.email_id)
        entries.append(ActionTimelineEntry(
            id=action.id,
            action_type=action.action_type,
            status=action.status,
            email_subject=email.subject if email else None,
            email_from=email.from_email if email else None,
            decision_reasoning=action.decision_reasoning,
            confidence=action.confidence,
            created_at=action.created_at,
            executed_at=action.executed_at
        ))
    
    return ActionTimelineResponse(
        entries=entries,
        total=len(entries)
    )


@router.get("/stats", response_model=ActionStatsResponse)
async def get_action_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get action statistics.
    """
    # Total actions
    total_result = await db.execute(
        select(func.count(AgentAction.id))
        .where(AgentAction.user_id == current_user.id)
    )
    total_actions = total_result.scalar() or 0
    
    # By type
    type_result = await db.execute(
        select(AgentAction.action_type, func.count(AgentAction.id))
        .where(AgentAction.user_id == current_user.id)
        .group_by(AgentAction.action_type)
    )
    actions_by_type = {row[0]: row[1] for row in type_result.fetchall()}
    
    # By status
    status_result = await db.execute(
        select(AgentAction.status, func.count(AgentAction.id))
        .where(AgentAction.user_id == current_user.id)
        .group_by(AgentAction.status)
    )
    actions_by_status = {row[0]: row[1] for row in status_result.fetchall()}
    
    # Average confidence
    conf_result = await db.execute(
        select(func.avg(AgentAction.confidence))
        .where(AgentAction.user_id == current_user.id)
    )
    avg_confidence = conf_result.scalar() or 0.5
    
    # Auto-approved rate
    executed = actions_by_status.get(ActionStatus.EXECUTED.value, 0)
    auto_approved_rate = executed / total_actions if total_actions > 0 else 0
    
    # Rollback rate
    rolled_back = actions_by_status.get(ActionStatus.ROLLED_BACK.value, 0)
    rollback_rate = rolled_back / executed if executed > 0 else 0
    
    return ActionStatsResponse(
        total_actions=total_actions,
        actions_by_type=actions_by_type,
        actions_by_status=actions_by_status,
        avg_confidence=float(avg_confidence),
        auto_approved_rate=auto_approved_rate,
        rollback_rate=rollback_rate
    )


@router.get("/{action_id}", response_model=ActionResponse)
async def get_action(
    action_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific action.
    """
    result = await db.execute(
        select(AgentAction)
        .where(AgentAction.id == action_id, AgentAction.user_id == current_user.id)
    )
    action = result.scalar_one_or_none()
    
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    
    return ActionResponse.model_validate(action)


@router.post("/{action_id}/approve", response_model=ActionResponse)
async def approve_action(
    action_id: int,
    approval: ActionApproval,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Approve or reject an action.
    """
    result = await db.execute(
        select(AgentAction)
        .where(AgentAction.id == action_id, AgentAction.user_id == current_user.id)
    )
    action = result.scalar_one_or_none()
    
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    
    agent_service = AgentService(current_user, db)
    
    if approval.approved:
        await agent_service.approve_action(action, approval.modified_params)
    else:
        await agent_service.reject_action(action, approval.rejection_reason or "Rejected by user")
    
    await db.refresh(action)
    return ActionResponse.model_validate(action)


@router.post("/{action_id}/rollback", response_model=ActionResponse)
async def rollback_action(
    action_id: int,
    rollback: ActionRollback,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Rollback an executed action.
    """
    result = await db.execute(
        select(AgentAction)
        .where(AgentAction.id == action_id, AgentAction.user_id == current_user.id)
    )
    action = result.scalar_one_or_none()
    
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    
    agent_service = AgentService(current_user, db)
    await agent_service.rollback_action(action, rollback.reason)
    
    await db.refresh(action)
    return ActionResponse.model_validate(action)


@router.get("/confidence/{email_id}", response_model=AgentConfidenceResponse)
async def get_agent_confidence(
    email_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get agent confidence scores for an email.
    """
    # Get email
    email_result = await db.execute(
        select(Email).where(Email.id == email_id, Email.user_id == current_user.id)
    )
    email = email_result.scalar_one_or_none()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    # Get classification
    from app.models.classification import Classification
    class_result = await db.execute(
        select(Classification).where(Classification.email_id == email_id)
    )
    classification = class_result.scalar_one_or_none()
    
    # Get latest action
    action_result = await db.execute(
        select(AgentAction)
        .where(AgentAction.email_id == email_id)
        .order_by(desc(AgentAction.created_at))
        .limit(1)
    )
    action = action_result.scalar_one_or_none()
    
    scorer = get_confidence_scorer()
    
    # Calculate confidence
    confidence = scorer.calculate_confidence(
        classification_confidence=classification.confidence if classification else 0.5,
        intent_confidence=classification.intent_confidence if classification else 0.5,
        action_confidence=action.confidence if action else 0.5
    )
    
    # Assess risk
    risk = scorer.assess_risk(
        action_type=action.action_type if action else 'no_action',
        confidence=confidence,
        email_category=classification.category if classification else 'informational'
    )
    
    return AgentConfidenceResponse(
        email_id=email_id,
        overall_confidence=confidence.get('overall_confidence', 0.5),
        classification_confidence=classification.confidence if classification else 0.5,
        intent_confidence=classification.intent_confidence if classification else 0.5,
        reply_confidence=action.reply_style_match_score if action else None,
        recommended_action=action.action_type if action else 'no_action',
        action_confidence=action.confidence if action else 0.5,
        risk_level=risk.get('risk_level', 'medium'),
        requires_approval=risk.get('requires_approval', True),
        reasoning=action.decision_reasoning if action else "No action taken yet"
    )


@router.post("/process/{email_id}")
async def process_email_with_agent(
    email_id: int,
    auto_execute: bool = False,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Process an email through the complete agent pipeline.
    """
    # Get email
    email_result = await db.execute(
        select(Email).where(Email.id == email_id, Email.user_id == current_user.id)
    )
    email = email_result.scalar_one_or_none()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    agent_service = AgentService(current_user, db)
    result = await agent_service.process_email(email, auto_execute=auto_execute)
    
    return result

