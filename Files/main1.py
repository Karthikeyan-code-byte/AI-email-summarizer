import os.path
import ollama
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

def get_gmail_service():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    return build('gmail', 'v1', credentials=creds)

def fetch_all_emails(service, max_results=20):
    # 'in:anywhere' forces search across Inbox, Sent, Read, Unread, Promotions, Spam, and Trash
    # includeSpamTrash=True ensures Spam/Trash items aren't filtered out by the API
    results = service.users().messages().list(
        userId='me', 
        q='in:anywhere', 
        includeSpamTrash=True, 
        maxResults=max_results
    ).execute()
    
    messages = results.get('messages', [])

    if not messages:
        return None

    email_data = []
    print(f"Fetched {len(messages)} total email(s) across all categories (Inboxes, Spam, Promotions, etc.)...\n")

    for idx, msg in enumerate(messages, 1):
        msg_detail = service.users().messages().get(userId='me', id=msg['id'], format='full').execute()
        headers = msg_detail['payload']['headers']

        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
        sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown Sender')
        snippet = msg_detail.get('snippet', '')
        
        # Capture internal Gmail labels (e.g., SPAM, CATEGORY_PROMOTIONS, UNREAD)
        label_ids = msg_detail.get('labelIds', [])
        labels_str = ", ".join(label_ids)

        email_data.append(f"[{idx}] FROM: {sender}\nSUBJECT: {subject}\nLABELS: {labels_str}\nCONTENT: {snippet}\n---")

    return "\n".join(email_data)

def generate_summary(email_text):
    if not email_text:
        return "No emails retrieved."

    print("Sending emails to Qwen3.5:4b running locally on your RTX 4050...\n")

    prompt = f"""
    You are an executive assistant. Below is a collection of emails spanning my entire Gmail account (Read, Unread, Spam, Promotions, Primary).
    Analyze them and generate a organized terminal report.

    Structure the summary as follows:
    1. Primary & Important Messages (Action items, personal/work updates)
    2. Promotional & Social Notifications (Offers, newsletters, social media)
    3. Spam / Junk Flagged Emails (Briefly summarize anything moved to spam)

    EMAILS DATA:
    {email_text}
    """

    response = ollama.chat(model='qwen3.5:4b', messages=[
        {'role': 'user', 'content': prompt}
    ])

    return response['message']['content']

if __name__ == '__main__':
    service = get_gmail_service()
    
    # Adjust max_results as needed (e.g., 20 or 50 emails)
    raw_emails = fetch_all_emails(service, max_results=20) 
    summary_report = generate_summary(raw_emails)

    print("\n=============================================")
    print("        COMPLETE INBOX SYSTEM SUMMARY        ")
    print("=============================================\n")
    print(summary_report)
