# n8n-safe-export

Clean an exported n8n workflow before you push it to GitHub or share it.

An n8n export does not include the API keys saved in n8n's credentials. But it can still include:

- **Pinned data:** real rows, with names, emails and messages
- **Links and IDs** of your Google Drive files, Sheets and Slack channels
- **Email addresses** typed into a node
- **Any key typed directly into a node.** This is the dangerous one

This skill makes a **clean copy** and tells you what it changed. Your original file is never touched.

## Files

| File | What it is |
|---|---|
| `SKILL.md` | Instructions that Claude follows when you use the skill |
| `scripts/clean_n8n.py` | The Python script that does the cleaning. No packages to install |
| `README.md` | This page |

## Use it with Claude

1. Zip the `n8n-safe-export` folder and add it as a skill in Claude. Read the script first, as you
   should with any skill you download.
2. In a chat, attach your workflow JSON and say: *"Make this n8n workflow safe to share."*

## Use it without Claude

You need Python 3.

```bash
python3 scripts/clean_n8n.py my_workflow.json
```

This creates `my_workflow.clean.json` in the same folder. You can pass several files at once.

## What happens to each thing

| Found in the file | What the script does |
|---|---|
| Keys and tokens (OpenAI, Slack, Google, GitHub, AWS, Telegram, Bearer) | Replaced with `YOUR_SECRET`, and reported |
| Pinned data | Removed |
| Emails, Google file links, Slack IDs | Replaced with placeholders |
| Picked files, folders and channels | Replaced, for example with `YOUR_FOLDER_ID` |
| Credential links, workflow ID, n8n instance ID | Removed |
| Webhook IDs | Replaced with new random ones |
| Web addresses, phone numbers, IP addresses | **Only listed.** You decide |

## Example

```text
POSSIBLE KEYS (replaced in the copy; cancel the real key if the original was ever shared):
  - 'Authorization' typed into node 'HTTP'

Replaced or removed:
  - pinned data from 1 node(s)
  - n8n instance ID
  - picked folderId in node 'Upload file'

Please check yourself (not changed):
  - web address in node 'HTTP': https://n8n.example.org
```

## Before you push

1. Read the "Please check yourself" list.
2. Look through your prompts, notes and code for real names. Example emails in prompts are replaced
   too, so check that the prompt still makes sense.
3. Import the clean copy into n8n. It should open with all nodes connected. You will need to choose
   your credentials, files and channels again.
4. Check screenshots and sample CSV files too. The script reads only workflow JSON.

## If you already pushed a real key

**Cancel the key first** on the provider's website. Then fix the file. Deleting it in a new commit is
not enough, because git keeps the old version in its history.

## Limits

This lowers the risk. It cannot recognise every kind of key or every personal detail, so always look
through the file yourself before sharing it.
