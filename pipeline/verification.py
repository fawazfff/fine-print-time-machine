"""Pure helpers for exact, date-scoped policy quote verification."""
import re
from datetime import date

def norm(text):
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", str(text))
    text = re.sub(r"[“”]", '"', re.sub(r"[‘’]", "'", text))
    text = re.sub(r"[*_#>|]", "", text).replace(chr(96), "")
    return re.sub(r"\s+", " ", text).strip().lower()

def parse_snapshots(raw):
    header = re.compile(r"(?m)^===\s*(.*?)\s*\|\s*Privacy Policy\s*\|\s*as of\s*(\d{4}-\d{2}-\d{2})\s*===\s*$")
    matches = list(header.finditer(raw))
    snapshots = {}
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(raw)
        snapshots[(match.group(1).strip().lower(), match.group(2))] = norm(raw[match.end():end])
    return snapshots

def scoped(evidence, snapshots, aliases=None):
    aliases = aliases or {}
    platform = str(evidence.get("platform", "")).strip().lower()
    platform = aliases.get(platform, platform)
    as_of = str(evidence.get("as_of", "")).strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", as_of):
        return False
    try:
        date.fromisoformat(as_of)
    except ValueError:
        return False
    snapshot = snapshots.get((platform, as_of))
    quote = norm(evidence.get("quote", ""))
    return bool(snapshot) and len(quote) > 12 and quote in snapshot
