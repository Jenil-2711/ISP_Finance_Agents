"""Agent 1, the Document Reader: a sanction-letter PDF in, loan details for the borrower to confirm out.

reader.py         the reader (read, cite, mark found / uncertain / missing, stop and hand over)
confirmation.py   the borrower's check: edit, fill in, confirm or cancel
webapp.py, web/   the confirmation screen (version B, letter beside the details)
offline_reader.py a scripted stand-in for the AI, for tests and the demo when no live AI is connected
reader_eval.py    accuracy over the 60 sample letters and a set of difficult ones

Specification, tickets, prototype, screenshots and reports: `Agents/document-reader/` at the repository root.
"""
