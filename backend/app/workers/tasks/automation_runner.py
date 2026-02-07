"""
Automation runner background tasks.
"""
import asyncio
from datetime import datetime
import structlog

from app.workers.celery_app import celery_app
from app.db.session import SessionLocal
from app.models.user import User
from app.models.email import Email
from app.models.classification import Classification
from app.models.automation_rule import AutomationRule
from app.models.action import AgentAction, ActionStatus
from app.models.audit_log import AuditLog, AuditEventType
from app.agents.rules_engine import get_rules_engine
from app.agents.action_executor import ActionExecutor
from app.services.agent_service import AgentService
from sqlalchemy import select, and_

logger = structlog.get_logger()


def run_async(coro):
    """Helper to run async code in sync context."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(name='app.workers.tasks.automation_runner.run_automation_for_all_users')
def run_automation_for_all_users():
    """Run automation rules for all users."""
    return run_async(_run_automation_for_all_users())


async def _run_automation_for_all_users():
    """Async implementation."""
    async with SessionLocal() as db:
        # Get users with automation enabled
        result = await db.execute(
            select(User).where(
                User.is_active == True,
                User.auto_label_enabled == True
            )
        )
        users = result.scalars().all()
        
        logger.info(f"Running automation for {len(users)} users")
        
        total_processed = 0
        
        for user in users:
            try:
                count = await run_automation_for_user(user, db)
                total_processed += count
            except Exception as e:
                logger.error(f"Automation failed for user {user.id}: {e}")
        
        return {'users_processed': len(users), 'emails_processed': total_processed}


@celery_app.task(name='app.workers.tasks.automation_runner.run_automation_for_user_task')
def run_automation_for_user_task(user_id: int):
    """Run automation for a specific user."""
    return run_async(_run_automation_for_user_task(user_id))


async def _run_automation_for_user_task(user_id: int):
    """Async implementation."""
    async with SessionLocal() as db:
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            return {'error': 'User not found'}
        
        count = await run_automation_for_user(user, db)
        return {'emails_processed': count}


async def run_automation_for_user(user: User, db) -> int:
    """Run automation rules for a single user."""
    logger.info(f"Running automation for user {user.id}")
    
    # Get unprocessed emails (unread, no actions yet)
    result = await db.execute(
        select(Email)
        .outerjoin(AgentAction)
        .where(
            Email.user_id == user.id,
            Email.is_unread == True,
            AgentAction.id.is_(None)  # No actions yet
        )
        .limit(50)
    )
    emails = result.scalars().all()
    
    if not emails:
        return 0
    
    # Get enabled rules
    rules_result = await db.execute(
        select(AutomationRule).where(
            AutomationRule.user_id == user.id,
            AutomationRule.is_enabled == True
        ).order_by(AutomationRule.priority.desc())
    )
    rules = rules_result.scalars().all()
    
    if not rules:
        return 0
    
    rules_engine = get_rules_engine()
    processed = 0
    
    for email in emails:
        try:
            # Get classification
            class_result = await db.execute(
                select(Classification).where(Classification.email_id == email.id)
            )
            classification = class_result.scalar_one_or_none()
            
            # Evaluate rules
            matched_rules = rules_engine.evaluate_rules(email, classification, rules)
            
            if matched_rules:
                # Process through agent service
                agent_service = AgentService(user, db)
                await agent_service.process_email(
                    email,
                    auto_execute=True  # Auto-execute for background processing
                )
                processed += 1
                
        except Exception as e:
            logger.warning(f"Failed to process email {email.id}: {e}")
    
    logger.info(f"Automation complete for user {user.id}, processed {processed} emails")
    return processed


@celery_app.task(name='app.workers.tasks.automation_runner.reset_daily_counters')
def reset_daily_counters():
    """Reset daily execution counters for all rules."""
    return run_async(_reset_daily_counters())


async def _reset_daily_counters():
    """Async implementation."""
    async with SessionLocal() as db:
        result = await db.execute(
            select(AutomationRule).where(AutomationRule.executions_today > 0)
        )
        rules = result.scalars().all()
        
        for rule in rules:
            rule.executions_today = 0
        
        await db.commit()
        
        logger.info(f"Reset daily counters for {len(rules)} rules")
        return {'rules_reset': len(rules)}


@celery_app.task(name='app.workers.tasks.automation_runner.process_email_task')
def process_email_task(user_id: int, email_id: int, auto_execute: bool = False):
    """Process a single email through the agent pipeline."""
    return run_async(_process_email_task(user_id, email_id, auto_execute))


async def _process_email_task(user_id: int, email_id: int, auto_execute: bool):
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
        
        # Process
        agent_service = AgentService(user, db)
        result = await agent_service.process_email(email, auto_execute=auto_execute)
        
        return result

