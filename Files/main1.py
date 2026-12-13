from datetime import datetime
import os.path
import ollama
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
MODEL_NAME = "qwen3.5:4b"
CONTEXT_WINDOW = 32768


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


def choose_timeframe():
    print("\nSelect which emails you want to summarize:")
    print("  [1] Past 1 Day (last 24 hours)")
    print("  [2] Past 1 Week (last 7 days)")

    while True:
        choice = input("\nEnter 1 or 2: ").strip()
        if choice == "1":
            return "1 Day (Last 24 Hours)", "newer_than:1d", 25
        if choice == "2":
            return "1 Week (Last 7 Days)", "newer_than:7d", 60
        print("Invalid input. Please enter 1 for Day or 2 for Week.")


def fetch_emails_by_timeframe(service, gmail_query, max_results=25, snippet_chars=300):
    full_query = f"in:anywhere {gmail_query}".strip()
    results = (
        service.users()
        .messages()
        .list(
            userId="me",
            q=full_query,
            includeSpamTrash=True,
            maxResults=max_results,
        )
        .execute()
    )

    messages = results.get("messages", [])
    if not messages:
        return []

    print(f"Found {len(messages)} email(s) matching '{full_query}'. Fetching details...\n")

    parsed_emails = []
    for idx, msg in enumerate(messages, 1):
        msg_detail = (
            service.users()
            .messages()
            .get(
                userId="me",
                id=msg["id"],
                format="metadata",
                metadataHeaders=["Subject", "From", "Date"],
            )
            .execute()
        )
        headers = msg_detail.get("payload", {}).get("headers", [])
        subject = next((h["value"] for h in headers if h["name"] == "Subject"), "No Subject")
        sender = next((h["value"] for h in headers if h["name"] == "From"), "Unknown Sender")
        date_str = next((h["value"] for h in headers if h["name"] == "Date"), "Unknown Date")
        snippet = " ".join(msg_detail.get("snippet", "").split())[:snippet_chars]
        labels_str = ", ".join(msg_detail.get("labelIds", []))

        parsed_emails.append(
            f"[{idx}] RECEIVED: {date_str}\n"
            f"FROM: {sender}\n"
            f"SUBJECT: {subject}\n"
            f"LABELS: {labels_str}\n"
            f"SNIPPET: {snippet}"
        )

    return parsed_emails


def stream_structured_summary(emails_list, timeframe_label):
    combined_emails = "\n----------------------------------------\n".join(emails_list)
    today_str = datetime.now().strftime("%A, %B %d, %Y")

    print("=" * 68)
    print(f"EMAIL SUMMARY REPORT  |  TIMEFRAME: {timeframe_label}")
    print(f"TODAY'S DATE: {today_str}  |  MODEL: {MODEL_NAME}")
    print("=" * 68 + "\n")

    prompt = f"""You are an executive email assistant. Today's date is {today_str}.
Analyze all emails from "{timeframe_label}" and produce a clean, structured, easy-to-read terminal report.

Follow these rules strictly:
- Compare every deadline, due date, exam/submission date, event date, or expiry mentioned in the emails against today's date ({today_str}).
- Clearly state the IMPORTANCE of each email (HIGH / MEDIUM / LOW) and WHY it matters.
- Use clean plain-text headings and bullet points (no raw markdown tables).

Use this exact output structure:

=== 1. EXECUTIVE OVERVIEW ===
- Total emails analyzed, how many need action, and the top 2-3 most important takeaways.

=== 2. EMAIL IMPORTANCE & SUMMARY BREAKDOWN ===
List every notable email grouped by importance:

[HIGH IMPORTANCE]
- Sender | Subject (Received: Date)
  * Why it is important: <1 clear sentence>
  * Deadline / Date detected: <Exact date/time if found, or "None">
  * Summary: <1-2 crisp sentences>

[MEDIUM IMPORTANCE]
- Sender | Subject (Received: Date)
  * Why it is important: <1 clear sentence>
  * Deadline / Date detected: <Exact date/time if found, or "None">
  * Summary: <1 crisp sentence>

[LOW IMPORTANCE / PROMOTIONS / SPAM]
- Briefly group newsletters, promotional offers, social alerts, and spam/junk emails in 2-4 concise bullets.

=== 3. DEADLINE TRACKER ===
- List every deadline or date-sensitive item found in chronological order:
  * [Due Date / Time] Task or Event — Sender / Subject (Status: Overdue / Due Today / Upcoming)
- If no deadlines exist, write "No specific deadlines detected."

=== 4. ACTION PLAN (WHAT TO DO NEXT) ===
Categorize every required action into these three buckets based on urgency and today's date ({today_str}):

1. ACT IMMEDIATELY (Urgent / Due Today / Security / Replies Needed Now):
   - <Action item> — (From: <Sender> | Reason: <Why now>)

2. DO BEFORE THE DATE (Upcoming Deadlines & Scheduled Tasks):
   - <Action item> — BEFORE <Exact Date/Time> (From: <Sender>)

3. HAVE TIME (Low Urgency / Can Wait / Optional Follow-ups):
   - <Action item> — (From: <Sender> | Note: <Why it can wait>)

(Write "None" under any bucket that has no items.)

EMAILS DATA:
{combined_emails}
"""

    stream = ollama.chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        think=False,
        stream=True,
        options={
            "num_ctx": CONTEXT_WINDOW,
            "temperature": 0.2,
        },
    )

    chunks = []
    for chunk in stream:
        content = chunk.get("message", {}).get("content", "")
        if content:
            print(content, end="", flush=True)
            chunks.append(content)

    print("\n" + "=" * 68)
    return "".join(chunks)


if __name__ == "__main__":
    timeframe_label, gmail_query, max_limit = choose_timeframe()
    service = get_gmail_service()
    emails = fetch_emails_by_timeframe(service, gmail_query=gmail_query, max_results=max_limit)

    if not emails:
        print(f"\nNo emails found for {timeframe_label}.")
    else:
        stream_structured_summary(emails, timeframe_label)
