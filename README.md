# FileGuard | Project 14
File-Integrity Verification · ABES Engineering College · Hariom Mourya · CSE-26

**Source code and project files:** [https://github.com/hariommourya/FileGuard](https://github.com/hariommourya/FileGuard)

## Run on Windows
1. Extract the entire ZIP to a writable folder. Keep app.py and dashboard.html together.
2. Use Python 3.10 or later (tested with 3.14). No pip installation, admin rights or network connection needed.
3. Double-click Start-FileGuard.cmd. Alternatively open a terminal in this folder and run python app.py or py app.py.
4. If the browser does not open, paste the printed local URL into Chrome or Edge. Keep the terminal open. Stop with Ctrl+C.
5. If python is unavailable, install Python from https://www.python.org/downloads/ and enable its PATH option.

## Classroom demonstration
- Start with a fresh extraction. Select Create demo baseline. Six sample files appear inside Demo.
- Immediately select Simulate changes. This one-time action edits app.conf and notes.txt, removes the generated archive.txt and adds debug.log. It runs a verification automatically. No other folder is edited.
- Inspect app.conf. Compare both full digests and mark it Unexpected because logging was disabled without approval. Mark notes.txt Expected because the draft was finalized. The archive removal was planned. The new debug log was outside the approved plan.
- Save each reason before starting another verification. Export CSV saves the selected run, including all rows regardless of the filter. Review edits only apply to the latest scan. The dropdown restores earlier runs for viewing.
- To repeat the original demonstration, extract the original ZIP into another empty folder. Existing runs stay in the original folder.

## Verify your own copies
Under My files, put copies of ordinary files into Watch next to app.py. Create Watch if needed. Record a baseline, change one copy and select Verify files. New baseline trusts the current contents after confirmation. Never rebaseline unexplained changes. Do not use links, junctions or shared writable directories. Use one running instance. Do not edit files during a scan.

## Independent verification
After simulation run this in PowerShell in the project folder.

    Get-FileHash -Algorithm SHA256 .\Demo\app.conf

Compare the output with the observed hash in Inspect. Letter case does not matter.
Run python test_app.py for eight isolated tests. Test files live in temporary folders.

## Contents and privacy
app.py handles hashing, history and the local HTTP API. dashboard.html contains the offline interface. Evidence contains four original screenshots, a CSV export, PowerShell results and the test log. The PDF and PPTX document the exercise.
The local history.sqlite3 stores relative names, hashes, timestamps and reviewer notes. Protect this database and the exports. Neither is tamper-proof. Do not publish real data. For a clean submission use the original ZIP.
This is an on-demand lab tool for small directories. It cannot recover files, identify an editor, verify permissions or detect changes reverted between checks.
