# AI-email-summarizer

# 🤖 AI Email Assistant

A local **Gmail summarization, deadline tracking, and Telegram reporting tool** built with **Python**, the **Gmail API**, and **Ollama (`qwen3.5:4b`)**. 
It reads recent emails (`in:anywhere` across past 1 day or past 7 days), extracts plain/HTML text, links, and image attachments, generates a structured priority and action report locally on your machine, saves the report to `summaries/`, delivers the summary and `.md` file to Telegram, and opens an interactive follow-up chat in the terminal.

All email summarization runs **locally via Ollama** so your email contents are not sent to external cloud LLM APIs.

---

## ✨ Features

- 📧 Read recent emails via the **Gmail API** (`in:anywhere newer_than:1d` or `newer_than:7d`, including spam/trash)
- 🔐 **OAuth 2.0** authentication (`credentials.json` + `token.json`)
- 📅 Interactive timeframe selection:
  - **1 Day (Last 24 Hours)**
  - **1 Week (Last 7 Days)**
- 🤖 Local LLM summarization using **Ollama (`qwen3.5:4b`)** with `num_ctx` (`16384`) and automatic prompt character-cap fallback (`38000` → `22000` → `12000`) to prevent context overflow errors
- ⭐ Importance & priority breakdown (**High**, **Medium**, **Low / Promotions / Spam**) with received dates and reasons
- 📅 Chronological **Deadline Tracker** comparing dates against today's date (`Overdue` / `Due Today` / `Upcoming`)
- ✅ Three-tier **Action Plan**:
  1. **Act Immediately**
  2. **Do Before the Date**
  3. **Have Time**
- 🔗 URL extraction & tracking-parameter cleanup for prompts while preserving full links
- 💾 Automatic report saving to `summaries/` (`email_summary_<YYYY-MM-DD>_<1d|7d>_<HH-MM-SS>.md`)
- 📲 Automatic **Telegram Bot** delivery (chunked text messages + `.md` document upload via `sendMessage` and `sendDocument`)
- 💬 Interactive terminal follow-up chat with commands:
  - `/text <number>` — print full raw body of an email
  - `/links <number>` — list all extracted URLs from an email
  - `/images <number>` — save attached images to `downloads/`

---

## 🛠 Technologies Used

- **Python 3.11+** (tested with Python 3.14 on Windows)
- **Gmail API** & **Google Auth / API Python Client** (`google-auth`, `google-auth-oauthlib`, `google-api-python-client`)
- **Ollama** (`ollama` Python client)
- **Qwen 3.5:4b** (`qwen3.5:4b`) local model
- **Telegram Bot API** (via `urllib.request`)

---

## 📂 Project Structure


ai email summarizer/
│
├── summarize.py
├── credentials.json
├── token.json          # Generated automatically after OAuth login
├── requirements.txt
│
├── summaries/          # Generated Markdown summary reports
├── downloads/          # Images saved via /images <number>
└── README.md

⚙ Installation
1. Clone the Repository
git clone [https://github.com/](https://github.com/)<your-username>/AI-email-summarizer.git
cd AI-email-summarizer

2. Install Python Dependencies
If using requirements.txt:

pip install -r requirements.txt

Or install the required packages directly:

pip install ollama google-api-python-client google-auth-httplib2 google-auth-oauthlib

4. Install Ollama
Download and install Ollama from:
https://ollama.com

5. Download the AI Model & Configure Context Length
Pull the local model:
ollama pull qwen3.5:4b

Open Ollama Settings and set Context length to 16k (or 32k depending on available VRAM—16384 keeps qwen3.5:4b 100% on a 6 GB GPU without CPU spillover).
If the model was already loaded with an older context setting, unload it so the new setting applies:

ollama stop qwen3.5:4b

6. Configure Gmail API
Go to Google Cloud Console and create a new project.

Enable the Gmail API under APIs & Services → Library.

Configure the OAuth consent screen (add your Gmail address as a Test User if in Testing mode).

Go to Credentials → Create Credentials → OAuth client ID and choose Desktop app.

Download the JSON credentials file, rename it to credentials.json, and place it in the project folder alongside summarize.py.

7. Configure Telegram Bot (Optional, for Automatic Delivery)

Open Telegram, message @BotFather, run /newbot, and copy your Bot Token.

Open a chat with your newly created bot and send /start (or any message).

Retrieve your numeric chat_id using https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates or @userinfobot.

Set environment variables before running the script:

PowerShell:
$env:TELEGRAM_BOT_TOKEN = "your_bot_token_here"
$env:TELEGRAM_CHAT_ID = "your_chat_id_here"

Command Prompt (cmd):
set TELEGRAM_BOT_TOKEN=your_bot_token_here
set TELEGRAM_CHAT_ID=your_chat_id_here
(If TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is not set, Telegram delivery is skipped automatically and the report is still saved locally.)

▶ Running the Project
From the project folder:

PowerShell:
py -u .\summarize.py
Command Prompt / Terminal:
python summarize.py

On the first run, a browser window will open for Google OAuth sign-in and save token.json locally for future runs.
Interactive Chat Commands After Summary
Ask any follow-up question about the fetched emails, deadlines, or links (mentioning email <number> automatically injects that email's full text and links into your query)

/text <number> — view full raw text of email #<number>
/links <number> — view all extracted links for email #<number>
/images <number> — download attached images from email #<number> into downloads/
exit or quit — close the chat session

📋 Application Workflow
Start Program (summarize.py)
      │
      ▼
Select Timeframe (1 Day or 1 Week)
      │
      ▼
Authenticate Gmail OAuth2 & Fetch Emails
      │
      ▼
Extract Body Text, Links & Image Metadata
      │
      ▼
Stream Summary via Ollama (qwen3.5:4b)
      │
      ▼
Save Report to summaries/
      │
      ▼
Send Summary & .md File to Telegram
      │
      ▼
Interactive Follow-Up Chat (/text, /links, /images)

📊 AI Output Structure
Each generated report includes:
Executive Overview — total emails analyzed, date span covered, action count, and top takeaways

Email Importance & Summary Breakdown — categorized into High, Medium, and Low / Promotions / Spam with received dates, deadlines, key links, and summaries

Deadline Tracker — chronological list of detected deadlines marked as Overdue, Due Today, or Upcoming

Action Plan — prioritized into Act Immediately, Do Before the Date, and Have Time

🔒 Privacy & Security
All AI summarization runs locally on your machine using Ollama (qwen3.5:4b)—no email text is sent to cloud LLM providers.
Add credentials.json, token.json, summaries/, and downloads/ to .gitignore, and keep your TELEGRAM_BOT_TOKEN in environment variables rather than hardcoding it in source files.

🚀 Future Improvements
Automated daily/weekly background runs via Windows Task Scheduler
Optional PDF/Excel report export
Multi-account Gmail profile switching
Optional image OCR toggle for flyer/poster attachments

🤝 Contributions
Contributions, suggestions, and feature requests are welcome. Feel free to fork the repository and submit a pull request.

📜 License
This project is licensed under the MIT License.

👩‍💻 Author
Developed by Karthikeyan D
