#!/usr/bin/env python3
"""Make a copy of an exported n8n workflow that is safer to share.

Usage:   python3 clean_n8n.py workflow.json [more.json ...]
Output:  workflow.clean.json next to each file. The original is never changed.
Needs only Python 3, no packages. It never prints a secret in full.
Exit code: 0 = cleaned, 1 = a possible key was found, 2 = a file could not be read.
"""
import json
import re
import sys
import uuid
from pathlib import Path

# 1. Text that looks like a real key. Always replaced, always reported.
SECRETS = {
    "OpenAI-style key": r"\bsk-[A-Za-z0-9_-]{16,}",
    "Slack token": r"\bxox[a-z]-[A-Za-z0-9-]{10,}|\bxapp-[A-Za-z0-9-]{10,}",
    "Slack webhook": r"https://hooks\.slack\.com/services/[A-Za-z0-9/]+",
    "GitHub token": r"\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}",
    "Google API key": r"\bAIza[A-Za-z0-9_-]{30,}",
    "Google secret or token": r"\bGOCSPX-[A-Za-z0-9_-]{10,}|\bya29\.[A-Za-z0-9_.-]{10,}",
    "AWS key": r"\bAKIA[A-Z0-9]{16}\b",
    "Telegram bot token": r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b",
    "Bearer token": r"(?<=Bearer )[A-Za-z0-9._~+/=-]{16,}",
    "Private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)",
}
# 2. Personal details. Replaced with a placeholder.
PERSONAL = [
    ("email address", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}", "user@example.com"),
    ("Google file link", r"https://(?:docs|drive)\.google\.com/[^\s\"'<>)}]+", "https://YOUR_GOOGLE_FILE_LINK"),
    ("Slack ID", r"\b[CUTGDWB](?=[A-Z0-9]*\d)[A-Z0-9]{8,11}\b", "YOUR_SLACK_ID"),
]
# 3. Things only a person can judge. Reported, not changed.
REVIEW = [
    ("phone number?", r"(?<![\w.-])\+?\d[\d ()-]{8,14}\d(?![\w.-])"),
    ("IP address", r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    ("web address", r"https?://[^\s\"'<>)}/]+"),
]
# Field names whose value is normally a secret
SECRET_NAME = re.compile(r"^(x-)?(authorization|api[-_ ]?key|(access|auth|bot|bearer)[-_ ]?token|token|(client[-_ ]?)?secret|password)$", re.I)
# Workflow-level fields that identify your n8n, not needed for import
DROP = ("id", "versionId", "activeVersionId", "activeVersion", "versionCounter", "triggerCount", "shared", "staticData")


def clean_file(path):
    flow = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(flow, dict) or not isinstance(flow.get("nodes"), list):
        raise ValueError("this is not an n8n workflow export")
    changed, secrets, review = [], [], []

    def clean_text(text, where):
        for label, pattern in SECRETS.items():
            text, n = re.subn(pattern, "YOUR_SECRET", text)
            if n:
                secrets.append(f"{label} in {where}")
        for label, pattern, placeholder in PERSONAL:
            found = [m for m in re.findall(pattern, text) if not m.lower().endswith("example.com")]
            if found:
                text = re.sub(pattern, placeholder, text)
                changed.append(f"{len(found)} x {label} in {where}")
        for label, pattern in REVIEW:
            for m in sorted(set(re.findall(pattern, text))):
                if "YOUR_" not in m:
                    review.append(f"{label} in {where}: {m}")
        return text

    def walk(value, where, key=""):
        if isinstance(value, str):
            is_expression = value.startswith("=") and "{{" in value
            if SECRET_NAME.match(key) and value and not is_expression and not value.startswith("YOUR_"):
                secrets.append(f"'{key}' typed into {where}")
                return "YOUR_SECRET"
            return clean_text(value, where)
        if isinstance(value, list):
            return [walk(v, where, key) for v in value]
        if not isinstance(value, dict):
            return value
        # A picked item (file, sheet, channel): n8n saves its ID, name and link
        if value.get("__rl"):
            return clean_picked(value, where, key)
        # A header or query pair such as {"name": "Authorization", "value": "..."}
        name = value.get("name")
        if isinstance(name, str) and "value" in value and SECRET_NAME.match(name):
            return {k: walk(v, where, name if k == "value" else "") for k, v in value.items()}
        return {k: walk(v, where, k) for k, v in value.items()}

    def clean_picked(item, where, key):
        raw = str(item.get("value", ""))
        private = ("cachedResultUrl" in item or raw.startswith("http")
                   or re.fullmatch(r"[A-Za-z0-9_-]{20,}", raw)
                   or re.fullmatch(PERSONAL[2][1], raw))
        if raw.startswith("YOUR_"):                  # already a placeholder: keep it
            out = {k: v for k, v in item.items() if k != "cachedResultUrl"}
            if "cachedResultName" in out:
                out["cachedResultName"] = raw
            return out
        is_tab_number = re.fullmatch(r"(gid=)?\d+", raw)   # a sheet tab, not private
        if key == "model" or is_tab_number or not private or raw.startswith("="):
            return {k: walk(v, where) for k, v in item.items() if k != "cachedResultUrl"}
        words = re.sub(r"([a-z])([A-Z])", r"\1_\2", key or "item").upper()
        changed.append(f"picked {key or 'item'} in {where}")
        out = {k: v for k, v in item.items() if k != "cachedResultUrl"}
        out["value"] = f"YOUR_{words}"
        if "cachedResultName" in out:
            out["cachedResultName"] = f"YOUR_{words}"
        return out

    # Workflow level
    if flow.get("pinData"):
        changed.append(f"pinned data from {len(flow['pinData'])} node(s)")
    flow["pinData"] = {}
    for k in DROP:
        if flow.pop(k, None):
            changed.append(f"workflow field '{k}'")
    if isinstance(flow.get("meta"), dict) and flow["meta"].pop("instanceId", None):
        changed.append("n8n instance ID")

    # Node level
    for node in flow["nodes"]:
        where = f"node '{node.get('name', '?')}'"
        if node.pop("credentials", None):
            changed.append(f"credential link in {where}")
        old = node.get("webhookId")
        if old:
            node["webhookId"] = str(uuid.uuid4())
            if node.get("parameters", {}).get("path") == old:
                node["parameters"]["path"] = node["webhookId"]
            changed.append(f"webhook ID in {where}")
        for part in ("parameters", "notes"):
            if part in node:
                node[part] = walk(node[part], where)
    for k in ("name", "description", "settings"):
        if k in flow:
            flow[k] = walk(flow[k], f"workflow {k}")

    out = path.with_name(path.stem + ".clean.json")
    text = json.dumps(flow, indent=2, ensure_ascii=False)
    # Last check on the finished text: nothing key-shaped may be left
    left = [label for label, p in SECRETS.items() if re.search(p, text)]
    if left:
        raise ValueError("still contains: " + ", ".join(left) + ". No clean copy was written")
    out.write_text(text + "\n", encoding="utf-8")
    return out, changed, secrets, review


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    code = 0
    for name in sys.argv[1:]:
        print(f"\n=== {name}")
        try:
            out, changed, secrets, review = clean_file(Path(name))
        except (OSError, ValueError) as error:
            print(f"Could not clean this file: {error}")
            code = 2
            continue
        for title, rows in (("POSSIBLE KEYS (replaced in the copy; cancel the real key if the original was ever shared)", secrets),
                            ("Replaced or removed", changed),
                            ("Please check yourself (not changed)", review)):
            if rows:
                print(f"\n{title}:")
                for row in dict.fromkeys(rows):
                    print(f"  - {row}")
        print(f"\nClean copy: {out}")
        if secrets:
            code = max(code, 1)
    return code


if __name__ == "__main__":
    sys.exit(main())
