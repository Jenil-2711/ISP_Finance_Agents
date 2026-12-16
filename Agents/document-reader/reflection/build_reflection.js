// Builds Reflection-LoanPilot-First-Agent.docx next to this file. Run: node build_reflection.js (needs the `docx` npm package)
const fs = require('fs');
const path = require('path');
const here = f => path.join(__dirname, f);
const { Document, Packer, Paragraph, TextRun, ImageRun, HeadingLevel, AlignmentType, LevelFormat, Table, TableRow, TableCell, WidthType, BorderStyle } = require('docx');

const intro = "We used Matt Pocock's skills to build LoanPilot's first agent, the Document Reader. It reads a loan sanction letter and shows 16 loan details, each with the sentence it came from, for the borrower to confirm. It never calculates and never guesses. We followed the seven steps: grill, prototype, spec, tickets, build, review and look back.";
const outcome = [
  "Grilling mattered most. We had assumed the wrong first agent, and one \"no, because...\" corrected it in round one. Nineteen answers later we had a glossary and a decision record: an agent never assumes a missing value, not even zero. That overturned an earlier team decision we would otherwise have shipped.",
  "The prototype let us choose the screen in a minute: three versions, and we picked the letter beside the details. The spec and seven small tickets then let the AI build one tested piece at a time: 60 sample letters, the reader, missing-field handling, stop conditions, the confirmation flow, the screen and an accuracy report.",
  "What surprised us was how much the written decisions did. When our answer reversed an old team rule, the decision record showed which code and tests to change, so nothing broke silently.",
  "A separate reviewing agent then found real faults, including an amount of \"NaN\" that could be confirmed and HTML that could be injected through a letter. We fixed all of them, and 474 tests pass. One honest limit: accuracy (960 of 960 fields) was measured with a scripted stand-in, because the live AI is not connected yet. The screen says so.",
];
const futureIntro = "We agreed to add these later in the project:";
const future = [
  "Read real and scanned letters, tested on redacted real ones",
  "The other four agents: Refinance Monitor, Scenario, Planner and Explainer",
  "Connect the live AI and measure its accuracy",
  "An employer pilot, after testing the price in real conversations",
];
const roastIntro = "We asked four AI advisors (Hormozi, Graham, Buffett and Musk) how to build the agent so that it sells. Verdict: GO WITH CONDITIONS, build the small version.";
const roast = [
  "All four rejected the big five-agent version: no buyer, too little time.",
  "Our 60 of 60 accuracy is grading our own homework. Test on real, messy letters.",
  "A wrong \"switch\" could cost a borrower lakhs, so show an estimate with every figure traced to a quoted line.",
  "Rs 999 per employee is only a guess. Talk to ten real people and ask for money, not \"sounds good\".",
];
const roastEnd = "The advisors are AI simulations, so we treat the verdict as advice. We had planned the big version because it sounded impressive; the council pushed us to prove value first, with real letters and ten conversations.";

const words = s => s.trim().split(/\s+/).length;
const body = [intro, ...outcome, futureIntro, ...future, roastIntro, ...roast, roastEnd];
console.log('body words:', body.reduce((a, s) => a + words(s), 0));

const F = "Calibri";
const p = (t, o = {}) => new Paragraph({ spacing: { after: 120, line: 276 }, ...o, children: [new TextRun({ text: t, font: F, size: 22 })] });
const h = t => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t })] });
const bullet = t => new Paragraph({ numbering: { reference: "b", level: 0 }, spacing: { after: 60, line: 276 }, children: [new TextRun({ text: t, font: F, size: 22 })] });
const img = (f, w, hgt) => new ImageRun({ type: "png", data: fs.readFileSync(here(f)), transformation: { width: w, height: hgt }, altText: { title: f, description: f, name: f } });
const cap = t => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [new TextRun({ text: t, font: F, size: 18, italics: true, color: "555555" })] });
const figure = (f, w, hgt, c) => [new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 80, after: 60 }, children: [img(f, w, hgt)] }), cap(c)];

const dims = f => { const b = fs.readFileSync(here(f)); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; };
const fit = (f, W) => { const d = dims(f); return [W, Math.round(W * d.h / d.w)]; };

const doc = new Document({
  creator: "Jenil Charadva and Jay Patel",
  title: "Reflection: building LoanPilot's first agent",
  styles: {
    default: { document: { run: { font: F, size: 22 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", run: { font: F, size: 40, bold: true, color: "0B1220" }, paragraph: { spacing: { after: 60 } } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: F, size: 28, bold: true, color: "0B1220" }, paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 0 } },
    ],
  },
  numbering: { config: [{ reference: "b", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1247, right: 1247 } } },
    children: [
      new Paragraph({ style: "Title", children: [new TextRun({ text: "Reflection: building LoanPilot's first agent" })] }),
      new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: "Jenil Charadva (AU2440278) and Jay Patel (AU2440269)", font: F, size: 22, bold: true })] }),
      new Paragraph({ spacing: { after: 160 }, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "E8A33D", space: 6 } }, children: [new TextRun({ text: "Reimagining Finance with Agentic AI, Ahmedabad University · 15 December 2026", font: F, size: 20, color: "555555" })] }),

      h("What we built, and what the procedure gave us"),
      p(intro), ...outcome.map(t => p(t)),
      ...figure("fig1.png", 500, fit("fig1.png", 500)[1], "Figure 1. The first version stops and asks when a field is missing."),
      ...figure("fig2.png", 440, fit("fig2.png", 440)[1], "Figure 2. The confirmed screen, with proof highlighted in the letter."),

      h("Features we want to add in future sessions"),
      p(futureIntro), ...future.map(bullet),

      h("Main takeaways from the Roast Room"),
      p(roastIntro), ...roast.map(bullet), p(roastEnd, { spacing: { before: 80, after: 120 } }),
      ...figure("fig3.png", 300, fit("fig3.png", 300)[1], "Figure 3. The Roast Room verdict."),
    ],
  }],
});
Packer.toBuffer(doc).then(b => { fs.writeFileSync(here('Reflection-LoanPilot-First-Agent.docx'), b); console.log('written'); });
