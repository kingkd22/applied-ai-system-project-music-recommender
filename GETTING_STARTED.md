# Getting Your Google API Key (Free)

The `--agent` and `--interactive` modes in VibeMatch use **Gemini 1.5 Flash** via the Google AI API. The free tier gives you **1,500 requests per day** — more than enough for this project. No credit card is required.

## Step-by-Step Instructions

### 1. Go to Google AI Studio

Open [aistudio.google.com](https://aistudio.google.com) in your browser. Sign in with any Google account (Gmail, school email, etc.).

### 2. Get an API key

Click **Get API key** in the left sidebar, then click **Create API key**. Choose **Create API key in new project** (or select an existing project if you have one). Copy the key — it looks like `AIzaSy...`.

### 3. Add the key to your project

In the root of this project, copy the example environment file:

```bash
cp .env.example .env
```

Open `.env` in a text editor and replace the placeholder:

```
GOOGLE_API_KEY=your-google-api-key-here
```

with your real key:

```
GOOGLE_API_KEY=AIzaSyAbc123...
```

Save the file. `.env` is listed in `.gitignore` so your key will not be committed to GitHub.

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Verify it works

```bash
python -m src.main --agent "something chill to study to"
```

If you see a list of song recommendations with an explanation and a confidence score, everything is working.

---

## Free Tier Limits

| Model | Requests/day | Requests/min |
|---|---|---|
| Gemini 1.5 Flash | 1,500 | 15 |

Running the 6-case test harness uses about 18 API calls total (~$0.00 on the free tier). An interactive session with 10 queries uses about 30 calls.

---

## Troubleshooting

**"GOOGLE_API_KEY is not set"**
The `.env` file is missing or the variable name is misspelled. Make sure the file is named exactly `.env` (not `.env.txt`) and the line reads `GOOGLE_API_KEY=...` with no spaces around `=`.

**`PermissionDenied` / 403 error**
The key was entered incorrectly or was deleted from Google AI Studio. Go back to [aistudio.google.com](https://aistudio.google.com) and create a new key.

**`ResourceExhausted` / 429 error**
You hit the 15 requests/minute rate limit. Wait 60 seconds and try again.
