# Test LoanPilot with the live AI on your own laptop

A step-by-step guide for anyone in the team (Mac, Windows or Linux). It takes about 15 minutes the first time. You need **no money**: the live AI is Google Gemini's free tier. Without a key, everything still runs on the demo model.

**Contents:** [1. What you need](#1-what-you-need) · [2. Get a free Gemini key](#2-get-a-free-gemini-key) · [3. Get the code](#3-get-the-code) · [4. Install](#4-install) · [5. Choose Gemini and set your key](#5-choose-gemini-and-set-your-key) · [6. Smoke test: one live call](#6-smoke-test-one-live-call) · [7. Run the app and a demo case](#7-run-the-app-and-a-demo-case) · [8. Run the tests (no key needed)](#8-run-the-tests-no-key-needed) · [9. Go back to the demo model](#9-go-back-to-the-demo-model) · [10. If something goes wrong](#10-if-something-goes-wrong) · [11. Rules to keep](#11-rules-to-keep)

---

## 1. What you need

| | |
|---|---|
| **Python** | 3.11 or newer. Check with `python3 --version` (Windows: `py --version`). Scanned letters (OCR) need **3.13 or older**: the OCR engine has no Python 3.15 version yet |
| **Git** | Check with `git --version` |
| **A Google account** | For the free Gemini key |
| **Internet** | For the live AI. The demo model works offline |

## 2. Get a free Gemini key

1. Open **https://aistudio.google.com** and sign in.
2. Click **Get API key**, then **Create API key**, and copy it.
3. Keep it private: never paste it in a chat, an email, a file in the project, or a screenshot. If it leaks, delete it in AI Studio and make a new one.

While you are there, check the model's free limits in AI Studio (the app assumes about **10 requests a minute and 500 a day** for `gemini-3.5-flash-lite`). One demo case uses about 5 to 10 requests.

## 3. Get the code

First time:

```bash
git clone https://github.com/Jenil-2711/ISP_Finance_Agents.git
cd ISP_Finance_Agents
```

Already have it:

```bash
cd ISP_Finance_Agents
git checkout main
git pull
```

(Until the pull request is merged, use the branch instead: `git fetch origin`, `git checkout claude/vibrant-sagan-nl2by1`, `git pull`.)

## 4. Install

**Mac or Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,web,mcp]"
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev,web,mcp]"
```

(If PowerShell refuses to run the activate script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then try again.)

It should end with **"Successfully installed … loanpilot …"**. Your prompt now starts with `(.venv)`.

Want scanned letters too (Python 3.13 or older)? Use `pip install -e ".[dev,web,mcp,ocr]"` instead (about 460 MB more).

## 5. Choose Gemini and set your key

These settings last only for **this terminal window**. Open a new window, and you repeat this step (and the activate line from step 4).

**Mac or Linux**

```bash
export LOANPILOT_PROVIDER=gemini
read -s GEMINI_API_KEY && export GEMINI_API_KEY
```

After the second line, paste your key and press **Enter**. Nothing shows on screen, and the key is not saved in your terminal's history.

**Windows (PowerShell 7 or newer)**

```powershell
$env:LOANPILOT_PROVIDER = "gemini"
$env:GEMINI_API_KEY = Read-Host -MaskInput "Gemini key"
```

Check it is set, without showing it (the number is its length):

```bash
echo ${#GEMINI_API_KEY}            # Mac or Linux
```

```powershell
$env:GEMINI_API_KEY.Length          # Windows
```

> The app does **not** read a `.env` file by itself: set the values in the terminal like this.

## 6. Smoke test: one live call

**Mac or Linux**

```bash
python3 -c "from loanpilot.gemini import GeminiClient; print(GeminiClient().complete(system='Reply with one word.', messages=[{'role':'user','content':'Say OK'}], tools=[]).text)"
```

**Windows**

```powershell
python -c "from loanpilot.gemini import GeminiClient; print(GeminiClient().complete(system='Reply with one word.', messages=[{'role':'user','content':'Say OK'}], tools=[]).text)"
```

It should print one word, such as **OK**. That was one real request to Gemini. If it prints an error instead, see [section 10](#10-if-something-goes-wrong).

## 7. Run the app and a demo case

```bash
uvicorn loanpilot.backend.app:app --port 8000
```

Leave it running and open **http://localhost:8000** in your browser.

1. **Check the footer** at the bottom of the page: it should say **Live AI** and **Google Gemini (gemini-3.5-flash-lite, free tier)**, and **AI requests today: N of 500**.
2. In the **Borrower** box at the top, pick **B0001 · DC01 · A switch that pays**.
3. Click **Events** in the top bar. Under **"Should I switch lenders?"**, keep loan **LN00001** and click **Check offers for this loan**.
4. You land on the **Trace** page and watch the agents work: each step, each tool, and the cost box with **AI requests today**. A case takes about **a minute**, because the app waits to stay under 10 requests a minute. That is normal.
5. When it says **Waiting for your approval**, open each page of the case:

| Page | What to check (DC01) |
|---|---|
| Case header | The chip says **Live AI: Gemini** |
| Refinance | The verdict is **Switch**, with "An estimate: confirm with your bank before you act." under it; break-even in **month 15**; total switching cost **₹49,700.00**; the margin check **passed** |
| Explanation | Plain sentences; every figure is marked as the engine's own; "How these numbers were checked" says it passed |
| Approval | Approve, Change and Reject work; nothing happens to the loan: the decision is only recorded |

The figures come from the calculation engine, not from Gemini, so they must match the table above exactly. Gemini only reads, chooses and words things.

To stop the app, press **Ctrl+C** in the terminal.

### The other demo cases

Pick another demo borrower (B0002 to B0008 are DC02 to DC08) and start the case its story needs. Each case's folder in [`demo-cases/`](../../demo-cases/README.md) says what to click and which figures to expect. Mind the daily limit: about 5 to 10 requests a case.

### The Document Reader

Open **http://localhost:8000/upload**, pick a sample letter (SL0001 to SL0060) and click **Read this sample letter**. The top corner says which AI read it.

## 8. Run the tests (no key needed)

The tests use a fake AI, so they never use your key or your daily requests:

```bash
python3 -m pytest -q
```

(Windows: `python -m pytest -q`.) Everything should pass. OCR tests are skipped when the OCR engine is not installed.

## 9. Go back to the demo model

```bash
export LOANPILOT_PROVIDER=demo           # Mac or Linux
```

```powershell
$env:LOANPILOT_PROVIDER = "demo"         # Windows
```

Or simply open a new terminal window: without the setting, the app runs on the demo model. Restart the app after changing it.

## 10. If something goes wrong

| You see | What it means | What to do |
|---|---|---|
| `No module named 'loanpilot'` | The project is not installed in this `.venv` | Activate `.venv` (step 4) and run the `pip install` line again |
| `No module named 'loanpilot.gemini'` | Your copy of the code is older than the Gemini work | `git pull` (on the right branch, step 3) |
| `Could not find a version … onnxruntime` | The OCR engine has no version for your Python | Install without `ocr` (step 4), or use Python 3.13 |
| `the Gemini API key was refused` | The key is wrong or has extra characters | Set it again (step 5) and paste only the key; make a new key in AI Studio if needed |
| `the Gemini model … was not found` | Your key cannot use that model | Check the model list in AI Studio; set `LOANPILOT_GEMINI_MODEL` to one of them (not `gemini-3.8-flash` or `gemini-3.6-flash`: their free limit is about 20 a day) |
| `today's free … requests are used up` | The day's limit is reached | Wait for the next day (the quota resets at midnight Pacific time, we believe); the app keeps working on the demo model meanwhile |
| The footer says **Demo mode** although you set Gemini | The key is not set in the terminal that started the app | Stop the app, set step 5 in that same window, start it again |
| A case chip says **Demo mode (Gemini unavailable)** | Gemini failed on the first call of that case, so the case ran on the demo model | Hover over the chip to see why |
| A case is **handed over** | Gemini failed or refused in the middle of a case; nothing was guessed | Read the reason on the Trace page; click **Resume** to try again |
| The quote prompt `quote>` appears | A stray `'` or `"` was typed | Press **Ctrl+C** and type the command again |

## 11. Rules to keep

- **Never send real borrower letters** or real personal data to the live AI. Google may use free-tier content to improve its products. LoanPilot hides names, PAN and account numbers before anything is sent, but the data is made up and must stay that way.
- **Never commit the key** or put it in any file in the project. `python3 scripts/secret_scan.py` checks the repository.
- **Label live results honestly:** "tested on Gemini Flash-Lite, not Claude".
- **Keep the demo model ready** for the Expo: it needs no internet and no key.

More about how the Gemini connection works: [README.md](README.md).
