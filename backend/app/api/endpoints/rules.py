"""
Automation rules endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional
from datetime import datetime

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.email import Email
from app.models.classification import Classification
from app.models.automation_rule import AutomationRule
from app.agents.rules_engine import get_rules_engine
from app.schemas.rule import (
    RuleCreate, RuleUpdate, RuleResponse, RuleListResponse,
    RuleToggleRequest, RuleTestRequest, RuleTestResponse,
    RuleStatsResponse, RuleCondition, RuleAction
)

router = APIRouter()


@router.get("", response_model=RuleListResponse)
async def list_rules(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List all automation rules for the user.
    """
    result = await db.execute(
        select(AutomationRule)
        .where(AutomationRule.user_id == current_user.id)
        .order_by(AutomationRule.priority.desc())
    )
    rules = result.scalars().all()
    
    rule_responses = []
    for rule in rules:
        rule_responses.append(RuleResponse(
            id=rule.id,
            user_id=rule.user_id,
            name=rule.name,
            description=rule.description,
            is_enabled=rule.is_enabled,
            priority=rule.priority,
            conditions=[RuleCondition(**c) for c in (rule.conditions or [])],
            or_conditions=[RuleCondition(**c) for c in (rule.or_conditions or [])],
            actions=[RuleAction(**a) for a in (rule.actions or [])],
            stop_processing=rule.stop_processing,
            require_approval=rule.require_approval,
            max_executions_per_day=rule.max_executions_per_day,
            total_executions=rule.total_executions,
            executions_today=rule.executions_today,
            last_triggered_at=rule.last_triggered_at,
            created_at=rule.created_at,
            updated_at=rule.updated_at
        ))
    
    return RuleListResponse(rules=rule_responses, total=len(rule_responses))


@router.post("", response_model=RuleResponse)
async def create_rule(
    rule_data: RuleCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new automation rule.
    """
    rule = AutomationRule(
        user_id=current_user.id,
        name=rule_data.name,
        description=rule_data.description,
        is_enabled=rule_data.is_enabled,
        priority=rule_data.priority,
        conditions=[c.model_dump() for c in rule_data.conditions],
        or_conditions=[c.model_dump() for c in rule_data.or_conditions],
        actions=[a.model_dump() for a in rule_data.actions],
        stop_processing=rule_data.stop_processing,
        require_approval=rule_data.require_approval,
        max_executions_per_day=rule_data.max_executions_per_day
    )
    
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    
    return RuleResponse(
        id=rule.id,
        user_id=rule.user_id,
        name=rule.name,
        description=rule.description,
        is_enabled=rule.is_enabled,
        priority=rule.priority,
        conditions=[RuleCondition(**c) for c in (rule.conditions or [])],
        or_conditions=[RuleCondition(**c) for c in (rule.or_conditions or [])],
        actions=[RuleAction(**a) for a in (rule.actions or [])],
        stop_processing=rule.stop_processing,
        require_approval=rule.require_approval,
        max_executions_per_day=rule.max_executions_per_day,
        total_executions=rule.total_executions,
        executions_today=rule.executions_today,
        last_triggered_at=rule.last_triggered_at,
        created_at=rule.created_at,
        updated_at=rule.updated_at
    )


@router.get("/{rule_id}", response_model=RuleResponse)
async def get_rule(
    rule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific rule.
    """
    result = await db.execute(
        select(AutomationRule)
        .where(AutomationRule.id == rule_id, AutomationRule.user_id == current_user.id)
    )
    rule = result.scalar_one_or_none()
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    return RuleResponse(
        id=rule.id,
        user_id=rule.user_id,
        name=rule.name,
        description=rule.description,
        is_enabled=rule.is_enabled,
        priority=rule.priority,
        conditions=[RuleCondition(**c) for c in (rule.conditions or [])],
        or_conditions=[RuleCondition(**c) for c in (rule.or_conditions or [])],
        actions=[RuleAction(**a) for a in (rule.actions or [])],
        stop_processing=rule.stop_processing,
        require_approval=rule.require_approval,
        max_executions_per_day=rule.max_executions_per_day,
        total_executions=rule.total_executions,
        executions_today=rule.executions_today,
        last_triggered_at=rule.last_triggered_at,
        created_at=rule.created_at,
        updated_at=rule.updated_at
    )


@router.put("/{rule_id}", response_model=RuleResponse)
async def update_rule(
    rule_id: int,
    rule_data: RuleUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update an automation rule.
    """
    result = await db.execute(
        select(AutomationRule)
        .where(AutomationRule.id == rule_id, AutomationRule.user_id == current_user.id)
    )
    rule = result.scalar_one_or_none()
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    # Update fields
    if rule_data.name is not None:
        rule.name = rule_data.name
    if rule_data.description is not None:
        rule.description = rule_data.description
    if rule_data.is_enabled is not None:
        rule.is_enabled = rule_data.is_enabled
    if rule_data.priority is not None:
        rule.priority = rule_data.priority
    if rule_data.conditions is not None:
        rule.conditions = [c.model_dump() for c in rule_data.conditions]
    if rule_data.or_conditions is not None:
        rule.or_conditions = [c.model_dump() for c in rule_data.or_conditions]
    if rule_data.actions is not None:
        rule.actions = [a.model_dump() for a in rule_data.actions]
    if rule_data.stop_processing is not None:
        rule.stop_processing = rule_data.stop_processing
    if rule_data.require_approval is not None:
        rule.require_approval = rule_data.require_approval
    if rule_data.max_executions_per_day is not None:
        rule.max_executions_per_day = rule_data.max_executions_per_day
    
    rule.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(rule)
    
    return await get_rule(rule_id, current_user, db)


@router.delete("/{rule_id}")
async def delete_rule(
    rule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete an automation rule.
    """
    result = await db.execute(
        select(AutomationRule)
        .where(AutomationRule.id == rule_id, AutomationRule.user_id == current_user.id)
    )
    rule = result.scalar_one_or_none()
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    await db.delete(rule)
    await db.commit()
    
    return {"success": True, "message": "Rule deleted"}


@router.post("/{rule_id}/toggle", response_model=RuleResponse)
async def toggle_rule(
    rule_id: int,
    toggle: RuleToggleRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Enable or disable a rule.
    """
    result = await db.execute(
        select(AutomationRule)
        .where(AutomationRule.id == rule_id, AutomationRule.user_id == current_user.id)
    )
    rule = result.scalar_one_or_none()
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    rule.is_enabled = toggle.enabled
    rule.updated_at = datetime.utcnow()
    
    await db.commit()
    
    return await get_rule(rule_id, current_user, db)


@router.post("/{rule_id}/test", response_model=RuleTestResponse)
async def test_rule(
    rule_id: int,
    test_request: RuleTestRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Test a rule against an email.
    """
    # Get rule
    rule_result = await db.execute(
        select(AutomationRule)
        .where(AutomationRule.id == rule_id, AutomationRule.user_id == current_user.id)
    )
    rule = rule_result.scalar_one_or_none()
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    # Get email
    email_result = await db.execute(
        select(Email)
        .where(Email.id == test_request.email_id, Email.user_id == current_user.id)
    )
    email = email_result.scalar_one_or_none()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    # Get classification
    class_result = await db.execute(
        select(Classification).where(Classification.email_id == email.id)
    )
    classification = class_result.scalar_one_or_none()
    
    # Evaluate rule
    rules_engine = get_rules_engine()
    result = rules_engine.evaluate_rule(email, classification, rule)
    
    return RuleTestResponse(
        would_match=result['matches'],
        matched_conditions=[str(c) for c in result['matched_conditions']],
        unmatched_conditions=[str(c) for c in result['unmatched_conditions']],
        actions_would_execute=[RuleAction(**a) for a in (rule.actions or [])] if result['matches'] else []
    )


@router.get("/stats", response_model=RuleStatsResponse)
async def get_rule_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get rule statistics.
    """
    # Total rules
    total_result = await db.execute(
        select(func.count(AutomationRule.id))
        .where(AutomationRule.user_id == current_user.id)
    )
    total_rules = total_result.scalar() or 0
    
    # Enabled rules
    enabled_result = await db.execute(
        select(func.count(AutomationRule.id))
        .where(
            AutomationRule.user_id == current_user.id,
            AutomationRule.is_enabled == True
        )
    )
    enabled_rules = enabled_result.scalar() or 0
    
    # Total executions
    exec_result = await db.execute(
        select(func.sum(AutomationRule.total_executions))
        .where(AutomationRule.user_id == current_user.id)
    )
    total_executions = exec_result.scalar() or 0
    
    # Executions today
    today_result = await db.execute(
        select(func.sum(AutomationRule.executions_today))
        .where(AutomationRule.user_id == current_user.id)
    )
    executions_today = today_result.scalar() or 0
    
    # Most triggered rule
    most_triggered_result = await db.execute(
        select(AutomationRule.name)
        .where(AutomationRule.user_id == current_user.id)
        .order_by(AutomationRule.total_executions.desc())
        .limit(1)
    )
    most_triggered = most_triggered_result.scalar_one_or_none()
    
    return RuleStatsResponse(
        total_rules=total_rules,
        enabled_rules=enabled_rules,
        disabled_rules=total_rules - enabled_rules,
        total_executions=total_executions,
        executions_today=executions_today,
        most_triggered_rule=most_triggered
    )

