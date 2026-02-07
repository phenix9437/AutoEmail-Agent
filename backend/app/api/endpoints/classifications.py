"""
Classification endpoints - Get and manage email classifications.
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional, List
from datetime import datetime

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.email import Email
from app.models.classification import Classification
from app.ml.pipeline import get_ml_pipeline
from app.schemas.classification import (
    ClassificationResponse, ClassificationOverride,
    ClassificationListResponse, ClassificationStatsResponse,
    BatchClassificationRequest, BatchClassificationResponse,
    EntityExtractions, ActionItem
)

router = APIRouter()


@router.get("/{email_id}", response_model=ClassificationResponse)
async def get_classification(
    email_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get classification for a specific email.
    """
    # Get email first
    email_result = await db.execute(
        select(Email).where(Email.id == email_id, Email.user_id == current_user.id)
    )
    email = email_result.scalar_one_or_none()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    # Get classification
    result = await db.execute(
        select(Classification).where(Classification.email_id == email_id)
    )
    classification = result.scalar_one_or_none()
    
    if not classification:
        raise HTTPException(status_code=404, detail="Classification not found. Run classification first.")
    
    return ClassificationResponse(
        id=classification.id,
        email_id=classification.email_id,
        category=classification.category,
        confidence=classification.confidence,
        category_scores=classification.category_scores or {},
        extracted_entities=EntityExtractions(**classification.extracted_entities) if classification.extracted_entities else EntityExtractions(),
        primary_intent=classification.primary_intent,
        intent_confidence=classification.intent_confidence,
        extracted_actions=[ActionItem(**a) for a in (classification.extracted_actions or [])],
        urgency_score=classification.urgency_score,
        priority_score=classification.priority_score,
        sentiment=classification.sentiment,
        sentiment_score=classification.sentiment_score,
        key_phrases=classification.key_phrases or [],
        is_manual_override=classification.is_manual_override,
        created_at=classification.created_at,
        updated_at=classification.updated_at
    )


@router.post("/{email_id}/classify", response_model=ClassificationResponse)
async def classify_email(
    email_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Run ML classification on a specific email.
    """
    # Get email
    email_result = await db.execute(
        select(Email).where(Email.id == email_id, Email.user_id == current_user.id)
    )
    email = email_result.scalar_one_or_none()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    # Run ML pipeline
    pipeline = get_ml_pipeline()
    result = await pipeline.process_email(
        email_id=email.id,
        subject=email.subject or "",
        body=email.body_text or "",
        from_email=email.from_email,
        from_name=email.from_name or "",
        to_emails=email.to_emails or []
    )
    
    # Check if classification already exists
    existing_result = await db.execute(
        select(Classification).where(Classification.email_id == email_id)
    )
    classification = existing_result.scalar_one_or_none()
    
    if classification:
        # Update existing
        classification.category = result['category']
        classification.confidence = result['confidence']
        classification.category_scores = result['category_scores']
        classification.extracted_entities = result['extracted_entities']
        classification.primary_intent = result['primary_intent']
        classification.intent_confidence = result['intent_confidence']
        classification.extracted_actions = result['extracted_actions']
        classification.urgency_score = result['urgency_score']
        classification.priority_score = result['priority_score']
        classification.sentiment = result['sentiment']
        classification.sentiment_score = result['sentiment_score']
        classification.key_phrases = result['key_phrases']
        classification.model_version = result['model_version']
        classification.processing_time_ms = result['processing_time_ms']
        classification.updated_at = datetime.utcnow()
    else:
        # Create new
        classification = Classification(
            email_id=email.id,
            category=result['category'],
            confidence=result['confidence'],
            category_scores=result['category_scores'],
            extracted_entities=result['extracted_entities'],
            primary_intent=result['primary_intent'],
            intent_confidence=result['intent_confidence'],
            extracted_actions=result['extracted_actions'],
            urgency_score=result['urgency_score'],
            priority_score=result['priority_score'],
            sentiment=result['sentiment'],
            sentiment_score=result['sentiment_score'],
            key_phrases=result['key_phrases'],
            model_version=result['model_version'],
            processing_time_ms=result['processing_time_ms']
        )
        db.add(classification)
    
    await db.commit()
    await db.refresh(classification)
    
    return ClassificationResponse(
        id=classification.id,
        email_id=classification.email_id,
        category=classification.category,
        confidence=classification.confidence,
        category_scores=classification.category_scores or {},
        extracted_entities=EntityExtractions(**classification.extracted_entities) if classification.extracted_entities else EntityExtractions(),
        primary_intent=classification.primary_intent,
        intent_confidence=classification.intent_confidence,
        extracted_actions=[ActionItem(**a) for a in (classification.extracted_actions or [])],
        urgency_score=classification.urgency_score,
        priority_score=classification.priority_score,
        sentiment=classification.sentiment,
        sentiment_score=classification.sentiment_score,
        key_phrases=classification.key_phrases or [],
        is_manual_override=classification.is_manual_override,
        created_at=classification.created_at,
        updated_at=classification.updated_at
    )


@router.post("/{email_id}/override", response_model=ClassificationResponse)
async def override_classification(
    email_id: int,
    override: ClassificationOverride,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Manually override email classification.
    """
    # Get email
    email_result = await db.execute(
        select(Email).where(Email.id == email_id, Email.user_id == current_user.id)
    )
    email = email_result.scalar_one_or_none()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    # Get or create classification
    result = await db.execute(
        select(Classification).where(Classification.email_id == email_id)
    )
    classification = result.scalar_one_or_none()
    
    if not classification:
        # Create minimal classification
        classification = Classification(
            email_id=email.id,
            category=override.category,
            confidence=1.0,
            is_manual_override=True,
            override_reason=override.reason
        )
        db.add(classification)
    else:
        classification.category = override.category
        classification.confidence = 1.0
        classification.is_manual_override = True
        classification.override_reason = override.reason
        classification.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(classification)
    
    return await get_classification(email_id, current_user, db)


@router.post("/batch", response_model=BatchClassificationResponse)
async def batch_classify(
    request: BatchClassificationRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Classify multiple emails in batch.
    """
    # Verify all emails belong to user
    result = await db.execute(
        select(Email).where(
            Email.id.in_(request.email_ids),
            Email.user_id == current_user.id
        )
    )
    emails = result.scalars().all()
    
    found_ids = {e.id for e in emails}
    missing_ids = set(request.email_ids) - found_ids
    
    if missing_ids:
        raise HTTPException(
            status_code=404,
            detail=f"Emails not found: {list(missing_ids)}"
        )
    
    # Process emails
    pipeline = get_ml_pipeline()
    classifications = []
    errors = []
    
    for email in emails:
        try:
            result = await pipeline.process_email(
                email_id=email.id,
                subject=email.subject or "",
                body=email.body_text or "",
                from_email=email.from_email,
                from_name=email.from_name or "",
                to_emails=email.to_emails or []
            )
            
            # Save classification
            existing = await db.execute(
                select(Classification).where(Classification.email_id == email.id)
            )
            classification = existing.scalar_one_or_none()
            
            if classification:
                classification.category = result['category']
                classification.confidence = result['confidence']
                classification.category_scores = result['category_scores']
                classification.extracted_entities = result['extracted_entities']
                classification.primary_intent = result['primary_intent']
                classification.intent_confidence = result['intent_confidence']
                classification.extracted_actions = result['extracted_actions']
                classification.urgency_score = result['urgency_score']
                classification.priority_score = result['priority_score']
                classification.sentiment = result['sentiment']
                classification.sentiment_score = result['sentiment_score']
                classification.key_phrases = result['key_phrases']
                classification.model_version = result['model_version']
                classification.processing_time_ms = result['processing_time_ms']
            else:
                classification = Classification(
                    email_id=email.id,
                    category=result['category'],
                    confidence=result['confidence'],
                    category_scores=result['category_scores'],
                    extracted_entities=result['extracted_entities'],
                    primary_intent=result['primary_intent'],
                    intent_confidence=result['intent_confidence'],
                    extracted_actions=result['extracted_actions'],
                    urgency_score=result['urgency_score'],
                    priority_score=result['priority_score'],
                    sentiment=result['sentiment'],
                    sentiment_score=result['sentiment_score'],
                    key_phrases=result['key_phrases'],
                    model_version=result['model_version'],
                    processing_time_ms=result['processing_time_ms']
                )
                db.add(classification)
            
            await db.commit()
            await db.refresh(classification)
            
            classifications.append(ClassificationResponse(
                id=classification.id,
                email_id=classification.email_id,
                category=classification.category,
                confidence=classification.confidence,
                category_scores=classification.category_scores or {},
                extracted_entities=EntityExtractions(**classification.extracted_entities) if classification.extracted_entities else EntityExtractions(),
                primary_intent=classification.primary_intent,
                intent_confidence=classification.intent_confidence,
                extracted_actions=[ActionItem(**a) for a in (classification.extracted_actions or [])],
                urgency_score=classification.urgency_score,
                priority_score=classification.priority_score,
                sentiment=classification.sentiment,
                sentiment_score=classification.sentiment_score,
                key_phrases=classification.key_phrases or [],
                is_manual_override=classification.is_manual_override,
                created_at=classification.created_at,
                updated_at=classification.updated_at
            ))
            
        except Exception as e:
            errors.append({'email_id': email.id, 'error': str(e)})
    
    return BatchClassificationResponse(
        success_count=len(classifications),
        failed_count=len(errors),
        classifications=classifications,
        errors=errors
    )


@router.get("/stats", response_model=ClassificationStatsResponse)
async def get_classification_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get classification statistics for the user.
    """
    # Total classified
    total_result = await db.execute(
        select(func.count(Classification.id))
        .join(Email, Email.id == Classification.email_id)
        .where(Email.user_id == current_user.id)
    )
    total_classified = total_result.scalar() or 0
    
    # Category distribution
    category_result = await db.execute(
        select(Classification.category, func.count(Classification.id))
        .join(Email, Email.id == Classification.email_id)
        .where(Email.user_id == current_user.id)
        .group_by(Classification.category)
    )
    category_distribution = {row[0]: row[1] for row in category_result.fetchall()}
    
    # Average confidence by category
    confidence_result = await db.execute(
        select(Classification.category, func.avg(Classification.confidence))
        .join(Email, Email.id == Classification.email_id)
        .where(Email.user_id == current_user.id)
        .group_by(Classification.category)
    )
    avg_confidence_by_category = {row[0]: float(row[1] or 0) for row in confidence_result.fetchall()}
    
    # Manual overrides
    override_result = await db.execute(
        select(func.count(Classification.id))
        .join(Email, Email.id == Classification.email_id)
        .where(
            Email.user_id == current_user.id,
            Classification.is_manual_override == True
        )
    )
    manual_overrides = override_result.scalar() or 0
    
    # Average processing time
    time_result = await db.execute(
        select(func.avg(Classification.processing_time_ms))
        .join(Email, Email.id == Classification.email_id)
        .where(Email.user_id == current_user.id)
    )
    avg_processing_time = time_result.scalar()
    
    return ClassificationStatsResponse(
        total_classified=total_classified,
        category_distribution=category_distribution,
        avg_confidence_by_category=avg_confidence_by_category,
        manual_overrides=manual_overrides,
        avg_processing_time_ms=float(avg_processing_time) if avg_processing_time else None
    )

