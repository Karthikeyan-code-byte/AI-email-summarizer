import base64
from datetime import datetime
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import urllib.error
import urllib.parse
import urllib.request
import ollama
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
MODEL_NAME = "qwen3.5:4b"
CONTEXT_WINDOW = 16384
BASE_DIR = Path(__file__).resolve().parent
SUMMARY_DIR = BASE_DIR / "summaries"
DOWNLOAD_DIR = BASE_DIR / "downloads"

# Set via environment variables: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()


class HTMLTextAndLinkExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text_parts = []
        self.links = []
        self._skip = False

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self._skip = True
        elif tag == "a":
            for k, v in attrs:
                if k == "href" and v and v.startswith(("http://", "https://")):
                    self.links.append(v)

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self._skip = False

    def handle_data(self, data):
        if not self._skip:
            cleaned = data.strip()
            if cleaned:
                self.text_parts.append(cleaned)


def decode_b64url(data_str):
    if not data_str:
        return b""
    padding = "=" * (-len(data_str) % 4)
    return base64.urlsafe_b64decode(data_str + padding)


def extract_body_links_and_images(payload):
    plain_parts = []
    html_parts = []
    links = []
    images = []

    def walk(part):
        mime = part.get("mimeType", "")
        filename = part.get("filename", "")
        body = part.get("body", {})
        data = body.get("data")
        att_id = body.get("attachmentId")

        if mime.startswith("image/") or (
            filename and filename.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp"))
        ):
            images.append(
                {
                    "filename": filename or f"inline_image_{len(images) + 1}.png",
                    "mimeType": mime,
                    "attachmentId": att_id,
                    "data": data,
                }
            )
        elif mime == "text/plain" and data:
            plain_parts.append(decode_b64url(data).decode("utf-8", errors="replace"))
        elif mime == "text/html" and data:
            html_parts.append(decode_b64url(data).decode("utf-8", errors="replace"))

        for sub in part.get("parts", []):
            walk(sub)

    walk(payload)

    body_text = "\n".join(plain_parts).strip()

    for html_doc in html_parts:
        parser = HTMLTextAndLinkExtractor()
        parser.feed(html_doc)
        links.extend(parser.links)
        if not body_text:
            body_text = "\n".join(parser.text_parts).strip()

    raw_urls = re.findall(r"https?://[^\s<>\"')]+", body_text)
    links.extend(raw_urls)

    unique_links = list(dict.fromkeys(links))
    return body_text, unique_links, images


def get_gmail_service():
    creds = None
    token_path = BASE_DIR / "token.json"
    creds_path = BASE_DIR / "credentials.json"
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
            creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json(), encoding="utf-8")
    return build("gmail", "v1", credentials=creds)


def choose_timeframe():
    print("\nSelect which emails you want to summarize:")
    print("  [1] Past 1 Day (last 24 hours)")
    print("  [2] Past 1 Week (last 7 days)")

    while True:
        choice = input("\nEnter 1 or 2: ").strip()
        if choice == "1":
            return "1 Day (Last 24 Hours)", "newer_than:1d", "1d", 20
        if choice == "2":
            return "1 Week (Last 7 Days)", "newer_than:7d", "7d", 40
        print("Invalid input. Please enter 1 for Day or 2 for Week.")


def clean_link_for_prompt(url, max_len=110):
    if len(url) <= max_len:
        return url
    base = url.split("?")[0]
    return base if len(base) <= max_len else url[:max_len] + "..."


def fetch_emails_full(service, gmail_query, max_results=20, max_body_chars=750):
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
        return [], {}

    print(f"Found {len(messages)} email(s) matching '{full_query}'. Reading text and links...\n")

    parsed_emails = []
    email_store = {}

    for idx, msg in enumerate(messages, 1):
        msg_detail = (
            service.users()
            .messages()
            .get(userId="me", id=msg["id"], format="full")
            .execute()
        )
        payload = msg_detail.get("payload", {})
        headers = payload.get("headers", [])
        subject = next((h["value"] for h in headers if h["name"] == "Subject"), "No Subject")
        sender = next((h["value"] for h in headers if h["name"] == "From"), "Unknown Sender")
        date_str = next((h["value"] for h in headers if h["name"] == "Date"), "Unknown Date")
        labels_str = ", ".join(msg_detail.get("labelIds", []))

        body_text, links, images = extract_body_links_and_images(payload)
        if not body_text:
            body_text = msg_detail.get("snippet", "")

        clean_body = re.sub(r"\n{3,}", "\n\n", body_text).strip()
        compact_body = " ".join(clean_body.split())[:max_body_chars]

        prompt_links = [clean_link_for_prompt(u) for u in links[:5]]
        links_block = ", ".join(prompt_links) if prompt_links else "None"
        images_block = ", ".join(img["filename"] for img in images) if images else "None"

        email_store[idx] = {
            "id": msg["id"],
            "subject": subject,
            "sender": sender,
            "date": date_str,
            "full_body": clean_body,
            "links": links,
            "images": images,
        }

        parsed_emails.append(
            f"[EMAIL #{idx}] RECEIVED: {date_str} | FROM: {sender} | SUBJECT: {subject} | LABELS: {labels_str}\n"
            f"IMAGES: {images_block} | LINKS: {links_block}\n"
            f"TEXT: {compact_body}"
        )

    return parsed_emails, email_store


def save_images_for_email(service, email_record, email_idx):
    images = email_record.get("images", [])
    if not images:
        print(f"No image attachments found in Email #{email_idx}.")
        return

    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    for i, img in enumerate(images, 1):
        raw_b64 = img.get("data")
        if not raw_b64 and img.get("attachmentId"):
            att = (
                service.users()
                .messages()
                .attachments()
                .get(
                    userId="me",
                    messageId=email_record["id"],
                    id=img["attachmentId"],
                )
                .execute()
            )
            raw_b64 = att.get("data", "")

        if not raw_b64:
            continue

        img_bytes = decode_b64url(raw_b64)
        safe_name = re.sub(r"[^\w.\-]", "_", img["filename"])
        out_path = DOWNLOAD_DIR / f"email_{email_idx}_{i}_{safe_name}"
        out_path.write_bytes(img_bytes)
        print(f"Saved image -> {out_path}")


def _split_text_chunks(text, limit=3900):
    chunks = []
    current = []
    current_len = 0
    for line in text.splitlines(keepends=True):
        if len(line) > limit:
            if current:
                chunks.append("".join(current))
                current, current_len = [], 0
            for start in range(0, len(line), limit):
                chunks.append(line[start : start + limit])
            continue
        if current_len + len(line) > limit:
            chunks.append("".join(current))
            current, current_len = [line], len(line)
        else:
            current.append(line)
            current_len += len(line)
    if current:
        chunks.append("".join(current))
    return chunks


def send_report_to_telegram(report_text, report_path):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("[Telegram skipped: set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID environment variables to send.]")
        return

    base_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

    try:
        for chunk in _split_text_chunks(report_text, limit=3900):
            payload = urllib.parse.urlencode(
                {
                    "chat_id": TELEGRAM_CHAT_ID,
                    "text": chunk,
                }
            ).encode("utf-8")
            req = urllib.request.Request(f"{base_url}/sendMessage", data=payload, method="POST")
            with urllib.request.urlopen(req, timeout=20) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                if not result.get("ok"):
                    print(f"[Telegram sendMessage failed: {result}]")
                    return

        boundary = f"----WebKitFormBoundary{os.urandom(8).hex()}"
        file_bytes = report_path.read_bytes()
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
            f"{TELEGRAM_CHAT_ID}\r\n"
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="document"; filename="{report_path.name}"\r\n'
            f"Content-Type: text/markdown; charset=utf-8\r\n\r\n"
        ).encode("utf-8") + file_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

        doc_req = urllib.request.Request(
            f"{base_url}/sendDocument",
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        with urllib.request.urlopen(doc_req, timeout=30) as resp:
            doc_result = json.loads(resp.read().decode("utf-8"))
            if doc_result.get("ok"):
                print(f"Sent summary & file '{report_path.name}' to Telegram.")
            else:
                print(f"[Telegram sendDocument failed: {doc_result}]")
    except urllib.error.URLError as exc:
        print(f"[Telegram network error: {exc}]")


def stream_ollama_reply(messages):
    stream = ollama.chat(
        model=MODEL_NAME,
        messages=messages,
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

    print()
    return "".join(chunks)


def build_summary_prompt(timeframe_label, today_str):
    return f"""Analyze all emails from "{timeframe_label}" and produce a clean, structured terminal report.

Rules:
- Reference emails with their number (e.g., [EMAIL #1]) and received date.
- Check email text and links for deadlines, registration dates, and event times.
- Compare every deadline against today's date ({today_str}).
- State the IMPORTANCE of each email (HIGH / MEDIUM / LOW) and WHY it matters.

Output structure:

=== 1. EXECUTIVE OVERVIEW ===
- Total emails analyzed, date span covered, how many need action, and top 2-3 takeaways.

=== 2. EMAIL IMPORTANCE & SUMMARY BREAKDOWN (WITH RECEIVED DATES) ===
[HIGH IMPORTANCE]
- [EMAIL #] Received: <Date> | Sender: <Sender> | Subject: <Subject>
  * Importance & Why: <HIGH — 1 clear sentence>
  * Deadline / Date detected: <Exact date/time or "None">
  * Key Links / Attachments: <Relevant URL or image filename, else "None">
  * Summary: <1-2 crisp sentences>

[MEDIUM IMPORTANCE]
- [EMAIL #] Received: <Date> | Sender: <Sender> | Subject: <Subject>
  * Importance & Why: <MEDIUM — 1 clear sentence>
  * Deadline / Date detected: <Exact date/time or "None">
  * Summary: <1 crisp sentence>

[LOW IMPORTANCE / PROMOTIONS / SPAM]
- Group newsletters, promotions, social alerts, and spam in 2-4 concise bullets.

=== 3. DEADLINE TRACKER ===
- List every deadline or date-sensitive item chronologically:
  * [Due Date / Time] Task or Event — [EMAIL #] Sender / Subject (Status: Overdue / Due Today / Upcoming)
- If none exist, write "No specific deadlines detected."

=== 4. ACTION PLAN (WHAT TO DO NEXT) ===
1. ACT IMMEDIATELY (Urgent / Due Today / Security / Replies Needed Now):
   - <Action item> — ([EMAIL #] From: <Sender> | Reason: <Why now>)

2. DO BEFORE THE DATE (Upcoming Deadlines & Scheduled Tasks):
   - <Action item> — BEFORE <Exact Date/Time> ([EMAIL #] From: <Sender>)

3. HAVE TIME (Low Urgency / Can Wait / Optional Follow-ups):
   - <Action item> — ([EMAIL #] From: <Sender> | Note: <Why it can wait>)
"""


def stream_and_save_summary(emails_list, timeframe_label, tag_slug, run_dt):
    today_str = run_dt.strftime("%A, %B %d, %Y")
    timestamp_str = run_dt.strftime("%Y-%m-%d_%H-%M-%S")
    date_slug = run_dt.strftime("%Y-%m-%d")

    header_block = (
        "=" * 68 + "\n"
        f"EMAIL SUMMARY REPORT  |  TIMEFRAME: {timeframe_label}\n"
        f"GENERATED ON: {today_str} ({run_dt.strftime('%I:%M %p')})  |  MODEL: {MODEL_NAME}\n"
        + "=" * 68
        + "\n\n"
    )
    print(header_block, end="")

    prompt_instructions = build_summary_prompt(timeframe_label, today_str)

    for cap_chars in (38000, 22000, 12000):
        combined_emails = "\n----------------------------------------\n".join(emails_list)
        if len(combined_emails) > cap_chars:
            combined_emails = combined_emails[:cap_chars] + "\n...[Truncated to fit active context window]..."

        system_msg = {
            "role": "system",
            "content": (
                f"You are an executive email assistant. Today's date is {today_str}. "
                f"You have the email text, links, attached image filenames, and received dates "
                f"for '{timeframe_label}'. Give exact quotes, dates, and URLs when asked.\n\n"
                f"EMAILS DATA:\n{combined_emails}"
            ),
        }
        messages = [
            system_msg,
            {"role": "user", "content": prompt_instructions},
        ]

        try:
            summary_text = stream_ollama_reply(messages)
            messages.append({"role": "assistant", "content": summary_text})
            break
        except ollama.ResponseError as exc:
            if exc.status_code == 400 and "context length" in str(exc).lower() and cap_chars != 12000:
                print(f"\n[Context overflow at {cap_chars} chars; retrying with a shorter prompt...]\n")
                continue
            raise

    footer_block = "\n" + "=" * 68 + "\n"
    print(footer_block)

    SUMMARY_DIR.mkdir(parents=True, exist_ok=True)
    out_file = SUMMARY_DIR / f"email_summary_{date_slug}_{tag_slug}_{timestamp_str.split('_')[1]}.md"
    full_report = header_block + summary_text + footer_block
    out_file.write_text(full_report, encoding="utf-8")
    print(f"Saved report to: {out_file}")

    send_report_to_telegram(full_report, out_file)

    return messages


def chat_about_emails(service, messages, email_store):
    print("\nChat commands:")
    print("  - Ask any question about the emails, full text, deadlines, or links")
    print("  - Type '/text <number>'   -> print complete raw text of that email (e.g. /text 2)")
    print("  - Type '/links <number>'  -> list all extracted links from that email (e.g. /links 2)")
    print("  - Type '/images <number>' -> download attached images from that email (e.g. /images 2)")
    print("  - Type 'exit' or 'quit'   -> close chat\n")

    while True:
        try:
            user_q = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting chat.")
            break

        if not user_q:
            continue
        if user_q.lower() in {"exit", "quit"}:
            print("Exiting chat.")
            break

        if user_q.lower().startswith(("/text ", "/links ", "/images ")):
            parts = user_q.split()
            cmd = parts[0].lower()
            if len(parts) == 2 and parts[1].isdigit():
                idx = int(parts[1])
                record = email_store.get(idx)
                if not record:
                    print(f"Email #{idx} not found.\n")
                    continue

                if cmd == "/text":
                    print(f"\n--- FULL TEXT OF EMAIL #{idx}: {record['subject']} ---")
                    print(record["full_body"])
                    print("-" * 55 + "\n")
                elif cmd == "/links":
                    print(f"\n--- LINKS IN EMAIL #{idx}: {record['subject']} ---")
                    if record["links"]:
                        for i, url in enumerate(record["links"], 1):
                            print(f"  {i}. {url}")
                    else:
                        print("  No links found.")
                    print("-" * 55 + "\n")
                elif cmd == "/images":
                    save_images_for_email(service, record, idx)
                    print()
                continue

        enriched_q = user_q
        match = re.search(r"email\s*#?\s*(\d+)", user_q, re.IGNORECASE)
        if match:
            ref_idx = int(match.group(1))
            if ref_idx in email_store:
                rec = email_store[ref_idx]
                enriched_q = (
                    f"{user_q}\n\n"
                    f"[Reference Full Details for EMAIL #{ref_idx}]\n"
                    f"Subject: {rec['subject']}\n"
                    f"From: {rec['sender']}\n"
                    f"Links: {', '.join(rec['links'][:15]) or 'None'}\n"
                    f"Full Text: {rec['full_body'][:3500]}"
                )

        messages.append({"role": "user", "content": enriched_q})
        print("Assistant: ", end="", flush=True)
        reply = stream_ollama_reply(messages)
        messages.append({"role": "assistant", "content": reply})
        print()


if __name__ == "__main__":
    run_dt = datetime.now()
    timeframe_label, gmail_query, tag_slug, max_limit = choose_timeframe()
    service = get_gmail_service()
    emails, email_store = fetch_emails_full(service, gmail_query=gmail_query, max_results=max_limit)

    if not emails:
        print(f"\nNo emails found for {timeframe_label}.")
    else:
        conversation = stream_and_save_summary(emails, timeframe_label, tag_slug, run_dt)
        chat_about_emails(service, conversation, email_store)
