# Getting Your Anthropic API Key

The `--agent` and `--interactive` modes in VibeMatch use Claude via the Anthropic API. You need a free API key to use these features.

## Step-by-Step Instructions

### 1. Create an Anthropic account

Go to [console.anthropic.com](https://console.anthropic.com) and click **Sign up**. You can sign up with a Google account or email address. New accounts receive free credits to get started.

### 2. Navigate to API Keys

Once logged in, click your account name in the top-right corner, then select **API Keys** from the menu. Alternatively, go directly to: `console.anthropic.com/settings/keys`

### 3. Create a new key

Click **Create Key**, give it a name (e.g. `vibematch-project`), and click **Create Key**. Copy the key — it starts with `sk-ant-`. You will not be able to see it again after closing the dialog.

### 4. Add the key to your project

In the root of this project, copy the example environment file:

```bash
cp .env.example .env
```

Open `.env` in a text editor and replace the placeholder:

```
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

with your real key:

```
ANTHROPIC_API_KEY=sk-ant-api03-abc123...
```

Save the file. `.env` is listed in `.gitignore` so your key will not be committed to GitHub.

### 5. Verify it works

```bash
python -m src.main --agent "Test query: something chill"
```

If you see a recommendation with an explanation and confidence score, your key is working.

---

## Cost Estimate

This project uses `claude-sonnet-4-6`. Each full agentic recommendation call makes 3 API requests (parse, explain, confidence). At typical Sonnet pricing:

- One recommendation: ~$0.001–0.003
- Running the 6-case test harness: ~$0.01–0.02
- Interactive session (10 queries): ~$0.01–0.03

Free tier credits are more than enough for this project.

---

## Troubleshooting

**"ANTHROPIC_API_KEY is not set"**
The `.env` file is missing or the key is not on a line that starts with `ANTHROPIC_API_KEY=`. Double-check the file contents and make sure there are no extra spaces.

**"Invalid API key"**
Make sure you copied the full key including the `sk-ant-` prefix. Keys are long — around 100 characters. If you regenerated the key, make sure the `.env` file has the new version.

**"Rate limit exceeded"**
Free tier accounts have low rate limits. Wait 60 seconds and try again. For the test harness, run one test at a time if needed.
