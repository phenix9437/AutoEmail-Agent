"""
Gmail API Service - Read, send, and manage emails.
"""
import base64
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, List, Dict, Any
from datetime import datetime
import structlog

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.core.config import settings
from app.utils.security import decrypt_token
from app.utils.exceptions import GmailAPIError
from app.models.user import User

logger = structlog.get_logger()


class GmailService:
    """Service for interacting with Gmail API."""
    
    def __init__(self, user: User):
        """
        Initialize Gmail service with user credentials.
        
        Args:
            user: User model with OAuth tokens
        """
        self.user = user
        self._service = None
    
    def _get_credentials(self) -> Credentials:
        """Get Google credentials from user's stored tokens."""
        if not self.user.oauth_token:
            raise GmailAPIError("User has no OAuth token stored")
        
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
            logger.error("Failed to get credentials", error=str(e))
            raise GmailAPIError(f"Failed to get credentials: {str(e)}")
    
    @property
    def service(self):
        """Get or create Gmail API service."""
        if not self._service:
            credentials = self._get_credentials()
            self._service = build('gmail', 'v1', credentials=credentials)
        return self._service
    
    # ==================== INBOX OPERATIONS ====================
    
    async def get_messages(
        self,
        max_results: int = 100,
        query: str = None,
        label_ids: List[str] = None,
        page_token: str = None,
        include_spam_trash: bool = False
    ) -> Dict[str, Any]:
        """
        Get list of messages from inbox.
        
        Args:
            max_results: Maximum number of messages to return
            query: Gmail search query (e.g., "is:unread", "from:example.com")
            label_ids: List of label IDs to filter by
            page_token: Token for pagination
            include_spam_trash: Whether to include spam and trash
            
        Returns:
            Dict with messages list and next page token
        """
        try:
            kwargs = {
                'userId': 'me',
                'maxResults': max_results,
                'includeSpamTrash': include_spam_trash
            }
            
            if query:
                kwargs['q'] = query
            if label_ids:
                kwargs['labelIds'] = label_ids
            if page_token:
                kwargs['pageToken'] = page_token
            
            result = self.service.users().messages().list(**kwargs).execute()
            
            messages = result.get('messages', [])
            next_page_token = result.get('nextPageToken')
            result_size_estimate = result.get('resultSizeEstimate', 0)
            
            logger.info(
                "Fetched messages",
                count=len(messages),
                estimate=result_size_estimate
            )
            
            return {
                'messages': messages,
                'next_page_token': next_page_token,
                'result_size_estimate': result_size_estimate
            }
            
        except HttpError as e:
            logger.error("Gmail API error", error=str(e))
            raise GmailAPIError(f"Failed to get messages: {str(e)}")
    
    async def get_message(
        self,
        message_id: str,
        format: str = 'full'
    ) -> Dict[str, Any]:
        """
        Get a single message by ID.
        
        Args:
            message_id: Gmail message ID
            format: Response format ('minimal', 'full', 'raw', 'metadata')
            
        Returns:
            Message data
        """
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format=format
            ).execute()
            
            return self._parse_message(message)
            
        except HttpError as e:
            logger.error("Failed to get message", message_id=message_id, error=str(e))
            raise GmailAPIError(f"Failed to get message: {str(e)}")
    
    def _parse_message(self, message: Dict) -> Dict[str, Any]:
        """Parse Gmail message into structured format."""
        headers = {}
        payload = message.get('payload', {})
        
        # Extract headers
        for header in payload.get('headers', []):
            name = header.get('name', '').lower()
            value = header.get('value', '')
            headers[name] = value
        
        # Parse sender
        from_header = headers.get('from', '')
        from_name, from_email = self._parse_email_address(from_header)
        
        # Parse recipients
        to_emails = self._parse_recipients(headers.get('to', ''))
        cc_emails = self._parse_recipients(headers.get('cc', ''))
        bcc_emails = self._parse_recipients(headers.get('bcc', ''))
        
        # Get body
        body_text, body_html = self._extract_body(payload)
        
        # Get attachments
        attachments = self._extract_attachments(payload)
        
        # Parse date
        received_at = None
        date_header = headers.get('date')
        if date_header:
            try:
                from email.utils import parsedate_to_datetime
                received_at = parsedate_to_datetime(date_header)
            except:
                pass
        
        return {
            'id': message.get('id'),
            'thread_id': message.get('threadId'),
            'label_ids': message.get('labelIds', []),
            'snippet': message.get('snippet', ''),
            'subject': headers.get('subject', ''),
            'from_email': from_email,
            'from_name': from_name,
            'to_emails': to_emails,
            'cc_emails': cc_emails,
            'bcc_emails': bcc_emails,
            'reply_to': headers.get('reply-to', ''),
            'body_text': body_text,
            'body_html': body_html,
            'attachments': attachments,
            'has_attachments': len(attachments) > 0,
            'received_at': received_at,
            'is_unread': 'UNREAD' in message.get('labelIds', []),
            'is_starred': 'STARRED' in message.get('labelIds', []),
            'is_important': 'IMPORTANT' in message.get('labelIds', []),
            'raw_headers': headers
        }
    
    def _parse_email_address(self, address: str) -> tuple:
        """Parse email address string into name and email."""
        import re
        match = re.match(r'^(.+?)\s*<(.+?)>$', address.strip())
        if match:
            return match.group(1).strip().strip('"'), match.group(2).strip()
        return '', address.strip()
    
    def _parse_recipients(self, recipients: str) -> List[str]:
        """Parse recipients string into list of emails."""
        if not recipients:
            return []
        
        emails = []
        for part in recipients.split(','):
            _, email = self._parse_email_address(part)
            if email:
                emails.append(email)
        return emails
    
    def _extract_body(self, payload: Dict) -> tuple:
        """Extract text and HTML body from message payload."""
        body_text = ''
        body_html = ''
        
        def extract_from_parts(parts):
            nonlocal body_text, body_html
            
            for part in parts:
                mime_type = part.get('mimeType', '')
                body_data = part.get('body', {}).get('data', '')
                
                if body_data:
                    decoded = base64.urlsafe_b64decode(body_data).decode('utf-8', errors='ignore')
                    
                    if mime_type == 'text/plain' and not body_text:
                        body_text = decoded
                    elif mime_type == 'text/html' and not body_html:
                        body_html = decoded
                
                # Recurse into nested parts
                if 'parts' in part:
                    extract_from_parts(part['parts'])
        
        # Check if payload itself has body
        if payload.get('body', {}).get('data'):
            decoded = base64.urlsafe_b64decode(
                payload['body']['data']
            ).decode('utf-8', errors='ignore')
            
            mime_type = payload.get('mimeType', '')
            if 'text/plain' in mime_type:
                body_text = decoded
            elif 'text/html' in mime_type:
                body_html = decoded
        
        # Check parts
        if 'parts' in payload:
            extract_from_parts(payload['parts'])
        
        return body_text, body_html
    
    def _extract_attachments(self, payload: Dict) -> List[Dict]:
        """Extract attachment metadata from message payload."""
        attachments = []
        
        def extract_from_parts(parts):
            for part in parts:
                filename = part.get('filename', '')
                if filename:
                    attachments.append({
                        'name': filename,
                        'mime_type': part.get('mimeType', ''),
                        'size': part.get('body', {}).get('size', 0),
                        'attachment_id': part.get('body', {}).get('attachmentId', '')
                    })
                
                if 'parts' in part:
                    extract_from_parts(part['parts'])
        
        if 'parts' in payload:
            extract_from_parts(payload['parts'])
        
        return attachments
    
    # ==================== SEND OPERATIONS ====================
    
    async def send_email(
        self,
        to: List[str],
        subject: str,
        body_text: str = None,
        body_html: str = None,
        cc: List[str] = None,
        bcc: List[str] = None,
        reply_to_message_id: str = None,
        thread_id: str = None
    ) -> Dict[str, Any]:
        """
        Send an email.
        
        Args:
            to: List of recipient email addresses
            subject: Email subject
            body_text: Plain text body
            body_html: HTML body
            cc: CC recipients
            bcc: BCC recipients
            reply_to_message_id: Message ID to reply to
            thread_id: Thread ID for threading
            
        Returns:
            Sent message data
        """
        try:
            message = self._create_message(
                to=to,
                subject=subject,
                body_text=body_text,
                body_html=body_html,
                cc=cc,
                bcc=bcc,
                reply_to_message_id=reply_to_message_id
            )
            
            send_kwargs = {'userId': 'me', 'body': message}
            
            # Add thread ID for replies
            if thread_id:
                send_kwargs['body']['threadId'] = thread_id
            
            result = self.service.users().messages().send(**send_kwargs).execute()
            
            logger.info("Email sent", message_id=result.get('id'))
            
            return {
                'success': True,
                'message_id': result.get('id'),
                'thread_id': result.get('threadId')
            }
            
        except HttpError as e:
            logger.error("Failed to send email", error=str(e))
            raise GmailAPIError(f"Failed to send email: {str(e)}")
    
    def _create_message(
        self,
        to: List[str],
        subject: str,
        body_text: str = None,
        body_html: str = None,
        cc: List[str] = None,
        bcc: List[str] = None,
        reply_to_message_id: str = None
    ) -> Dict:
        """Create email message in Gmail API format."""
        
        if body_html:
            msg = MIMEMultipart('alternative')
            if body_text:
                msg.attach(MIMEText(body_text, 'plain'))
            msg.attach(MIMEText(body_html, 'html'))
        else:
            msg = MIMEText(body_text or '', 'plain')
        
        msg['to'] = ', '.join(to)
        msg['subject'] = subject
        
        if cc:
            msg['cc'] = ', '.join(cc)
        if bcc:
            msg['bcc'] = ', '.join(bcc)
        
        # Add reply headers
        if reply_to_message_id:
            msg['In-Reply-To'] = reply_to_message_id
            msg['References'] = reply_to_message_id
        
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode('utf-8')
        
        return {'raw': raw}
    
    async def create_draft(
        self,
        to: List[str],
        subject: str,
        body_text: str = None,
        body_html: str = None,
        cc: List[str] = None,
        reply_to_message_id: str = None,
        thread_id: str = None
    ) -> Dict[str, Any]:
        """Create a draft email."""
        try:
            message = self._create_message(
                to=to,
                subject=subject,
                body_text=body_text,
                body_html=body_html,
                cc=cc,
                reply_to_message_id=reply_to_message_id
            )
            
            draft_body = {'message': message}
            if thread_id:
                draft_body['message']['threadId'] = thread_id
            
            result = self.service.users().drafts().create(
                userId='me',
                body=draft_body
            ).execute()
            
            logger.info("Draft created", draft_id=result.get('id'))
            
            return {
                'success': True,
                'draft_id': result.get('id'),
                'message_id': result.get('message', {}).get('id')
            }
            
        except HttpError as e:
            logger.error("Failed to create draft", error=str(e))
            raise GmailAPIError(f"Failed to create draft: {str(e)}")
    
    # ==================== LABEL OPERATIONS ====================
    
    async def get_labels(self) -> List[Dict]:
        """Get all labels for the user."""
        try:
            result = self.service.users().labels().list(userId='me').execute()
            return result.get('labels', [])
        except HttpError as e:
            logger.error("Failed to get labels", error=str(e))
            raise GmailAPIError(f"Failed to get labels: {str(e)}")
    
    async def modify_labels(
        self,
        message_id: str,
        add_labels: List[str] = None,
        remove_labels: List[str] = None
    ) -> Dict[str, Any]:
        """Modify labels on a message."""
        try:
            body = {}
            if add_labels:
                body['addLabelIds'] = add_labels
            if remove_labels:
                body['removeLabelIds'] = remove_labels
            
            result = self.service.users().messages().modify(
                userId='me',
                id=message_id,
                body=body
            ).execute()
            
            logger.info(
                "Labels modified",
                message_id=message_id,
                added=add_labels,
                removed=remove_labels
            )
            
            return {
                'success': True,
                'label_ids': result.get('labelIds', [])
            }
            
        except HttpError as e:
            logger.error("Failed to modify labels", error=str(e))
            raise GmailAPIError(f"Failed to modify labels: {str(e)}")
    
    async def mark_as_read(self, message_id: str) -> Dict[str, Any]:
        """Mark message as read."""
        return await self.modify_labels(message_id, remove_labels=['UNREAD'])
    
    async def mark_as_unread(self, message_id: str) -> Dict[str, Any]:
        """Mark message as unread."""
        return await self.modify_labels(message_id, add_labels=['UNREAD'])
    
    async def star_message(self, message_id: str) -> Dict[str, Any]:
        """Star a message."""
        return await self.modify_labels(message_id, add_labels=['STARRED'])
    
    async def unstar_message(self, message_id: str) -> Dict[str, Any]:
        """Unstar a message."""
        return await self.modify_labels(message_id, remove_labels=['STARRED'])
    
    async def archive_message(self, message_id: str) -> Dict[str, Any]:
        """Archive a message (remove from inbox)."""
        return await self.modify_labels(message_id, remove_labels=['INBOX'])
    
    async def trash_message(self, message_id: str) -> Dict[str, Any]:
        """Move message to trash."""
        try:
            self.service.users().messages().trash(
                userId='me',
                id=message_id
            ).execute()
            
            logger.info("Message trashed", message_id=message_id)
            return {'success': True}
            
        except HttpError as e:
            logger.error("Failed to trash message", error=str(e))
            raise GmailAPIError(f"Failed to trash message: {str(e)}")
    
    async def untrash_message(self, message_id: str) -> Dict[str, Any]:
        """Restore message from trash."""
        try:
            self.service.users().messages().untrash(
                userId='me',
                id=message_id
            ).execute()
            
            logger.info("Message untrashed", message_id=message_id)
            return {'success': True}
            
        except HttpError as e:
            logger.error("Failed to untrash message", error=str(e))
            raise GmailAPIError(f"Failed to untrash message: {str(e)}")
    
    async def delete_message(self, message_id: str) -> Dict[str, Any]:
        """Permanently delete a message."""
        try:
            self.service.users().messages().delete(
                userId='me',
                id=message_id
            ).execute()
            
            logger.info("Message deleted", message_id=message_id)
            return {'success': True}
            
        except HttpError as e:
            logger.error("Failed to delete message", error=str(e))
            raise GmailAPIError(f"Failed to delete message: {str(e)}")
    
    # ==================== THREAD OPERATIONS ====================
    
    async def get_thread(self, thread_id: str) -> Dict[str, Any]:
        """Get all messages in a thread."""
        try:
            result = self.service.users().threads().get(
                userId='me',
                id=thread_id,
                format='full'
            ).execute()
            
            messages = [
                self._parse_message(msg) 
                for msg in result.get('messages', [])
            ]
            
            return {
                'id': result.get('id'),
                'messages': messages,
                'message_count': len(messages)
            }
            
        except HttpError as e:
            logger.error("Failed to get thread", thread_id=thread_id, error=str(e))
            raise GmailAPIError(f"Failed to get thread: {str(e)}")
    
    # ==================== SYNC OPERATIONS ====================
    
    async def sync_inbox(
        self,
        max_results: int = 500,
        since_date: datetime = None
    ) -> List[Dict]:
        """
        Sync inbox messages.
        
        Args:
            max_results: Maximum messages to sync
            since_date: Only sync messages after this date
            
        Returns:
            List of parsed messages
        """
        query_parts = []
        
        if since_date:
            query_parts.append(f"after:{since_date.strftime('%Y/%m/%d')}")
        
        query = ' '.join(query_parts) if query_parts else None
        
        all_messages = []
        page_token = None
        
        while len(all_messages) < max_results:
            batch_size = min(100, max_results - len(all_messages))
            
            result = await self.get_messages(
                max_results=batch_size,
                query=query,
                page_token=page_token
            )
            
            message_ids = [m['id'] for m in result.get('messages', [])]
            
            for msg_id in message_ids:
                try:
                    parsed = await self.get_message(msg_id)
                    all_messages.append(parsed)
                except Exception as e:
                    logger.warning(f"Failed to parse message {msg_id}: {e}")
            
            page_token = result.get('next_page_token')
            if not page_token:
                break
        
        logger.info("Inbox synced", count=len(all_messages))
        return all_messages
    
    async def get_profile(self) -> Dict[str, Any]:
        """Get user's Gmail profile."""
        try:
            result = self.service.users().getProfile(userId='me').execute()
            return {
                'email': result.get('emailAddress'),
                'messages_total': result.get('messagesTotal'),
                'threads_total': result.get('threadsTotal'),
                'history_id': result.get('historyId')
            }
        except HttpError as e:
            logger.error("Failed to get profile", error=str(e))
            raise GmailAPIError(f"Failed to get profile: {str(e)}")

