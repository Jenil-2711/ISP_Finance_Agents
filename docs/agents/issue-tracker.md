# Issue tracker: Local Markdown

Issues and specs for this repo live as markdown files next to the agent they belong to, in `Agents/<agent-slug>/` (changed from `.scratch/` on 15 Dec 2026, so each agent's spec, tickets and reports sit together).

## Conventions

- One agent (or feature) per directory: `Agents/<agent-slug>/`, for example `Agents/document-reader/`
- The spec is `Agents/<agent-slug>/spec.md`
- Implementation issues are one file per ticket at `Agents/<agent-slug>/tickets/<NN>-<slug>.md`, numbered from `01`, never a single combined tickets file
- Triage state is recorded as a `Status:` line near the top of each issue file (see `triage-labels.md` for the role strings)
- Comments and conversation history append to the bottom of the file under a `## Comments` heading

## When a skill says "publish to the issue tracker"

Create a new file under `Agents/<agent-slug>/` (creating the directory if needed).

## When a skill says "fetch the relevant ticket"

Read the file at the referenced path. The user will normally pass the path or the issue number directly.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a file with one **child** file per ticket.

- **Map**: `Agents/<agent-slug>/map.md` (the Notes / Decisions-so-far / Fog body).
- **Child ticket**: `Agents/<agent-slug>/tickets/NN-<slug>.md`, numbered from `01`, with the question in the body. A `Type:` line records the ticket type (`research`/`prototype`/`grilling`/`task`); a `Status:` line records `claimed`/`resolved`.
- **Blocking**: a `Blocked by: NN, NN` line near the top. A ticket is unblocked when every file it lists is `resolved`.
- **Frontier**: scan `Agents/<agent-slug>/tickets/` for files that are open, unblocked, and unclaimed; first by number wins.
- **Claim**: set `Status: claimed` and save before any work.
- **Resolve**: append the answer under an `## Answer` heading, set `Status: resolved`, then add a context pointer (gist + link) under the `## Decisions so far` heading in `map.md`.
