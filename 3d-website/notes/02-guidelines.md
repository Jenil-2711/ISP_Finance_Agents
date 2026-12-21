# 3D website guidelines (must follow)

Given by the owner on 20 Dec 2026. Each section lists what LoanPilot already has to fill it, and what is still missing.

## 1. 3D elements
Premium, not AI slop. Follow deck 1's art direction: one subject, huge type, quiet details, scroll-driven motion. Respect reduced motion, focus rings and contrast; nothing flashes more than 3 times a second.

## 2. Advertise
A one-sentence pitch (what it does, for whom), a short demo video or screenshot, the team name and booth number, and a "Try it" button. An attendee who stops here should still know what the app is.
- **Have:**
  - pitch from the README: "An AI agent that plans your loan, re-plans it when life changes, and tells you when switching lenders really saves money";
  - screenshots in `demo-cases/DC0*/screens/` and `Agents/*/screenshots/`.
- **Missing:** the team name (is it "LoanPilot"?), the booth number, and where "Try it" goes (the sandbox in section 4, or the live app).

## 3. Educate
The finance task, the agent's steps as a simple diagram, the tools and data it uses, and where a human approves. Plain words for people outside the field.
- **Have:**
  - five agents (Document Reader, Scenario, Planner, Refinance Monitor, Explainer) and the routes per event (orchestrator);
  - 26 read-only tools; 49 skills; dataset v1 (1,000 borrowers, 1,483 loans, 16 lenders, 216 offers); the real RBI repo rate history; the news search engine;
  - human approval: Approve, Change, Reject (screen 8); only a person decides.

## 4. Advertise and educate
A live sandbox on sample data, or a recorded walkthrough. A real example run showing input, the agent's steps and the output. Clearly labelled as synthetic data; tell visitors not to enter real account details.
- **Have:**
  - eight demo cases with `record.json` (input event, trace, output), engine figures and screenshots in `demo-cases/`;
  - DC05 ("171 months left, not 162") and DC01 ("switching saves ₹7,91,344.70, break-even in month 15") are the strongest.
- **Approach:** a sandbox on the site that replays a stored demo-case run step by step (it needs no backend, so it works on a static host), with a "Synthetic data, do not enter real details" label.

## 5. Build trust
How we tested it, accuracy, cost and speed, what it gets wrong, the controls and limits, and a "not financial advice" disclaimer.
- **Have:**
  - **Tests:** 1,371 tests passing; independent reviews; per-skill runs.
  - **Accuracy:** 21,302 explanation figures, none differing from the engine; reader 960 of 960 fields and 307 of 307 difficult letters (on a scripted stand-in); scans 936 of 944.
  - **Batch:** 1,483 loans with 0 crashes, median 44 ms a case.
  - **Cost:** caps of ₹50 a case and ₹500 a day; Gemini's free tier is ₹0.
  - **Limits:** `docs/known-bugs.md` and plan section 11, e.g. measured on a stand-in, not the live AI; Negotiate cannot be shown on dataset v1; dates on days 1 to 28; GST rests on secondary sources.
  - **Controls:** read-only tools, the number check, masking, hand-over, nothing can move money.

## 6. Team and resources
Who built it, the repo, the slides or poster, a contact email, and a QR code for the site.
- **Have:**
  - Jenil Charadva (@Jenil-2711), Jay Patel (@JaY03100);
  - the repo `github.com/Jenil-2711/ISP_Finance_Agents`;
  - the slides PDF and the one-pager in `presentation/`.
- **Missing:**
  - the contact email to show;
  - the final site address, which the QR code must point to (the existing QR points to the repo).

## 7. Login page
Login with Supabase Auth.
- **Needs from the owner:** a Supabase project's **Project URL** and **publishable key** (`sb_publishable_…`, safe in a web page; never the secret key).
- **To decide:** which pages sit behind the login.
- **Design:** a login page in the site's style (sign up, sign in, sign out), using supabase-js.
- **Limits from here:** this session's network cannot reach `supabase.co`, so the sign-in must be tested in your browser.

---

## Owner's answers (20 Dec 2026)
- **Team name:** LoanPilot (written as "Lone Pilot" in the message; taken to mean LoanPilot unless the owner corrects it). **No booth number.**
- **Contact emails:** jenilchardva11@gmail.com and jay.p.11@ahduni.edu.in
- **"Try it":** Claude decides.
- **Flow:**
  - The **login page always comes first** when the link is opened.
  - After sign-up or sign-in, the **first page is the portfolio home**.
  - So the login page itself must carry the one-sentence pitch, so that guideline 2 still holds for someone who never signs in.
- **Supabase project and deployment:** done by the team. Claude builds the site with a clearly marked place for the Project URL and publishable key, and bundles supabase-js locally.
- **QR code:** made by the team. **REMINDER: when the whole website is done, remind the owner to make the QR code** for the site's final address.
