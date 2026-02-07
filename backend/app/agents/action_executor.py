"""
Action Executor - Executes agent decisions.
Handles all action types and supports rollback.
"""
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import json
import structlog

from app.models.action import ActionType, ActionStatus, AgentAction
from app.models.email import Email
from app.models.user import User
from app.services.gmail_service import GmailService
from app.services.calendar_service import CalendarService
from app.utils.exceptions import AgentError

logger = structlog.get_logger()


class ActionExecutor:
    """
    Executes agent actions on emails.
    """
    
    def __init__(self, user: User):
        self.user = user
        self.gmail = GmailService(user)
        self.calendar = CalendarService(user)
    
    async def execute(
        self,
        action: AgentAction,
        email: Email
    ) -> Dict[str, Any]:
        """
        Execute an action on an email.
        
        Args:
            action: AgentAction model to execute
            email: Email to act upon
            
        Returns:
            Execution result with status and any output
        """
        action_type = action.action_type
        params = action.action_params or {}
        
        logger.info(
            "Executing action",
            action_id=action.id,
            action_type=action_type,
            email_id=email.id
        )
        
        try:
            result = None
            rollback_data = None
            
            if action_type == ActionType.AUTO_REPLY.value:
                result, rollback_data = await self._execute_auto_reply(email, action, params)
            
            elif action_type == ActionType.DRAFT_REPLY.value:
                result, rollback_data = await self._execute_draft_reply(email, action, params)
            
            elif action_type == ActionType.SCHEDULE_MEETING.value:
                result, rollback_data = await self._execute_schedule_meeting(email, params)
            
            elif action_type == ActionType.CREATE_TASK.value:
                result, rollback_data = await self._execute_create_task(email, params)
            
            elif action_type == ActionType.LABEL.value:
                result, rollback_data = await self._execute_label(email, params)
            
            elif action_type == ActionType.ARCHIVE.value:
                result, rollback_data = await self._execute_archive(email)
            
            elif action_type == ActionType.DELETE.value:
                result, rollback_data = await self._execute_delete(email)
            
            elif action_type == ActionType.MARK_READ.value:
                result, rollback_data = await self._execute_mark_read(email)
            
            elif action_type == ActionType.MARK_UNREAD.value:
                result, rollback_data = await self._execute_mark_unread(email)
            
            elif action_type == ActionType.STAR.value:
                result, rollback_data = await self._execute_star(email)
            
            elif action_type == ActionType.UNSTAR.value:
                result, rollback_data = await self._execute_unstar(email)
            
            elif action_type == ActionType.FLAG_URGENT.value:
                result, rollback_data = await self._execute_flag_urgent(email)
            
            elif action_type == ActionType.NO_ACTION.value:
                result = {'status': 'no_action'}
                rollback_data = None
            
            else:
                raise AgentError(f"Unknown action type: {action_type}")
            
            logger.info(
                "Action executed successfully",
                action_id=action.id,
                action_type=action_type
            )
            
            return {
                'success': True,
                'result': result,
                'rollback_data': rollback_data
            }
            
        except Exception as e:
            logger.error(
                "Action execution failed",
                action_id=action.id,
                action_type=action_type,
                error=str(e)
            )
            raise AgentError(f"Action execution failed: {str(e)}")
    
    async def _execute_auto_reply(
        self,
        email: Email,
        action: AgentAction,
        params: Dict
    ) -> tuple:
        """Send automatic reply."""
        reply_text = action.suggested_reply
        reply_html = action.suggested_reply_html
        
        if not reply_text:
            raise AgentError("No reply text provided for auto_reply action")
        
        result = await self.gmail.send_email(
            to=[email.from_email],
            subject=f"Re: {email.subject or ''}",
            body_text=reply_text,
            body_html=reply_html,
            reply_to_message_id=email.gmail_message_id,
            thread_id=email.gmail_thread_id
        )
        
        # Rollback data: message ID to potentially delete
        rollback_data = {
            'sent_message_id': result.get('message_id'),
            'action': 'delete_sent_email'
        }
        
        return result, rollback_data
    
    async def _execute_draft_reply(
        self,
        email: Email,
        action: AgentAction,
        params: Dict
    ) -> tuple:
        """Create draft reply."""
        reply_text = action.suggested_reply
        reply_html = action.suggested_reply_html
        
        if not reply_text:
            reply_text = f"[Draft reply to {email.from_email}]"
        
        result = await self.gmail.create_draft(
            to=[email.from_email],
            subject=f"Re: {email.subject or ''}",
            body_text=reply_text,
            body_html=reply_html,
            reply_to_message_id=email.gmail_message_id,
            thread_id=email.gmail_thread_id
        )
        
        rollback_data = {
            'draft_id': result.get('draft_id'),
            'action': 'delete_draft'
        }
        
        return result, rollback_data
    
    async def _execute_schedule_meeting(
        self,
        email: Email,
        params: Dict
    ) -> tuple:
        """Schedule a meeting based on email."""
        title = params.get('title') or f"Meeting: {email.subject or 'Discussion'}"
        
        # Parse time from params or use default
        suggested_time = params.get('suggested_time')
        if suggested_time:
            try:
                start_time = datetime.fromisoformat(suggested_time)
            except:
                start_time = datetime.utcnow() + timedelta(days=1, hours=10)
        else:
            # Default to tomorrow at 10am
            start_time = datetime.utcnow() + timedelta(days=1)
            start_time = start_time.replace(hour=10, minute=0, second=0, microsecond=0)
        
        duration = params.get('duration_minutes', 60)
        attendees = params.get('attendees', [email.from_email])
        
        result = await self.calendar.create_meeting(
            summary=title,
            start_time=start_time,
            duration_minutes=duration,
            description=f"Meeting scheduled from email: {email.subject}\n\nOriginal email from: {email.from_email}",
            attendees=attendees,
            add_video_conference=True
        )
        
        rollback_data = {
            'event_id': result.get('event_id'),
            'action': 'delete_calendar_event'
        }
        
        return result, rollback_data
    
    async def _execute_create_task(
        self,
        email: Email,
        params: Dict
    ) -> tuple:
        """Create a task from email."""
        # This would integrate with a task management system
        # For now, we'll just record the task data
        task_data = {
            'title': params.get('title', f"Task from: {email.subject}"),
            'description': f"Email from {email.from_email}: {email.snippet}",
            'due_date': params.get('due_date'),
            'source_email_id': email.id,
            'created_at': datetime.utcnow().isoformat()
        }
        
        logger.info("Task created", task=task_data)
        
        return {'task_created': task_data}, {'task_data': task_data, 'action': 'delete_task'}
    
    async def _execute_label(
        self,
        email: Email,
        params: Dict
    ) -> tuple:
        """Apply labels to email."""
        labels_to_add = params.get('labels', [])
        labels_to_remove = params.get('remove_labels', [])
        
        # Get current labels for rollback
        current_labels = email.labels or []
        
        result = await self.gmail.modify_labels(
            email.gmail_message_id,
            add_labels=labels_to_add,
            remove_labels=labels_to_remove
        )
        
        rollback_data = {
            'previous_labels': current_labels,
            'added_labels': labels_to_add,
            'removed_labels': labels_to_remove,
            'action': 'restore_labels'
        }
        
        return result, rollback_data
    
    async def _execute_archive(self, email: Email) -> tuple:
        """Archive email."""
        was_in_inbox = 'INBOX' in (email.labels or [])
        
        result = await self.gmail.archive_message(email.gmail_message_id)
        
        rollback_data = {
            'was_in_inbox': was_in_inbox,
            'action': 'unarchive'
        }
        
        return result, rollback_data
    
    async def _execute_delete(self, email: Email) -> tuple:
        """Move email to trash."""
        # Store enough data to restore if needed
        rollback_data = {
            'message_id': email.gmail_message_id,
            'action': 'untrash'
        }
        
        result = await self.gmail.trash_message(email.gmail_message_id)
        
        return result, rollback_data
    
    async def _execute_mark_read(self, email: Email) -> tuple:
        """Mark email as read."""
        was_unread = email.is_unread
        
        result = await self.gmail.mark_as_read(email.gmail_message_id)
        
        rollback_data = {
            'was_unread': was_unread,
            'action': 'mark_unread' if was_unread else None
        }
        
        return result, rollback_data
    
    async def _execute_mark_unread(self, email: Email) -> tuple:
        """Mark email as unread."""
        was_read = not email.is_unread
        
        result = await self.gmail.mark_as_unread(email.gmail_message_id)
        
        rollback_data = {
            'was_read': was_read,
            'action': 'mark_read' if was_read else None
        }
        
        return result, rollback_data
    
    async def _execute_star(self, email: Email) -> tuple:
        """Star email."""
        was_starred = email.is_starred
        
        result = await self.gmail.star_message(email.gmail_message_id)
        
        rollback_data = {
            'was_starred': was_starred,
            'action': 'unstar' if not was_starred else None
        }
        
        return result, rollback_data
    
    async def _execute_unstar(self, email: Email) -> tuple:
        """Unstar email."""
        was_starred = email.is_starred
        
        result = await self.gmail.unstar_message(email.gmail_message_id)
        
        rollback_data = {
            'was_starred': was_starred,
            'action': 'star' if was_starred else None
        }
        
        return result, rollback_data
    
    async def _execute_flag_urgent(self, email: Email) -> tuple:
        """Flag email as urgent."""
        result = await self.gmail.star_message(email.gmail_message_id)
        
        # Also add IMPORTANT label if possible
        try:
            await self.gmail.modify_labels(
                email.gmail_message_id,
                add_labels=['IMPORTANT']
            )
        except:
            pass  # IMPORTANT might not be available
        
        rollback_data = {
            'was_starred': email.is_starred,
            'was_important': email.is_important,
            'action': 'unflag_urgent'
        }
        
        return result, rollback_data
    
    async def rollback(
        self,
        action: AgentAction
    ) -> Dict[str, Any]:
        """
        Rollback a previously executed action.
        
        Args:
            action: AgentAction to rollback
            
        Returns:
            Rollback result
        """
        rollback_data = action.rollback_data
        
        if not rollback_data:
            raise AgentError("No rollback data available for this action")
        
        rollback_action = rollback_data.get('action')
        
        logger.info(
            "Rolling back action",
            action_id=action.id,
            rollback_action=rollback_action
        )
        
        try:
            if rollback_action == 'delete_sent_email':
                message_id = rollback_data.get('sent_message_id')
                if message_id:
                    await self.gmail.trash_message(message_id)
                    
            elif rollback_action == 'delete_draft':
                # Would need draft deletion API
                pass
                
            elif rollback_action == 'delete_calendar_event':
                event_id = rollback_data.get('event_id')
                if event_id:
                    await self.calendar.delete_event(event_id)
                    
            elif rollback_action == 'restore_labels':
                message_id = action.email.gmail_message_id
                added = rollback_data.get('added_labels', [])
                removed = rollback_data.get('removed_labels', [])
                await self.gmail.modify_labels(
                    message_id,
                    add_labels=removed,  # Restore removed
                    remove_labels=added   # Remove added
                )
                
            elif rollback_action == 'unarchive':
                message_id = action.email.gmail_message_id
                await self.gmail.modify_labels(message_id, add_labels=['INBOX'])
                
            elif rollback_action == 'untrash':
                message_id = rollback_data.get('message_id')
                if message_id:
                    await self.gmail.untrash_message(message_id)
                    
            elif rollback_action == 'mark_unread':
                message_id = action.email.gmail_message_id
                await self.gmail.mark_as_unread(message_id)
                
            elif rollback_action == 'mark_read':
                message_id = action.email.gmail_message_id
                await self.gmail.mark_as_read(message_id)
                
            elif rollback_action == 'unstar':
                message_id = action.email.gmail_message_id
                await self.gmail.unstar_message(message_id)
                
            elif rollback_action == 'star':
                message_id = action.email.gmail_message_id
                await self.gmail.star_message(message_id)
            
            return {'success': True, 'rollback_action': rollback_action}
            
        except Exception as e:
            logger.error("Rollback failed", action_id=action.id, error=str(e))
            raise AgentError(f"Rollback failed: {str(e)}")

