import os.path
import ollama
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
MODEL_NAME = "qwen3.5:4b"


def get_gmail_service():
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())
    return build("gmail", "v1", credentials=creds)


def fetch_emails_in_batches(service, max_results=12, batch_size=6, snippet_chars=180):
    results = (
        service.users()
        .messages()
        .list(
            userId="me",
            q="in:anywhere",
            includeSpamTrash=True,
            maxResults=max_results,
        )
        .execute()
    )

    messages = results.get("messages", [])
    if not messages:
        return []

    print(f"Fetched {len(messages)} message ID(s). Reading metadata in batches of {batch_size}...\n")

    parsed_emails = []
    for start in range(0, len(messages), batch_size):
        batch = messages[start : start + batch_size]
        for msg in batch:
            msg_detail = (
                service.users()
                .messages()
                .get(
                    userId="me",
                    id=msg["id"],
                    format="metadata",
                    metadataHeaders=["Subject", "From"],
                )
                .execute()
            )
            headers = msg_detail.get("payload", {}).get("headers", [])
            subject = next((h["value"] for h in headers if h["name"] == "Subject"), "No Subject")
            sender = next((h["value"] for h in headers if h["name"] == "From"), "Unknown Sender")
            snippet = " ".join(msg_detail.get("snippet", "").split())[:snippet_chars]
            labels_str = ", ".join(msg_detail.get("labelIds", []))

            parsed_emails.append(
                f"FROM: {sender}\nSUBJECT: {subject}\nLABELS: {labels_str}\nSNIPPET: {snippet}"
            )

    return [
        "\n---\n".join(parsed_emails[i : i + batch_size])
        for i in range(0, len(parsed_emails), batch_size)
    ]


def stream_batch_summary(batch_text, batch_num, total_batches):
    print(f"\n--- Batch {batch_num}/{total_batches} ({MODEL_NAME}, think=False) ---\n")

    prompt = f"""You are an executive assistant. Summarize the emails below concisely.

Group into:
1. Primary & Important Messages (action items, deadlines, personal/work updates)
2. Promotional & Social Notifications (offers, newsletters, social alerts)
3. Spam / Junk Flagged Emails (brief summary)

EMAILS:
{batch_text}
"""

    stream = ollama.chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        think=False,
        stream=True,
        options={
            "num_ctx": 4096,
            "temperature": 0.2,
        },
    )

    full_response = []
    for chunk in stream:
        content = chunk.get("message", {}).get("content", "")
        if content:
            print(content, end="", flush=True)
            full_response.append(content)

    print("\n")
    return "".join(full_response)


if __name__ == "__main__":
    service = get_gmail_service()
    email_batches = fetch_emails_in_batches(service, max_results=12, batch_size=6, snippet_chars=180)

    if not email_batches:
        print("No emails retrieved.")
    else:
        print("=============================================")
        print("        STREAMED INBOX SYSTEM SUMMARY        ")
        print("=============================================")
        for idx, batch_text in enumerate(email_batches, 1):
            stream_batch_summary(batch_text, idx, len(email_batches))
