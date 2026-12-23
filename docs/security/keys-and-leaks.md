# The keys: what each may do, and what to do if one leaks

Rule: **each key can do one thing only, and is replaced at once if it is ever seen** (in a screenshot, a chat, a commit or a log).

## The keys

| Key | What it opens | Where it is kept | Keep it small |
|---|---|---|---|
| `GEMINI_API_KEY` | Google's Gemini, free tier | Render's settings; a laptop's `.env` | Its own Google project with **no billing account**, so a stolen key cannot run up a bill. Restrict it to the Generative Language API. One key for Render, another for laptops |
| `LOANPILOT_DATABASE_URL` | The cases in Supabase's Postgres | Render's settings only | **The most dangerous one if it uses the `postgres` login**, which can read and delete the whole project's data. Use the small login below |
| `LOANPILOT_SUPABASE_PUBLISHABLE_KEY` | Public by design; it is in the website | `render.yaml`, the website | Nothing to hide. Never put a **secret** (`sb_secret_…`) or service-role key in its place |
| `LOANPILOT_APPROVAL_PIN` | Deciding a case on a laptop | That laptop's environment | Tell only the person who decides. No agent is given it |
| `LOANPILOT_ALERT_WEBHOOK` | Writing in one Slack or Discord channel | Render's settings only | A channel made for alerts. If it leaks, delete the webhook in Slack or Discord and make a new one |
| `ANTHROPIC_API_KEY` | Claude (not used now) | Not set | If it is ever used, set a monthly spending limit first |

The Render, Supabase, GitHub, Vercel and Google accounts open everything above: turn on two-step sign-in for each.

## A database login that can do one thing only

Run once in Supabase's SQL editor, with your own long random password. The app then works as before, and this login has no rights outside LoanPilot's own tables. A test runs this exact SQL on a plain Postgres (`tests/test_agent_security.py`); it has **not** been run on Supabase yet.

```sql
CREATE ROLE loanpilot_app LOGIN PASSWORD 'PASTE-A-LONG-RANDOM-PASSWORD';
GRANT loanpilot_app TO CURRENT_USER;
ALTER SCHEMA loanpilot OWNER TO loanpilot_app;
DO $$
DECLARE t record;
BEGIN
  FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'loanpilot' LOOP
    EXECUTE format('ALTER TABLE loanpilot.%I OWNER TO loanpilot_app', t.tablename);
  END LOOP;
END $$;
```

Then change the user name and password in Render's `LOANPILOT_DATABASE_URL`. With Supabase's session pooler the user name is `loanpilot_app.<project ref>`.

**When:** after the Expo, or at a time when nobody is demoing. **To undo it:** put the old address back in Render.

## If a key is seen

1. **Make a new key** and put it in Render's settings (or the laptop's `.env`), then redeploy or restart.
2. **Delete the old key** where it was made. Hiding the message or the commit is not enough: assume it was copied.
   - Gemini: Google AI Studio, API keys, delete
   - Database: `ALTER ROLE loanpilot_app PASSWORD '…'`, or Supabase's database settings, reset the password
   - Supabase's own keys: project settings, API keys
   - PIN: set another one and restart the app
3. **Check that it works:** `/api/health` shows `"provider": "gemini"` and `"fallback": null`; one case runs.
4. **Look for misuse:** Google AI Studio's usage page, `python scripts/show_security_log.py`, Supabase's logs.
5. **If it was in a commit:** the key is dead after step 2. Take it out of the file and run `python scripts/secret_scan.py`.
6. **Write down** what happened, when, and which key, in `project-evolution/`. Never the key itself.

## Keeping keys away from coding agents

- `.claude/settings.json` denies reading `.env` files, and `.claude/hooks/protect_secrets.py` stops commands that name one. It is a guard, not a wall: a command that hides the name can get past it.
- It also stops a harmless command that only mentions the file's name. That is on purpose.
- So the strongest rule is where the keys are: real ones in Render only, and a laptop's `.env` holds a free key that is quick to replace.
- Never paste a key into a chat.
