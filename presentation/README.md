# Presentations

| File | What it is |
|---|---|
| `LoanPilot_Presentation.pptx` | The **Week 1 presentation** (12 Dec 2026), kept as it was |
| `LoanPilot_Expo_Presentation.pptx` ([PDF](LoanPilot_Expo_Presentation.pdf)) | The **Expo presentation** (24 Dec 2026): the Week 1 deck brought up to date, with the old "week one" slide replaced by four new ones (what we built, results, the news search engine, honest limits and what comes next). Speaker notes on every slide |
| [`final_infographic.pdf`](final_infographic.pdf) | The printable **A3 infographic** for the Expo (24 Dec 2026), with the Running Cost section. To change that section, see [`infographic-source/`](infographic-source/build.py) |
| [`one-pager/`](one-pager/) | The printable A4 one-pager (`LoanPilot-one-pager.pdf`), its source (`one-pager.html`) and the QR code to the repository (`qr-repository.svg`) |
| [`video/`](video/PRODUCTION.md) | The 2-minute **introductory film**: storyboard, voiceover, fact check and the source it was made from. The film and its captions are in [`website video/`](<../website video/>) |

The demo script that goes with the slides is [docs/Planning/demo-script.md](../docs/Planning/demo-script.md), and the Q&A sheet is [docs/Planning/qa-sheet.md](../docs/Planning/qa-sheet.md).

To rebuild the one-pager PDF after editing `one-pager/one-pager.html`, print it to A4 from Chromium with background graphics on (or use Playwright's `page.pdf({format: 'A4', printBackground: true})`).
