import os
import base64
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from email.message import EmailMessage

import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import config

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

class GmailService:
    def __init__(self, config_name="default"):
        self.config = config[config_name]
        self.creds = None
        self.service = None
        self.authenticate()

    def authenticate(self):
        """Shows basic usage of the Gmail API.
        Lists the user's Gmail labels.
        """
        token_path = self.config.GMAIL_TOKEN_PATH
        creds_path = self.config.GMAIL_CREDENTIALS_PATH

        if os.path.exists(token_path):
            self.creds = Credentials.from_authorized_user_file(token_path, SCOPES)
            
        # If there are no (valid) credentials available, let the user log in.
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                if not os.path.exists(creds_path):
                    print(f"Warning: {creds_path} not found. Please download OAuth credentials from Google Cloud Console.")
                    return
                flow = InstalledAppFlow.from_client_secrets_file(creds_path, SCOPES)
                self.creds = flow.run_local_server(port=8080)
            
            # Save the credentials for the next run
            with open(token_path, 'w') as token:
                token.write(self.creds.to_json())

        try:
            self.service = build('gmail', 'v1', credentials=self.creds)
        except HttpError as error:
            print(f'An error occurred: {error}')

    def get_unread_emails(self, query="is:unread has:attachment"):
        """Fetch unread emails that have attachments."""
        if not self.service:
            print("Gmail Service not authenticated.")
            return []

        try:
            results = self.service.users().messages().list(userId='me', q=query).execute()
            messages = results.get('messages', [])
            return messages
        except HttpError as error:
            print(f'An error occurred fetching emails: {error}')
            return []

    def get_email_details(self, msg_id):
        """Get the full details of an email."""
        if not self.service:
            return None
            
        try:
            message = self.service.users().messages().get(userId='me', id=msg_id, format='full').execute()
            
            headers = message['payload'].get('headers', [])
            subject = next((header['value'] for header in headers if header['name'].lower() == 'subject'), "No Subject")
            sender = next((header['value'] for header in headers if header['name'].lower() == 'from'), "Unknown Sender")
            
            return {
                "id": message['id'],
                "threadId": message['threadId'],
                "subject": subject,
                "sender": sender,
                "payload": message['payload']
            }
        except HttpError as error:
            print(f'An error occurred fetching email details: {error}')
            return None

    def download_attachment(self, msg_id, payload, save_dir="resume/downloads"):
        """Download attachments from an email."""
        if not self.service:
            return None
            
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)

        downloaded_files = []
        parts = payload.get('parts', [])
        
        for part in parts:
            if part['filename']:
                # Usually resumes are PDFs or DOCX
                if part['filename'].lower().endswith(('.pdf', '.docx')):
                    attachment_id = part['body'].get('attachmentId')
                    if attachment_id:
                        try:
                            attachment = self.service.users().messages().attachments().get(
                                userId='me', messageId=msg_id, id=attachment_id
                            ).execute()
                            
                            file_data = base64.urlsafe_b64decode(attachment['data'].encode('UTF-8'))
                            
                            # Clean filename
                            safe_filename = "".join([c for c in part['filename'] if c.isalpha() or c.isdigit() or c in (' ', '.', '_', '-')]).rstrip()
                            filepath = os.path.join(save_dir, f"{msg_id}_{safe_filename}")
                            
                            with open(filepath, 'wb') as f:
                                f.write(file_data)
                                
                            downloaded_files.append(filepath)
                        except HttpError as error:
                            print(f'An error occurred downloading attachment: {error}')
        
        return downloaded_files

    def mark_as_read(self, msg_id):
        """Remove UNREAD label from an email."""
        if not self.service:
            return
            
        try:
            self.service.users().messages().modify(
                userId='me', 
                id=msg_id, 
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
        except HttpError as error:
            print(f'An error occurred marking as read: {error}')

    def send_reply(self, thread_id, to_email, subject, reply_text):
        """Send an HR reply to the applicant."""
        if not self.service:
            return False
            
        try:
            message = EmailMessage()
            
            # Create a beautifully formatted HTML version
            # Replace newlines with <br> tags for HTML
            formatted_text = reply_text.replace('\n', '<br>')
            html_content = f"""
            <html>
                <body style="font-family: 'Inter', 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; font-size: 15px; color: #2c3e50; line-height: 1.6; max-width: 600px;">
                    {formatted_text}
                </body>
            </html>
            """
            
            # Set plain text as fallback
            message.set_content(reply_text)
            # Set HTML as primary
            message.add_alternative(html_content, subtype='html')
            
            message['To'] = to_email
            message['From'] = 'me'
            message['Subject'] = f"Re: {subject}"
            
            # encoded message
            encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
            
            create_message = {
                'raw': encoded_message,
                'threadId': thread_id
            }
            
            send_message = (self.service.users().messages().send(userId="me", body=create_message).execute())
            print(f'Message Id: {send_message["id"]} sent successfully.')
            return True
        except HttpError as error:
            print(f'An error occurred sending reply: {error}')
            return False

# Quick test stub if run directly
if __name__ == "__main__":
    gmail = GmailService()
    if gmail.service:
        print("Successfully connected to Gmail API!")
    else:
        print("Failed to connect to Gmail API.")
