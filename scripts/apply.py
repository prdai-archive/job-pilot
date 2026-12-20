#!/usr/bin/env python3
"""job-pilot CLI: local-first job application tracker, Q&A memory, privacy guard,
zero-dependency PDF cover-letter renderer, and T3 Code HTML dashboard generator.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

REPO_ROOT = Path(__file__).resolve().parent.parent
PRIVATE_DIR = REPO_ROOT / "private"
TEMPLATES_DIR = REPO_ROOT / "templates"
DEFAULT_DB = PRIVATE_DIR / "tracker.sqlite"
DEFAULT_PROFILE = PRIVATE_DIR / "profile.json"
DEFAULT_ANSWERS = PRIVATE_DIR / "answers.json"
DEFAULT_PREFS = PRIVATE_DIR / "preferences.json"

VALID_STATUSES = (
    "discovered",
    "queued",
    "drafted",
    "needs_user_input",
    "needs_captcha_or_login",
    "ready_to_submit",
    "applied",
    "skipped",
    "failed",
)

TRACKING_QUERY_PREFIXES = ("utm_", "gh_", "lever-", "ashby_", "fbclid", "gclid", "mc_")
TRACKING_QUERY_KEYS = {"ref", "referrer", "source", "src", "trk", "trackingid", "refid"}

ALLOWED_EMAIL_DOMAINS = (
    "example.com",
    "example.org",
    "example.net",
    "users.noreply.github.com",
    "localhost",
)


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def normalize_url(raw_url: str) -> str:
    url = raw_url.strip()
    if not url:
        return ""
    parsed = urlparse(url)
    scheme = (parsed.scheme or "https").lower()
    netloc = parsed.netloc.lower()
    path = re.sub(r"/+$", "", parsed.path or "")
    kept_params = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if k.lower() not in TRACKING_QUERY_KEYS
        and not any(k.lower().startswith(p) for p in TRACKING_QUERY_PREFIXES)
    ]
    kept_params.sort()
    query = urlencode(kept_params)
    return urlunparse((scheme, netloc, path, "", query, ""))


def connect_db(db_path: Path = DEFAULT_DB) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            url TEXT NOT NULL,
            normalized_url TEXT NOT NULL,
            location TEXT DEFAULT '',
            board TEXT DEFAULT '',
            fit_score INTEGER,
            status TEXT NOT NULL DEFAULT 'discovered',
            blocker TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            artifact_dir TEXT DEFAULT '',
            applied_at TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_jobs_norm_url ON jobs(normalized_url)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_jobs_company_role ON jobs(lower(company), lower(role))"
    )
    conn.commit()
    return conn


def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {k: row[k] for k in row.keys()}


# ---------------------------------------------------------------------------
# Subcommand: init
# ---------------------------------------------------------------------------


def cmd_init(args: argparse.Namespace) -> int:
    private_dir = Path(args.private_dir).resolve()
    (private_dir / "cv").mkdir(parents=True, exist_ok=True)
    (private_dir / "artifacts").mkdir(parents=True, exist_ok=True)
    (private_dir / "screenshots").mkdir(parents=True, exist_ok=True)

    copies = [
        ("profile.example.json", "profile.json"),
        ("answers.example.json", "answers.json"),
        ("preferences.example.json", "preferences.json"),
        ("cover-letter-style.example.md", "cover-letter-style.md"),
    ]
    created: list[str] = []
    skipped: list[str] = []
    for src_name, dst_name in copies:
        src = TEMPLATES_DIR / src_name
        dst = private_dir / dst_name
        if not src.exists():
            continue
        if dst.exists() and not args.force:
            skipped.append(str(dst))
            continue
        shutil.copy2(src, dst)
        created.append(str(dst))

    db_path = private_dir / "tracker.sqlite"
    connect_db(db_path).close()

    hook_configured = False
    if (REPO_ROOT / ".git").exists() and (REPO_ROOT / ".githooks").exists():
        res = subprocess.run(
            ["git", "config", "core.hooksPath", ".githooks"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        hook_configured = res.returncode == 0

    print(
        json.dumps(
            {
                "ok": True,
                "private_dir": str(private_dir),
                "database": str(db_path),
                "created": created,
                "skipped_existing": skipped,
                "git_hook_configured": hook_configured,
            },
            indent=2,
        )
    )
    return 0


# ---------------------------------------------------------------------------
# Subcommand: check-privacy
# ---------------------------------------------------------------------------

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
INTL_PHONE_RE = re.compile(r"(?<!\w)\+[1-9][0-9\-\s]{7,16}[0-9](?!\w)")
RESTRICTED_EXTS = {".pdf", ".docx", ".doc", ".sqlite", ".sqlite3", ".db"}


def check_file_content_for_pii(rel_path: str, text: str) -> list[str]:
    issues: list[str] = []
    for match in EMAIL_RE.finditer(text):
        email = match.group(0)
        domain = match.group(1).lower()
        if not any(domain == d or domain.endswith("." + d) for d in ALLOWED_EMAIL_DOMAINS):
            issues.append(f"{rel_path}: non-example email detected ({email})")
    for match in INTL_PHONE_RE.finditer(text):
        phone = match.group(0).strip()
        digits = re.sub(r"\D", "", phone)
        # Allow RFC/fictional 555-01xx example numbers
        if "55501" in digits or digits.startswith("155501"):
            continue
        if len(digits) >= 9:
            issues.append(f"{rel_path}: possible personal phone number detected ({phone})")
    return issues


def cmd_check_privacy(args: argparse.Namespace) -> int:
    if args.staged:
        cmd = ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"]
    else:
        cmd = ["git", "ls-files"]
    res = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"git command failed: {res.stderr.strip()}", file=sys.stderr)
        return 2

    files = [line.strip() for line in res.stdout.splitlines() if line.strip()]
    issues: list[str] = []

    for rel in files:
        p = Path(rel)
        parts = p.parts
        if "private" in parts:
            issues.append(f"{rel}: path inside private/ must never be committed")
            continue
        if p.suffix.lower() in RESTRICTED_EXTS or p.name == ".env" or p.name.startswith(".env."):
            if p.name != ".env.example":
                issues.append(f"{rel}: restricted file type/name")
                continue
        abs_path = REPO_ROOT / rel
        if not abs_path.is_file():
            continue
        if args.staged:
            blob = subprocess.run(
                ["git", "show", f":{rel}"],
                cwd=REPO_ROOT,
                capture_output=True,
            )
            raw = blob.stdout
        else:
            raw = abs_path.read_bytes()
        if b"\x00" in raw[:4096]:
            continue
        text = raw.decode("utf-8", errors="ignore")
        issues.extend(check_file_content_for_pii(rel, text))

    if issues:
        print("❌ Privacy check FAILED:", file=sys.stderr)
        for item in issues:
            print(f"  - {item}", file=sys.stderr)
        return 1

    print(f"✅ Privacy check passed ({len(files)} file(s) scanned).")
    return 0


# ---------------------------------------------------------------------------
# Subcommand: jobs
# ---------------------------------------------------------------------------


def find_duplicate(
    conn: sqlite3.Connection, norm_url: str, company: str = "", role: str = ""
) -> sqlite3.Row | None:
    if norm_url:
        row = conn.execute(
            "SELECT * FROM jobs WHERE normalized_url = ? LIMIT 1", (norm_url,)
        ).fetchone()
        if row:
            return row
    if company and role:
        row = conn.execute(
            "SELECT * FROM jobs WHERE lower(company) = lower(?) AND lower(role) = lower(?) LIMIT 1",
            (company.strip(), role.strip()),
        ).fetchone()
        if row:
            return row
    return None


def cmd_jobs_add(args: argparse.Namespace) -> int:
    conn = connect_db(Path(args.db))
    norm_url = normalize_url(args.url)
    existing = find_duplicate(conn, norm_url, args.company, args.role)
    if existing:
        print(
            json.dumps(
                {"duplicate": True, "job": row_to_dict(existing)},
                indent=2,
            )
        )
        conn.close()
        return 0

    now = utc_now()
    applied_at = now if args.status == "applied" else ""
    cur = conn.execute(
        """
        INSERT INTO jobs (
            company, role, url, normalized_url, location, board,
            fit_score, status, blocker, notes, artifact_dir,
            applied_at, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            args.company.strip(),
            args.role.strip(),
            args.url.strip(),
            norm_url,
            args.location.strip(),
            args.board.strip(),
            args.fit_score,
            args.status,
            args.blocker.strip(),
            args.notes.strip(),
            args.artifact_dir.strip(),
            applied_at,
            now,
            now,
        ),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM jobs WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    print(json.dumps({"duplicate": False, "job": row_to_dict(row)}, indent=2))
    return 0


def cmd_jobs_exists(args: argparse.Namespace) -> int:
    conn = connect_db(Path(args.db))
    norm_url = normalize_url(args.url or "")
    existing = find_duplicate(conn, norm_url, args.company or "", args.role or "")
    conn.close()
    print(
        json.dumps(
            {
                "exists": existing is not None,
                "job": row_to_dict(existing) if existing else None,
            },
            indent=2,
        )
    )
    return 0


def cmd_jobs_update(args: argparse.Namespace) -> int:
    conn = connect_db(Path(args.db))
    row = conn.execute("SELECT * FROM jobs WHERE id = ?", (args.id,)).fetchone()
    if not row:
        conn.close()
        print(json.dumps({"ok": False, "error": f"Job id {args.id} not found"}))
        return 1

    updates: dict[str, Any] = {"updated_at": utc_now()}
    if args.status is not None:
        updates["status"] = args.status
        if args.status == "applied" and not row["applied_at"]:
            updates["applied_at"] = updates["updated_at"]
    if args.fit_score is not None:
        updates["fit_score"] = args.fit_score
    if args.blocker is not None:
        updates["blocker"] = args.blocker
    if args.notes is not None:
        updates["notes"] = args.notes
    if args.artifact_dir is not None:
        updates["artifact_dir"] = args.artifact_dir
    if args.board is not None:
        updates["board"] = args.board
    if args.location is not None:
        updates["location"] = args.location

    set_clause = ", ".join(f"{k} = ?" for k in updates)
    conn.execute(
        f"UPDATE jobs SET {set_clause} WHERE id = ?",
        (*updates.values(), args.id),
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM jobs WHERE id = ?", (args.id,)).fetchone()
    conn.close()
    print(json.dumps({"ok": True, "job": row_to_dict(updated)}, indent=2))
    return 0


def cmd_jobs_list(args: argparse.Namespace) -> int:
    conn = connect_db(Path(args.db))
    if args.status:
        rows = conn.execute(
            "SELECT * FROM jobs WHERE status = ? ORDER BY updated_at DESC LIMIT ?",
            (args.status, args.limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM jobs ORDER BY updated_at DESC LIMIT ?",
            (args.limit,),
        ).fetchall()
    conn.close()
    jobs = [row_to_dict(r) for r in rows]
    print(json.dumps({"count": len(jobs), "jobs": jobs}, indent=2))
    return 0


def cmd_jobs_stats(args: argparse.Namespace) -> int:
    conn = connect_db(Path(args.db))
    total = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    by_status = {
        r["status"]: r["cnt"]
        for r in conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM jobs GROUP BY status"
        ).fetchall()
    }
    by_board = {
        (r["board"] or "Unknown"): r["cnt"]
        for r in conn.execute(
            "SELECT board, COUNT(*) AS cnt FROM jobs GROUP BY board ORDER BY cnt DESC"
        ).fetchall()
    }
    conn.close()
    print(
        json.dumps(
            {"total": total, "by_status": by_status, "by_board": by_board},
            indent=2,
        )
    )
    return 0


# ---------------------------------------------------------------------------
# Subcommand: answers
# ---------------------------------------------------------------------------


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {path}. Run `python3 scripts/apply.py init` first."
        )
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def find_missing_values(obj: Any, prefix: str = "") -> list[str]:
    missing: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            full = f"{prefix}.{k}" if prefix else k
            missing.extend(find_missing_values(v, full))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            missing.extend(find_missing_values(v, f"{prefix}[{i}]"))
    elif isinstance(obj, str) and "NEED_USER_INPUT" in obj:
        missing.append(prefix)
    return missing


def cmd_answers_missing(args: argparse.Namespace) -> int:
    result: dict[str, list[str]] = {}
    for name, path in (("profile", Path(args.profile)), ("answers", Path(args.answers))):
        if path.exists():
            result[name] = find_missing_values(load_json(path))
        else:
            result[name] = [f"FILE_MISSING:{path}"]
    print(json.dumps(result, indent=2))
    return 0


def cmd_answers_set(args: argparse.Namespace) -> int:
    path = Path(args.answers)
    data = load_json(path)
    parts = args.path.split(".")
    cur: Any = data
    for key in parts[:-1]:
        if key not in cur or not isinstance(cur[key], dict):
            cur[key] = {}
        cur = cur[key]
    val: Any = args.value
    if args.json_value:
        val = json.loads(args.value)
    cur[parts[-1]] = val
    save_json(path, data)
    print(json.dumps({"ok": True, "path": args.path, "value": val}, indent=2))
    return 0


def cmd_answers_add_qa(args: argparse.Namespace) -> int:
    path = Path(args.answers)
    data = load_json(path)
    qa_list = data.setdefault("custom_qa", [])
    tags = [t.strip() for t in args.tags.split(",") if t.strip()] if args.tags else []
    q_norm = args.question.strip().lower()
    updated = False
    for entry in qa_list:
        if str(entry.get("question", "")).strip().lower() == q_norm:
            entry["answer"] = args.answer.strip()
            entry["tags"] = sorted(set(entry.get("tags", [])) | set(tags))
            entry["updated_at"] = utc_now()
            updated = True
            break
    if not updated:
        qa_list.append(
            {
                "question": args.question.strip(),
                "answer": args.answer.strip(),
                "tags": tags,
                "updated_at": utc_now(),
            }
        )
    save_json(path, data)
    print(json.dumps({"ok": True, "updated": updated, "count": len(qa_list)}, indent=2))
    return 0


def cmd_answers_search(args: argparse.Namespace) -> int:
    path = Path(args.answers)
    data = load_json(path)
    query = args.query.strip().lower()
    matches = []
    for entry in data.get("custom_qa", []):
        hay = " ".join(
            [
                str(entry.get("question", "")),
                str(entry.get("answer", "")),
                " ".join(entry.get("tags", [])),
            ]
        ).lower()
        if query in hay:
            matches.append(entry)
    print(json.dumps({"query": args.query, "matches": matches}, indent=2))
    return 0


# ---------------------------------------------------------------------------
# Subcommand: render-pdf (zero-dependency pure Python PDF 1.4 writer)
# ---------------------------------------------------------------------------

UNICODE_REPLACEMENTS = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2013": "-",
    "\u2014": "--",
    "\u2022": "-",
    "\u00a0": " ",
    "\u2026": "...",
}


def sanitize_pdf_text(text: str) -> str:
    for src, dst in UNICODE_REPLACEMENTS.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def escape_pdf_string(text: str) -> str:
    safe = sanitize_pdf_text(text)
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def write_simple_pdf(
    body_text: str,
    output_path: Path,
    title: str = "",
    author: str = "",
) -> None:
    """Render clean plain-text / lightweight-markdown text to a valid multi-page PDF."""
    page_w, page_h = 612, 792  # US Letter (pt)
    margin_x, margin_top, margin_bottom = 64, 64, 64
    usable_w = page_w - 2 * margin_x

    lines_spec: list[tuple[str, str, int, int]] = []  # (font, text, size, leading)
    if title:
        lines_spec.append(("F2", title.strip(), 15, 22))
        lines_spec.append(("F1", "", 11, 8))

    for raw_line in body_text.splitlines():
        stripped = raw_line.rstrip()
        if not stripped:
            lines_spec.append(("F1", "", 11, 10))
            continue
        if stripped.startswith("# "):
            lines_spec.append(("F2", stripped[2:].strip(), 15, 22))
        elif stripped.startswith("## "):
            lines_spec.append(("F2", stripped[3:].strip(), 12, 18))
        elif stripped.startswith(("- ", "* ")):
            wrapped = textwrap.wrap(stripped[2:].strip(), width=82) or [""]
            for idx, part in enumerate(wrapped):
                prefix = "- " if idx == 0 else "  "
                lines_spec.append(("F1", prefix + part, 11, 16))
        else:
            # Strip simple **bold** markers for clean ATS text
            clean = re.sub(r"\*\*(.+?)\*\*", r"\1", stripped)
            max_chars = max(40, int(usable_w / 5.7))
            wrapped = textwrap.wrap(clean, width=max_chars) or [""]
            for part in wrapped:
                lines_spec.append(("F1", part, 11, 16))

    pages: list[list[str]] = []
    current_ops: list[str] = []
    y = page_h - margin_top

    for font, text, size, leading in lines_spec:
        if y - leading < margin_bottom:
            pages.append(current_ops)
            current_ops = []
            y = page_h - margin_top
        if text:
            escaped = escape_pdf_string(text)
            current_ops.append(f"BT /{font} {size} Tf {margin_x} {y} Td ({escaped}) Tj ET")
        y -= leading

    if current_ops or not pages:
        pages.append(current_ops)

    objects: list[bytes] = []

    def add_obj(payload: str | bytes) -> int:
        data = payload.encode("latin-1") if isinstance(payload, str) else payload
        objects.append(data)
        return len(objects)

    # Reserve object IDs: 1=Catalog, 2=Pages, 3=Helvetica, 4=Helvetica-Bold, 5=Info
    catalog_id = add_obj("")
    pages_id = add_obj("")
    font_reg_id = add_obj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    font_bold_id = add_obj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
    info_parts = ["/Producer (job-pilot pure-python PDF writer)"]
    if title:
        info_parts.append(f"/Title ({escape_pdf_string(title)})")
    if author:
        info_parts.append(f"/Author ({escape_pdf_string(author)})")
    info_id = add_obj("<< " + " ".join(info_parts) + " >>")

    page_ids: list[int] = []
    for ops in pages:
        stream_str = "\n".join(ops)
        stream_bytes = stream_str.encode("latin-1")
        content_id = add_obj(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
            + stream_bytes
            + b"\nendstream"
        )
        page_id = add_obj(
            f"<< /Type /Page /Parent {pages_id} 0 R "
            f"/MediaBox [0 0 {page_w} {page_h}] "
            f"/Resources << /Font << /F1 {font_reg_id} 0 R /F2 {font_bold_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>"
        )
        page_ids.append(page_id)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("latin-1")
    objects[pages_id - 1] = (
        f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("latin-1")
    )

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = [0]
    for idx, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("latin-1"))
        out.extend(obj)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    out.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R /Info {info_id} 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("latin-1")
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(bytes(out))


def cmd_render_pdf(args: argparse.Namespace) -> int:
    in_path = Path(args.input)
    out_path = Path(args.output)
    text = in_path.read_text(encoding="utf-8")
    write_simple_pdf(text, out_path, title=args.title or "", author=args.author or "")
    print(
        json.dumps(
            {"ok": True, "output": str(out_path.resolve()), "bytes": out_path.stat().st_size},
            indent=2,
        )
    )
    return 0


# ---------------------------------------------------------------------------
# Subcommand: report (self-contained HTML dashboard for T3 Code html_preview/html_render)
# ---------------------------------------------------------------------------

STATUS_COLORS = {
    "applied": ("#10b981", "#064e3b"),
    "ready_to_submit": ("#3b82f6", "#1e3a8a"),
    "needs_user_input": ("#f59e0b", "#78350f"),
    "needs_captcha_or_login": ("#ef4444", "#7f1d1d"),
    "drafted": ("#8b5cf6", "#4c1d95"),
    "queued": ("#06b6d4", "#164e63"),
    "discovered": ("#64748b", "#334155"),
    "skipped": ("#94a3b8", "#334155"),
    "failed": ("#dc2626", "#7f1d1d"),
}


def cmd_report(args: argparse.Namespace) -> int:
    conn = connect_db(Path(args.db))
    rows = [
        row_to_dict(r)
        for r in conn.execute("SELECT * FROM jobs ORDER BY updated_at DESC LIMIT 200").fetchall()
    ]
    conn.close()

    counts = {s: 0 for s in VALID_STATUSES}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1

    total = len(rows)
    applied = counts["applied"]
    attention = counts["needs_user_input"] + counts["needs_captcha_or_login"] + counts["ready_to_submit"]
    in_pipeline = counts["discovered"] + counts["queued"] + counts["drafted"]

    table_rows = []
    for r in rows:
        fg, _ = STATUS_COLORS.get(r["status"], ("#64748b", "#334155"))
        fit = f"{r['fit_score']}%" if r["fit_score"] is not None else "-"
        blocker = html.escape(r["blocker"] or r["notes"] or "")
        url_safe = html.escape(r["url"])
        table_rows.append(
            f"""
            <tr>
              <td><strong>{html.escape(r['company'])}</strong></td>
              <td><a href="{url_safe}" target="_blank" rel="noopener">{html.escape(r['role'])}</a></td>
              <td>{html.escape(r['location'] or '-')}</td>
              <td>{html.escape(r['board'] or '-')}</td>
              <td>{fit}</td>
              <td><span class="badge" style="border-color:{fg};color:{fg}">{html.escape(r['status'])}</span></td>
              <td class="notes">{blocker}</td>
            </tr>
            """
        )

    if not table_rows:
        table_rows.append(
            '<tr><td colspan="7" class="empty">No applications tracked yet. Start a job-hunt thread to discover and apply.</td></tr>'
        )

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>job-pilot Application Pipeline</title>
<style>
  :root {{
    --bg: #0b0f17;
    --card: #131a26;
    --border: #233044;
    --text: #e6edf7;
    --muted: #8ea0b8;
    --accent: #38bdf8;
  }}
  @media (prefers-color-scheme: light) {{
    :root {{
      --bg: #f8fafc;
      --card: #ffffff;
      --border: #e2e8f0;
      --text: #0f172a;
      --muted: #64748b;
      --accent: #0284c7;
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 20px; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg); color: var(--text); font-size: 13px; line-height: 1.45;
  }}
  h1 {{ margin: 0 0 4px; font-size: 18px; letter-spacing: -0.02em; }}
  .sub {{ color: var(--muted); margin-bottom: 16px; font-size: 12px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin-bottom: 18px; }}
  .kpi {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; }}
  .kpi .label {{ color: var(--muted); font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; }}
  .kpi .val {{ font-size: 24px; font-weight: 700; margin-top: 4px; }}
  .table-wrap {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; overflow: hidden; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th, td {{ text-align: left; padding: 9px 11px; border-bottom: 1px solid var(--border); vertical-align: top; }}
  th {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); }}
  tr:last-child td {{ border-bottom: none; }}
  a {{ color: var(--accent); text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; border: 1px solid; font-size: 11px; font-weight: 600; white-space: nowrap; }}
  .notes {{ color: var(--muted); max-width: 240px; word-break: break-word; }}
  .empty {{ text-align: center; color: var(--muted); padding: 28px; }}
</style>
</head>
<body>
  <h1>job-pilot Pipeline</h1>
  <div class="sub">Updated {html.escape(utc_now())} &middot; Local private tracker</div>
  <div class="kpis">
    <div class="kpi"><div class="label">Total Tracked</div><div class="val">{total}</div></div>
    <div class="kpi"><div class="label">Applied</div><div class="val" style="color:#10b981">{applied}</div></div>
    <div class="kpi"><div class="label">Needs Attention</div><div class="val" style="color:#f59e0b">{attention}</div></div>
    <div class="kpi"><div class="label">In Queue</div><div class="val" style="color:#38bdf8">{in_pipeline}</div></div>
  </div>
  <div class="table-wrap">
    <table>
      <thead>
        <tr>
          <th>Company</th>
          <th>Role</th>
          <th>Location</th>
          <th>Board</th>
          <th>Fit</th>
          <th>Status</th>
          <th>Notes / Blocker</th>
        </tr>
      </thead>
      <tbody>
        {"".join(table_rows)}
      </tbody>
    </table>
  </div>
</body>
</html>
"""
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")
    print(json.dumps({"ok": True, "output": str(out_path.resolve()), "total": total}, indent=2))
    return 0


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="apply.py", description="job-pilot local CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize private/ workspace and git privacy hook")
    p_init.add_argument("--private-dir", default=str(PRIVATE_DIR))
    p_init.add_argument("--force", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_priv = sub.add_parser("check-privacy", help="Scan tracked/staged files for private data leaks")
    grp = p_priv.add_mutually_exclusive_group()
    grp.add_argument("--staged", action="store_true", help="Scan staged files (pre-commit)")
    grp.add_argument("--repo", action="store_true", help="Scan all git-tracked files")
    p_priv.set_defaults(func=cmd_check_privacy)

    p_jobs = sub.add_parser("jobs", help="Manage job application tracker & deduplication")
    p_jobs.add_argument("--db", default=str(DEFAULT_DB))
    jobs_sub = p_jobs.add_subparsers(dest="jobs_cmd", required=True)

    p_jadd = jobs_sub.add_parser("add", help="Add a job if not already tracked")
    p_jadd.add_argument("--company", required=True)
    p_jadd.add_argument("--role", required=True)
    p_jadd.add_argument("--url", required=True)
    p_jadd.add_argument("--location", default="")
    p_jadd.add_argument("--board", default="")
    p_jadd.add_argument("--fit-score", type=int, default=None)
    p_jadd.add_argument("--status", choices=VALID_STATUSES, default="discovered")
    p_jadd.add_argument("--blocker", default="")
    p_jadd.add_argument("--notes", default="")
    p_jadd.add_argument("--artifact-dir", default="")
    p_jadd.set_defaults(func=cmd_jobs_add)

    p_jex = jobs_sub.add_parser("exists", help="Check if a job URL or company+role is already tracked")
    p_jex.add_argument("--url", default="")
    p_jex.add_argument("--company", default="")
    p_jex.add_argument("--role", default="")
    p_jex.set_defaults(func=cmd_jobs_exists)

    p_jupd = jobs_sub.add_parser("update", help="Update an existing tracked job")
    p_jupd.add_argument("--id", type=int, required=True)
    p_jupd.add_argument("--status", choices=VALID_STATUSES, default=None)
    p_jupd.add_argument("--fit-score", type=int, default=None)
    p_jupd.add_argument("--blocker", default=None)
    p_jupd.add_argument("--notes", default=None)
    p_jupd.add_argument("--artifact-dir", default=None)
    p_jupd.add_argument("--board", default=None)
    p_jupd.add_argument("--location", default=None)
    p_jupd.set_defaults(func=cmd_jobs_update)

    p_jls = jobs_sub.add_parser("list", help="List tracked jobs")
    p_jls.add_argument("--status", choices=VALID_STATUSES, default=None)
    p_jls.add_argument("--limit", type=int, default=50)
    p_jls.set_defaults(func=cmd_jobs_list)

    p_jst = jobs_sub.add_parser("stats", help="Show pipeline counts")
    p_jst.set_defaults(func=cmd_jobs_stats)

    p_ans = sub.add_parser("answers", help="Manage private Q&A memory bank")
    p_ans.add_argument("--profile", default=str(DEFAULT_PROFILE))
    p_ans.add_argument("--answers", default=str(DEFAULT_ANSWERS))
    ans_sub = p_ans.add_subparsers(dest="answers_cmd", required=True)

    p_amiss = ans_sub.add_parser("missing", help="List NEED_USER_INPUT fields")
    p_amiss.set_defaults(func=cmd_answers_missing)

    p_aset = ans_sub.add_parser("set", help="Set a dotted key in private/answers.json")
    p_aset.add_argument("--path", required=True)
    p_aset.add_argument("--value", required=True)
    p_aset.add_argument("--json-value", action="store_true")
    p_aset.set_defaults(func=cmd_answers_set)

    p_aadd = ans_sub.add_parser("add-qa", help="Save a reusable Q&A pair")
    p_aadd.add_argument("--question", required=True)
    p_aadd.add_argument("--answer", required=True)
    p_aadd.add_argument("--tags", default="")
    p_aadd.set_defaults(func=cmd_answers_add_qa)

    p_asrch = ans_sub.add_parser("search", help="Search saved Q&A pairs")
    p_asrch.add_argument("--query", required=True)
    p_asrch.set_defaults(func=cmd_answers_search)

    p_pdf = sub.add_parser("render-pdf", help="Render text/markdown cover letter to a clean PDF")
    p_pdf.add_argument("--input", required=True)
    p_pdf.add_argument("--output", required=True)
    p_pdf.add_argument("--title", default="")
    p_pdf.add_argument("--author", default="")
    p_pdf.set_defaults(func=cmd_render_pdf)

    p_rep = sub.add_parser("report", help="Generate self-contained HTML dashboard for T3 Code")
    p_rep.add_argument("--db", default=str(DEFAULT_DB))
    p_rep.add_argument("--output", default=str(PRIVATE_DIR / "dashboard.html"))
    p_rep.set_defaults(func=cmd_report)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
