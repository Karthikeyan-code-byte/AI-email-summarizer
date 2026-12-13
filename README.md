# 🤖 AI Email Assistant

A local **AI-powered Gmail summarization, deadline tracking, and Telegram reporting tool** built using Python, the Gmail API, and Ollama (`qwen3.5:4b`).

The application fetches recent emails, extracts email content, links, and image attachment metadata, and uses a locally running Large Language Model (LLM) to generate structured summaries, identify important emails, track deadlines, and create prioritized action plans.

Generated reports are automatically saved as Markdown files and can optionally be delivered through Telegram. An interactive terminal-based chat also allows users to ask follow-up questions about their emails.

**Privacy-focused:** All AI summarization and follow-up processing run locally through Ollama. Email content is not sent to external cloud LLM APIs.

---

## ✨ Features

### 📧 Gmail Integration
- Fetch emails using the Gmail API.
- Search across all Gmail folders using `in:anywhere`.
- Supports two timeframes:
  - **1 Day:** `in:anywhere newer_than:1d`
  - **1 Week:** `in:anywhere newer_than:7d`
- OAuth 2.0 authentication for secure Gmail access.
- Extracts plain-text and HTML email content.

### 🤖 Local AI Summarization
- Uses Ollama with the `qwen3.5:4b` model.
- Runs completely locally without external cloud LLM APIs.
- Configured with a context window of `16384` tokens.
- Automatic prompt-size fallback to prevent context overflow:
  - 38,000 characters
  - 22,000 characters
  - 12,000 characters

### ⭐ Email Importance & Priority Classification
Automatically categorizes emails into:

| Priority | Description |
|---|---|
| 🔴 High | Important emails requiring immediate attention |
| 🟡 Medium | Relevant emails requiring attention or follow-up |
| 🟢 Low | General updates and non-urgent emails |
| 📢 Promotions / Spam | Promotional and spam-related emails |

Each email includes its received date, summary, importance, and reason for classification.

### 📅 Deadline Tracker
- Identifies deadlines and important dates mentioned in emails.
- Compares extracted dates against the current date.
- Organizes deadlines chronologically.

Deadline categories:
- 🔴 **Overdue**
- 🟡 **Due Today**
- 🟢 **Upcoming**

### ✅ Prioritized Action Plan

Generates a three-tier action plan based on email importance and deadlines:

1. **Act Immediately** – Urgent tasks and overdue deadlines.
2. **Do Before the Date** – Tasks requiring action before an upcoming deadline.
3. **Have Time** – Non-urgent tasks and general follow-ups.

### 🔗 URL Extraction
- Extracts URLs from email content.
- Supports links embedded in HTML emails.
- Cleans tracking parameters when preparing links for AI prompts.
- Preserves full original URLs for reference.

### 💾 Automatic Report Generation
- Saves generated reports in the `summaries/` directory.
- Uses Markdown (`.md`) format.
- Generates timestamped filenames.

Example:

```text
email_summary_2026-12-13_1d_19-30-45.md
```

### 📲 Telegram Integration
Automatically delivers generated reports through a Telegram bot.

Features:
- Sends summaries as Telegram text messages.
- Automatically splits long messages into smaller chunks.
- Uploads the complete Markdown report as a `.md` document.
- Telegram integration is optional.

### 💬 Interactive Follow-Up Chat

After generating the summary, the application opens an interactive terminal chat powered by the local Ollama model.

Users can ask follow-up questions about fetched emails, deadlines, tasks, and links.

Available commands:

| Command | Description |
|---|---|
| `/text <number>` | Displays the complete extracted text of an email |
| `/links <number>` | Displays all extracted URLs from an email |
| `/images <number>` | Downloads image attachments from an email |
| `exit` / `quit` | Exits the interactive chat |

Mentioning an email number in a question automatically includes that email's full text and extracted links in the query.

---

## 🛠️ Technologies Used

- **Python 3.11+** (tested with Python 3.14 on Windows)
- **Gmail API & Google Auth / API Python Client**
  - `google-auth`
  - `google-auth-oauthlib`
  - `google-api-python-client`
- **Ollama** (`ollama` Python client)
- **Qwen 3.5:4b** (`qwen3.5:4b`) local model
- **Telegram Bot API** (via `urllib.request`)

---

## 📂 Project Structure

```text
AI-email-summarizer/
│
├── summarize.py
├── credentials.json
├── token.json
├── requirements.txt
├── README.md
│
├── summaries/
│   └── Generated Markdown summary reports
│
└── downloads/
    └── Images saved via /images command
```

---

## ⚙️ Installation

### 1. Clone the Repository

```bash
git clone https://github.com/<your-username>/AI-email-summarizer.git

cd AI-email-summarizer
```

### 2. Install Python Dependencies

Using `requirements.txt`:

```bash
pip install -r requirements.txt
```

Alternatively, install the required packages directly:

```bash
pip install ollama google-api-python-client google-auth-httplib2 google-auth-oauthlib
```

### 3. Install Ollama

Download and install Ollama from:

https://ollama.com

### 4. Download the AI Model

Pull the required local model:

```bash
ollama pull qwen3.5:4b
```

### 5. Configure Context Length

Open Ollama Settings and set the context length to **16K (16384 tokens)** or 32K depending on available GPU memory.

For a 6 GB GPU, the 16K configuration is intended to keep `qwen3.5:4b` within GPU memory, subject to actual memory usage.

If the model was already loaded with an older context setting, stop it:

```bash
ollama stop qwen3.5:4b
```

### 6. Configure Gmail API

1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project.
3. Navigate to **APIs & Services → Library**.
4. Enable the **Gmail API**.
5. Configure the OAuth consent screen.
6. Add your Gmail address as a Test User if using Testing mode.
7. Navigate to **Credentials → Create Credentials → OAuth Client ID**.
8. Select **Desktop App**.
9. Download the JSON credentials file.
10. Rename it to `credentials.json`.
11. Place it alongside `summarize.py` in your project directory.

On the first run, a browser window will open for Google OAuth authentication. After successful authentication, `token.json` will be generated automatically.

### 7. Configure Telegram Bot (Optional)

**Step 1: Create a Telegram Bot**

1. Open Telegram.
2. Search for `@BotFather`.
3. Execute `/newbot`.
4. Follow the instructions and copy your Bot Token.

**Step 2: Obtain Your Chat ID**

1. Open a conversation with your newly created bot.
2. Send `/start`.
3. Retrieve your numeric Chat ID using:

```text
https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates
```

Alternatively, use `@userinfobot`.

**Step 3: Configure Environment Variables**

For Windows PowerShell:

```powershell
$env:TELEGRAM_BOT_TOKEN = "your_bot_token_here"
$env:TELEGRAM_CHAT_ID = "your_chat_id_here"
```

For Command Prompt:

```cmd
set TELEGRAM_BOT_TOKEN=your_bot_token_here
set TELEGRAM_CHAT_ID=your_chat_id_here
```

If these environment variables are not configured, Telegram delivery will be skipped automatically. Reports will still be saved locally.

---

## ▶️ Running the Application

Navigate to your project directory and execute:

**PowerShell:**

```powershell
py -u .\summarize.py
```

**Command Prompt / Terminal:**

```bash
python summarize.py
```

### Application Execution

1. Launch the application.
2. Select the required email timeframe.
3. Authenticate with Gmail (first execution only).
4. Fetch recent emails from Gmail.
5. Extract email content, links, and image metadata.
6. Generate summaries using Ollama.
7. Classify emails based on importance and priority.
8. Identify deadlines and generate an action plan.
9. Save the generated report in `summaries/`.
10. Send the summary and Markdown report to Telegram (if configured).
11. Start the interactive follow-up chat.

---

## 📊 AI-Generated Report Structure

Each generated Markdown report contains the following sections:

### 1. Executive Overview
- Total number of emails analyzed.
- Date range covered.
- Number of identified actions.
- Important takeaways.

### 2. Email Importance & Summary Breakdown

Emails are grouped into:
- High Priority
- Medium Priority
- Low Priority / Promotions / Spam

Each entry contains relevant dates, summaries, deadlines, important links, and reasons for classification.

### 3. Deadline Tracker

A chronological list of detected deadlines categorized as:
- Overdue
- Due Today
- Upcoming

### 4. Action Plan

Tasks are organized into:
- Act Immediately
- Do Before the Date
- Have Time

---

## 🔒 Privacy & Security

Privacy is an important consideration in this project.

- All AI summarization is performed locally using Ollama.
- Email content is not sent to external cloud LLM APIs.
- Gmail access is handled through OAuth 2.0.
- Telegram delivery is optional and requires explicit configuration.

**Important security practices:**

Never upload the following files or directories to a public GitHub repository:

```text
credentials.json
token.json
summaries/
downloads/
```

Add them to your `.gitignore` file.

Example `.gitignore`:

```gitignore
# Google OAuth credentials
credentials.json
token.json

# Generated reports and downloaded attachments
summaries/
downloads/

# Python cache
__pycache__/
*.pyc

# Environment variables
.env
```

Keep your Telegram Bot Token in environment variables. Never hardcode it in your source code or commit it to GitHub.

**Note:** Although AI processing runs locally, Gmail API access involves Google services, and optional Telegram delivery sends report content to Telegram.

---

## 🚀 Future Improvements

Potential features planned for future development:

- [ ] Automated daily and weekly execution using Windows Task Scheduler.
- [ ] PDF and Excel report export.
- [ ] Multi-account Gmail profile switching.
- [ ] Optional OCR for image attachments, flyers, and posters.
- [ ] Improved deadline extraction and date validation.
- [ ] Email attachment analysis.
- [ ] Enhanced interactive AI conversations.
- [ ] Configurable email filtering and priority rules.

---

## 🤝 Contributions

Contributions, suggestions, and feature requests are welcome!

If you have ideas for improving the application:

1. Fork the repository.
2. Create a new feature branch.
3. Commit your changes.
4. Submit a Pull Request.

---

## 📜 License

This project is licensed under the **MIT License**.

---

## 👨‍💻 Author

**Karthikeyan D**

Developed as a personal project exploring local AI applications, Python automation, LLM integration, and intelligent email management.
