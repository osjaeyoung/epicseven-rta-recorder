"""Render a self-contained daily index next to the local match folders."""
import json
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import quote


_SHOTS = (("draft", "영웅 선택"), ("final", "최종 밴"), ("lineup", "출전"), ("result", "결과"))
_STYLE = """
*{box-sizing:border-box}
body{max-width:1180px;margin:auto;padding:32px 20px;background:#10151e;color:#eef2f8;
 font:15px/1.55 "Malgun Gothic",sans-serif;word-break:keep-all;overflow-wrap:anywhere}
header,article>div:first-child,h2,.picks{display:flex;align-items:center;flex-wrap:wrap;gap:8px 14px}
header{margin-bottom:22px}h1,h2,p{margin:0}h1{font-size:24px}h2{font-size:16px}
header p{color:#edcf90}article{margin-bottom:20px;background:#19212e;border:1px solid #303c50;
 border-radius:12px;padding:16px 20px}
time{font-size:18px;font-variant-numeric:tabular-nums}small,.muted{font-size:13px;color:#aab6c9}
strong{border-radius:6px;padding:3px 10px;background:#344155;color:#dde5f1}
.win{color:#8ff0d3;background:#16413f}.loss,.ban{color:#ffb7b2;background:#4d2d37}
a{color:#bbdafa;text-underline-offset:4px}a:hover,a:focus-visible{color:#ffde9b}
article>div>a{margin-left:auto;font-size:13px}
.teams,.shots{display:grid;gap:14px;grid-template-columns:repeat(2,minmax(0,1fr))}
.teams{margin:12px 0 16px;border-top:1px solid #303c50;padding-top:10px}
h2{color:#93c6ff}section+section h2{color:#ffb7b2}small{font-weight:400}
.picks{margin-top:6px;gap:4px 12px}.ban{padding:1px 6px;border-radius:4px}.ban b{font-size:12px}
.shots{grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;text-align:center;font-size:13px}
.shots a{text-decoration:none}.shots img,.empty{display:grid;place-items:center;width:100%;
 aspect-ratio:16/9;object-fit:contain;border-radius:6px;background:#10151e;margin-bottom:5px}
.shots a:hover img{outline:2px solid currentColor}
@media(max-width:800px){body{padding:16px 10px}article{padding:14px}
 .teams{grid-template-columns:1fr}.shots{grid-template-columns:repeat(2,minmax(0,1fr))}}
"""


def _names(slots, count):
    slots = slots if isinstance(slots, list) else []
    for i in range(count):
        hero = slots[i] if i < len(slots) else None
        name = hero.get("name") if isinstance(hero, dict) else None
        if isinstance(name, str) and name.strip():
            yield f"<span>{escape(name.strip())}</span>"
        else:
            yield '<span class="muted">미확인</span>'


def _team(label, picks, bans, banned):
    names = list(_names(picks, 5))
    if type(banned) is int and 0 <= banned < 5:
        names[banned] = f'<span class="ban"><s>{names[banned]}</s> <b>최종 밴</b></span>'
    else:
        names.append('<small>최종 밴 미확인</small>')
    return (f'<section><h2>{label}<small>프리밴 &nbsp;{" · ".join(bans)}</small></h2>'
            f'<div class="picks">{"".join(names)}</div></section>')


def _shot(folder, prefix, name, label):
    if (isinstance(name, str) and not any(c in name for c in "/\\:\0")
            and name.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))):
        path = folder / name
        if not path.is_symlink() and path.is_file():
            url = prefix + quote(name)
            return f'<a href="{url}"><img src="{url}" loading="lazy" alt="">{label}</a>'
    return f'<span class="muted"><span class="empty">이미지 없음</span>{label}</span>'


def _match(path, start, record):
    prefix = "./" + quote(path.parent.name) + "/"
    outcome = record.get("outcome")
    status, result = (("win", "승리") if outcome == "win" else
                      ("loss", "패배") if outcome == "loss" else ("", "결과 미확인"))
    first = record.get("first")
    order = "선픽" if first is True else "후픽" if first is False else "선후픽 미확인"
    if first is not None and record.get("firstInferred"):
        order += " (추정)"
    bans = list(_names(record.get("bans"), 4))
    left = _team("우리 팀", record.get("left"), bans[:2], record.get("bannedLeft"))
    right = _team("상대 팀", record.get("right"), bans[2:], record.get("bannedRight"))
    images = record.get("images")
    images = images if isinstance(images, dict) else {}
    shots = "".join(_shot(path.parent, prefix, images.get(k), label) for k, label in _SHOTS)
    return f"""<article>
<div><time>{start:%H:%M:%S}</time><strong class="{status}">{result}</strong>{order}
<a href="{prefix}{quote(path.name)}">기록 JSON</a></div>
<div class="teams">{left}{right}</div>
<div class="shots">{shots}</div>
</article>"""


def render_day(day: Path) -> str:
    """Return UTF-8 HTML for the day, skipping unreadable or invalid records."""
    matches = []
    for path in day.glob("*/기록.json"):
        try:
            if path.parent.is_symlink() or path.is_symlink():
                continue
            record = json.loads(path.read_text(encoding="utf-8"))
            start = datetime.fromisoformat(record["startedAt"])
            card = _match(path, start, record)
            card.encode("utf-8")  # JSON may contain an escaped, unpaired surrogate.
            matches.append((start.timestamp(), path.parent.name, card))
        except (OSError, ValueError, TypeError, KeyError, OverflowError, RecursionError):
            continue
    title = f"실레나 경기 기록 · {escape(day.name)}"
    cards = "\n".join(card for _, _, card in sorted(matches, reverse=True))
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src file:; style-src 'unsafe-inline'">
<title>{title}</title><style>{_STYLE}</style></head>
<body><header><h1>{title}</h1><p>{len(matches)}경기</p></header>
<main>{cards or '<p>저장된 경기가 없습니다.</p>'}</main></body></html>"""
