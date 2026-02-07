"""
Google Calendar API Service - Create and manage calendar events.
"""
import json
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import structlog

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.core.config import settings
from app.utils.security import decrypt_token
from app.utils.exceptions import AppException
from app.models.user import User

logger = structlog.get_logger()


class CalendarAPIError(AppException):
    """Calendar API related errors."""
    def __init__(self, message: str = "Calendar API error", detail: Any = None):
        super().__init__(message=message, status_code=502, detail=detail)


class CalendarService:
    """Service for interacting with Google Calendar API."""
    
    def __init__(self, user: User):
        """
        Initialize Calendar service with user credentials.
        
        Args:
            user: User model with OAuth tokens
        """
        self.user = user
        self._service = None
    
    def _get_credentials(self) -> Credentials:
        """Get Google credentials from user's stored tokens."""
        if not self.user.oauth_token:
            raise CalendarAPIError("User has no OAuth token stored")
        
        try:
            token_data = json.loads(decrypt_token(self.user.oauth_token))
            
            credentials = Credentials(
                token=token_data.get("token"),
                refresh_token=token_data.get("refresh_token"),
                token_uri=token_data.get("token_uri", "https://oauth2.googleapis.com/token"),
                client_id=token_data.get("client_id", settings.GOOGLE_CLIENT_ID),
                client_secret=token_data.get("client_secret", settings.GOOGLE_CLIENT_SECRET),
                scopes=token_data.get("scopes", [])
            )
            
            return credentials
            
        except Exception as e:
            logger.error("Failed to get calendar credentials", error=str(e))
            raise CalendarAPIError(f"Failed to get credentials: {str(e)}")
    
    @property
    def service(self):
        """Get or create Calendar API service."""
        if not self._service:
            credentials = self._get_credentials()
            self._service = build('calendar', 'v3', credentials=credentials)
        return self._service
    
    # ==================== EVENT OPERATIONS ====================
    
    async def create_event(
        self,
        summary: str,
        start_time: datetime,
        end_time: datetime,
        description: str = None,
        location: str = None,
        attendees: List[str] = None,
        send_notifications: bool = True,
        timezone: str = 'UTC',
        calendar_id: str = 'primary'
    ) -> Dict[str, Any]:
        """
        Create a calendar event.
        
        Args:
            summary: Event title
            start_time: Event start time
            end_time: Event end time
            description: Event description
            location: Event location
            attendees: List of attendee email addresses
            send_notifications: Whether to send email notifications
            timezone: Timezone for the event
            calendar_id: Calendar to create event in
            
        Returns:
            Created event data
        """
        try:
            event = {
                'summary': summary,
                'start': {
                    'dateTime': start_time.isoformat(),
                    'timeZone': timezone,
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': timezone,
                },
            }
            
            if description:
                event['description'] = description
            
            if location:
                event['location'] = location
            
            if attendees:
                event['attendees'] = [{'email': email} for email in attendees]
            
            result = self.service.events().insert(
                calendarId=calendar_id,
                body=event,
                sendNotifications=send_notifications
            ).execute()
            
            logger.info(
                "Calendar event created",
                event_id=result.get('id'),
                summary=summary
            )
            
            return {
                'success': True,
                'event_id': result.get('id'),
                'html_link': result.get('htmlLink'),
                'status': result.get('status'),
                'start': result.get('start'),
                'end': result.get('end')
            }
            
        except HttpError as e:
            logger.error("Failed to create event", error=str(e))
            raise CalendarAPIError(f"Failed to create event: {str(e)}")
    
    async def create_meeting(
        self,
        summary: str,
        start_time: datetime,
        duration_minutes: int = 60,
        description: str = None,
        attendees: List[str] = None,
        add_video_conference: bool = True,
        timezone: str = 'UTC'
    ) -> Dict[str, Any]:
        """
        Create a meeting with optional video conference.
        
        Args:
            summary: Meeting title
            start_time: Meeting start time
            duration_minutes: Meeting duration in minutes
            description: Meeting description
            attendees: List of attendee email addresses
            add_video_conference: Whether to add Google Meet
            timezone: Timezone for the meeting
            
        Returns:
            Created meeting data
        """
        try:
            end_time = start_time + timedelta(minutes=duration_minutes)
            
            event = {
                'summary': summary,
                'start': {
                    'dateTime': start_time.isoformat(),
                    'timeZone': timezone,
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': timezone,
                },
            }
            
            if description:
                event['description'] = description
            
            if attendees:
                event['attendees'] = [{'email': email} for email in attendees]
            
            # Add Google Meet
            if add_video_conference:
                event['conferenceData'] = {
                    'createRequest': {
                        'requestId': f"meet-{start_time.timestamp()}",
                        'conferenceSolutionKey': {'type': 'hangoutsMeet'}
                    }
                }
            
            result = self.service.events().insert(
                calendarId='primary',
                body=event,
                conferenceDataVersion=1 if add_video_conference else 0,
                sendNotifications=True
            ).execute()
            
            meet_link = None
            if add_video_conference and result.get('conferenceData'):
                entry_points = result['conferenceData'].get('entryPoints', [])
                for ep in entry_points:
                    if ep.get('entryPointType') == 'video':
                        meet_link = ep.get('uri')
                        break
            
            logger.info(
                "Meeting created",
                event_id=result.get('id'),
                summary=summary,
                has_meet=meet_link is not None
            )
            
            return {
                'success': True,
                'event_id': result.get('id'),
                'html_link': result.get('htmlLink'),
                'meet_link': meet_link,
                'status': result.get('status'),
                'start': result.get('start'),
                'end': result.get('end')
            }
            
        except HttpError as e:
            logger.error("Failed to create meeting", error=str(e))
            raise CalendarAPIError(f"Failed to create meeting: {str(e)}")
    
    async def get_event(
        self,
        event_id: str,
        calendar_id: str = 'primary'
    ) -> Dict[str, Any]:
        """Get a specific event."""
        try:
            result = self.service.events().get(
                calendarId=calendar_id,
                eventId=event_id
            ).execute()
            
            return self._parse_event(result)
            
        except HttpError as e:
            logger.error("Failed to get event", event_id=event_id, error=str(e))
            raise CalendarAPIError(f"Failed to get event: {str(e)}")
    
    async def update_event(
        self,
        event_id: str,
        summary: str = None,
        start_time: datetime = None,
        end_time: datetime = None,
        description: str = None,
        location: str = None,
        attendees: List[str] = None,
        calendar_id: str = 'primary'
    ) -> Dict[str, Any]:
        """Update an existing event."""
        try:
            # Get existing event
            event = self.service.events().get(
                calendarId=calendar_id,
                eventId=event_id
            ).execute()
            
            # Update fields
            if summary:
                event['summary'] = summary
            if description:
                event['description'] = description
            if location:
                event['location'] = location
            if start_time:
                event['start']['dateTime'] = start_time.isoformat()
            if end_time:
                event['end']['dateTime'] = end_time.isoformat()
            if attendees is not None:
                event['attendees'] = [{'email': email} for email in attendees]
            
            result = self.service.events().update(
                calendarId=calendar_id,
                eventId=event_id,
                body=event
            ).execute()
            
            logger.info("Event updated", event_id=event_id)
            
            return {
                'success': True,
                'event_id': result.get('id'),
                'updated': result.get('updated')
            }
            
        except HttpError as e:
            logger.error("Failed to update event", event_id=event_id, error=str(e))
            raise CalendarAPIError(f"Failed to update event: {str(e)}")
    
    async def delete_event(
        self,
        event_id: str,
        calendar_id: str = 'primary',
        send_notifications: bool = True
    ) -> Dict[str, Any]:
        """Delete an event."""
        try:
            self.service.events().delete(
                calendarId=calendar_id,
                eventId=event_id,
                sendNotifications=send_notifications
            ).execute()
            
            logger.info("Event deleted", event_id=event_id)
            
            return {'success': True}
            
        except HttpError as e:
            logger.error("Failed to delete event", event_id=event_id, error=str(e))
            raise CalendarAPIError(f"Failed to delete event: {str(e)}")
    
    async def list_events(
        self,
        time_min: datetime = None,
        time_max: datetime = None,
        max_results: int = 100,
        calendar_id: str = 'primary'
    ) -> List[Dict[str, Any]]:
        """List upcoming events."""
        try:
            kwargs = {
                'calendarId': calendar_id,
                'maxResults': max_results,
                'singleEvents': True,
                'orderBy': 'startTime'
            }
            
            if time_min:
                kwargs['timeMin'] = time_min.isoformat() + 'Z'
            else:
                kwargs['timeMin'] = datetime.utcnow().isoformat() + 'Z'
            
            if time_max:
                kwargs['timeMax'] = time_max.isoformat() + 'Z'
            
            result = self.service.events().list(**kwargs).execute()
            events = result.get('items', [])
            
            return [self._parse_event(e) for e in events]
            
        except HttpError as e:
            logger.error("Failed to list events", error=str(e))
            raise CalendarAPIError(f"Failed to list events: {str(e)}")
    
    async def find_free_slots(
        self,
        time_min: datetime,
        time_max: datetime,
        duration_minutes: int = 60,
        calendar_id: str = 'primary'
    ) -> List[Dict[str, Any]]:
        """Find free time slots in the calendar."""
        try:
            # Get busy times
            body = {
                'timeMin': time_min.isoformat() + 'Z',
                'timeMax': time_max.isoformat() + 'Z',
                'items': [{'id': calendar_id}]
            }
            
            result = self.service.freebusy().query(body=body).execute()
            
            busy_times = result.get('calendars', {}).get(calendar_id, {}).get('busy', [])
            
            # Calculate free slots
            free_slots = []
            current_time = time_min
            
            for busy in busy_times:
                busy_start = datetime.fromisoformat(busy['start'].replace('Z', '+00:00'))
                busy_end = datetime.fromisoformat(busy['end'].replace('Z', '+00:00'))
                
                # If there's a gap before this busy period
                if current_time + timedelta(minutes=duration_minutes) <= busy_start:
                    free_slots.append({
                        'start': current_time.isoformat(),
                        'end': busy_start.isoformat(),
                        'duration_minutes': int((busy_start - current_time).total_seconds() / 60)
                    })
                
                current_time = max(current_time, busy_end)
            
            # Check for slot after last busy period
            if current_time + timedelta(minutes=duration_minutes) <= time_max:
                free_slots.append({
                    'start': current_time.isoformat(),
                    'end': time_max.isoformat(),
                    'duration_minutes': int((time_max - current_time).total_seconds() / 60)
                })
            
            return free_slots
            
        except HttpError as e:
            logger.error("Failed to find free slots", error=str(e))
            raise CalendarAPIError(f"Failed to find free slots: {str(e)}")
    
    def _parse_event(self, event: Dict) -> Dict[str, Any]:
        """Parse event data into structured format."""
        attendees = []
        for att in event.get('attendees', []):
            attendees.append({
                'email': att.get('email'),
                'name': att.get('displayName'),
                'response_status': att.get('responseStatus'),
                'is_organizer': att.get('organizer', False)
            })
        
        meet_link = None
        if event.get('conferenceData'):
            for ep in event['conferenceData'].get('entryPoints', []):
                if ep.get('entryPointType') == 'video':
                    meet_link = ep.get('uri')
                    break
        
        return {
            'id': event.get('id'),
            'summary': event.get('summary'),
            'description': event.get('description'),
            'location': event.get('location'),
            'start': event.get('start'),
            'end': event.get('end'),
            'status': event.get('status'),
            'html_link': event.get('htmlLink'),
            'meet_link': meet_link,
            'attendees': attendees,
            'organizer': event.get('organizer'),
            'created': event.get('created'),
            'updated': event.get('updated')
        }

