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

## 🛠 Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.11+ | Core application development |
| Gmail API | Fetching and accessing emails |
| Google OAuth 2.0 | Secure authentication |
| Ollama | Running the local LLM |
| Qwen 3.5 (4B) | Email summarization and follow-up conversations |
| Telegram Bot API | Sending summaries and reports |
| Markdown | Report generation |

### Python Libraries

- `ollama`
- `google-api-python-client`
- `google-auth`
- `google-auth-httplib2`
- `google-auth-oauthlib`
- `urllib.request` (Python standard library)

**Development environment:** Windows with Python 3.14.

---

## 📂 Project Structure

```text
AI-email-summarizer/
│
├── summarize.py              # Main application
├── credentials.json          # Google OAuth credentials
├── token.json                # Generated OAuth access token
├── requirements.txt          # Python dependencies
├── README.md                 # Project documentation
│
├── summaries/                # Generated Markdown reports
│
└── downloads/                # Downloaded email images
```

---

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/<your-username>/AI-email-summarizer.git
```

Navigate to the project directory:

```bash
cd AI-email-summarizer
```

### 2. Install Python Dependencies

Using `requirements.txt`:

```bash
pip install -r requirements.txt
```

Alternatively, install the dependencies manually:

```bash
pip install ollama google-api-python-client google-auth-httplib2 google-auth-oauthlib
```

### 3. Install Ollama

Download and install Ollama:

https://ollama.com

After installation, download the required model:

```bash
ollama pull qwen3.5:4b
```

### 4. Configure Ollama Context Length

Configure the context length to **16K (16384 tokens)**.

Depending on available GPU memory, you can also experiment with a 32K context window.

For a 6 GB GPU, the 16K configuration is intended to keep the `qwen3.5:4b` model within available GPU memory, subject to actual memory usage and other running applications.

If the model is already running with an older configuration, stop it before restarting:

```bash
ollama stop qwen3.5:4b
```

### 5. Configure Gmail API

The application uses Google OAuth 2.0 to access Gmail.

Follow these steps:

1. Open the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new Google Cloud project.
3. Navigate to **APIs & Services → Library**.
4. Search for and enable the **Gmail API**.
5. Configure the OAuth consent screen.
6. If the application is in Testing mode, add your Gmail address under Test Users.
7. Navigate to **APIs & Services → Credentials**.
8. Select **Create Credentials → OAuth Client ID**.
9. Choose **Desktop App** as the application type.
10. Download the OAuth credentials JSON file.
11. Rename the downloaded file to `credentials.json`.
12. Place it in the project directory alongside `summarize.py`.

On the first execution, a browser window will open for Google authentication. After successful authentication, the application automatically generates `token.json` for subsequent runs.

### 6. Configure Telegram Bot (Optional)

Telegram integration allows automatic delivery of generated summaries and Markdown reports.

**Step 1: Create a Telegram Bot**

1. Open Telegram.
2. Search for `@BotFather`.
3. Start a conversation.
4. Execute:

```text
/newbot
```

5. Follow the instructions and copy your Telegram Bot Token.

**Step 2: Obtain Your Chat ID**

1. Open a conversation with your newly created bot.
2. Send `/start`.
3. Retrieve your numeric Chat ID using the Telegram Bot API:

```text
https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates
```

Alternatively, you can use `@userinfobot` to obtain your Chat ID.

**Step 3: Configure Environment Variables**

For Windows PowerShell:

```powershell
$env:TELEGRAM_BOT_TOKEN = "your_bot_token_here"
$env:TELEGRAM_CHAT_ID = "your_chat_id_here"
```

For Windows Command Prompt:

```cmd
set TELEGRAM_BOT_TOKEN=your_bot_token_here
set TELEGRAM_CHAT_ID=your_chat_id_here
```

If the Telegram environment variables are not configured, the application automatically skips Telegram delivery while continuing to save reports locally.

---

## ▶️ Running the Application

Navigate to the project directory and execute the application.

**Windows PowerShell:**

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
