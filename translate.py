#!/usr/bin/env python3
"""Translate Luther 1545 chapters with the xAI API, one chapter at a time.

The script is resumable: chapters that already have an output file are skipped
unless you pass --force. Use --dry-run to estimate cost without an API key.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import kit_common as kit


USAGE_LOG = kit.LOG_DIR / "usage.jsonl"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Translate Luther 1545 chapters with the xAI API (resumable)."
    )
    p.add_argument("--book", help="Book name, folder, short name, or number (e.g. Genesis, 45_Romans, Röm, 43).")
    p.add_argument("--range", dest="range_", help="Chapters to do, e.g. 1 or 1-3 or 1,4,8-10. Default: all in the book.")
    p.add_argument("--all", action="store_true", help="Translate every remaining chapter in the Bible (including Apocrypha).")
    p.add_argument("--canon-only", action="store_true", help="With --all, skip the Apocrypha.")
    p.add_argument("--dry-run", action="store_true", help="Estimate tokens and cost; do not call the API.")
    p.add_argument("--mock", action="store_true", help="Write placeholder output without calling the API (for testing).")
    p.add_argument("--force", action="store_true", help="Overwrite chapters that are already translated.")
    p.add_argument("--model", help="xAI model id (default from config.json, currently grok-4.3).")
    p.add_argument("--reasoning-effort", help="none, low, medium, high, or xhigh. Default from config.json: none.")
    p.add_argument("--register", choices=["modern", "archaic"], help="English register. Default from config.json: modern.")
    p.add_argument("--include-notes", dest="include_notes", action="store_true", default=None, help="Translate Luther's NOTE lines (default).")
    p.add_argument("--verses-only", dest="verses_only", action="store_true", help="Skip NOTE lines; still copy XREF lines if present.")
    p.add_argument("--api-base", help="API base URL. Default: https://api.x.ai/v1")
    p.add_argument("--sleep", type=float, help="Seconds to wait between API calls. Default from config.json.")
    p.add_argument("--list-books", action="store_true", help="Print the book list and exit.")
    p.add_argument("--status", action="store_true", help="Print translation progress and exit.")
    return p.parse_args(argv)


def selected_jobs(args: argparse.Namespace, cfg: dict[str, Any], books: list[dict[str, Any]]) -> list[tuple[dict[str, Any], int]]:
    jobs: list[tuple[dict[str, Any], int]] = []
    if args.all:
        wanted = books
        if args.canon_only:
            wanted = [b for b in books if b["section"] != "Apocrypha"]
        for book in wanted:
            for n in book["chapter_numbers"]:
                jobs.append((book, n))
        return jobs
    if not args.book:
        raise ValueError("Pass --book (and optional --range), or --all, or --list-books / --status.")
    book = kit.resolve_book(args.book, books)
    chapters = kit.parse_range(args.range_, book["chapter_numbers"])
    for n in chapters:
        jobs.append((book, n))
    return jobs


def pending_jobs(
    jobs: list[tuple[dict[str, Any], int]], force: bool
) -> tuple[list[tuple[dict[str, Any], int]], int]:
    pending = []
    skipped = 0
    for book, n in jobs:
        path = kit.output_chapter_path(book, n)
        if path.is_file() and not force:
            skipped += 1
            continue
        pending.append((book, n))
    return pending, skipped


def format_money(value: float | None) -> str:
    if value is None:
        return "(no price table for this model; see https://docs.x.ai/developers/pricing )"
    if value < 0.01:
        return f"${value:.4f}"
    return f"${value:.2f}"


def print_book_list(books: list[dict[str, Any]]) -> None:
    current = None
    for book in books:
        if book["section"] != current:
            current = book["section"]
            print(f"\n{current}")
        print(
            f"  {book['folder']:<28} {book['english']:<24} "
            f"{book['german']:<20} {book['short']:<6} "
            f"{book['chapters']:>3} ch"
        )


def print_status(books: list[dict[str, Any]]) -> None:
    rows = kit.list_status(books)
    total_ch = sum(r["chapters"] for r in rows)
    total_done = sum(r["done"] for r in rows)
    current = None
    for row in rows:
        if row["section"] != current:
            current = row["section"]
            print(f"\n{current}")
        mark = "done" if row["done"] == row["chapters"] else f"{row['done']}/{row['chapters']}"
        print(f"  {row['folder']:<28} {mark}")
    print(f"\nTotal: {total_done}/{total_ch} chapters")


def mock_translation(source_text: str, book: dict[str, Any], chapter: int, model: str, register: str) -> str:
    lines = [
        f"# Luther 1545 English — {book['english']} {chapter}",
        f"# MOCK OUTPUT (not a real translation). Model would be: {model}",
        f"# Register: {register}",
        "",
    ]
    for line in source_text.splitlines():
        if not line.strip():
            continue
        if line.startswith("#"):
            continue
        if line.startswith("XREF:"):
            lines.append(line)
        elif line.startswith("NOTE:"):
            lines.append("NOTE: MOCK: " + line[5:].strip())
        else:
            lines.append(line + "  [MOCK: not yet translated]")
    return "\n".join(lines) + "\n"


def xai_chat(
    api_base: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    reasoning_effort: str | None,
    timeout: int,
    max_retries: int,
    backoff: float,
) -> dict[str, Any]:
    url = api_base.rstrip("/") + "/chat/completions"
    payload: dict[str, Any] = {
        "model": model,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    if reasoning_effort:
        payload["reasoning_effort"] = reasoning_effort

    body = json.dumps(payload).encode("utf-8")
    last_error: Exception | None = None
    for attempt in range(1, max_retries + 1):
        req = urllib.request.Request(
            url,
            data=body,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
                "User-Agent": "luther1545-translation-kit/1.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw)
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8", errors="replace")
            except Exception:
                pass
            last_error = RuntimeError(f"HTTP {exc.code} from {url}: {err_body[:800]}")
            # Retry rate limits and server errors. Do not retry 401/400.
            if exc.code in {408, 409, 429, 500, 502, 503, 504} and attempt < max_retries:
                wait = backoff * (2 ** (attempt - 1))
                print(f"  API error {exc.code}; retrying in {wait:.1f}s (attempt {attempt}/{max_retries})")
                time.sleep(wait)
                continue
            raise last_error from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt < max_retries:
                wait = backoff * (2 ** (attempt - 1))
                print(f"  Network error: {exc}; retrying in {wait:.1f}s (attempt {attempt}/{max_retries})")
                time.sleep(wait)
                continue
            raise RuntimeError(f"Failed to reach {url}: {exc}") from exc
    raise RuntimeError(f"Failed after {max_retries} tries: {last_error}")


def extract_text_and_usage(data: dict[str, Any]) -> tuple[str, dict[str, int]]:
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"Unexpected API response: {json.dumps(data)[:800]}") from exc
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("API returned an empty translation.")
    usage = data.get("usage") or {}
    prompt = int(usage.get("prompt_tokens") or usage.get("input_tokens") or 0)
    completion = int(usage.get("completion_tokens") or usage.get("output_tokens") or 0)
    cached = 0
    details = usage.get("prompt_tokens_details") or usage.get("input_tokens_details") or {}
    if isinstance(details, dict):
        cached = int(details.get("cached_tokens") or details.get("cached_prompt_tokens") or 0)
    cached = int(usage.get("cached_prompt_tokens") or usage.get("prompt_cache_hit_tokens") or cached or 0)
    return content.strip() + "\n", {
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "cached_tokens": cached,
        "total_tokens": int(usage.get("total_tokens") or (prompt + completion)),
    }


def append_usage(record: dict[str, Any]) -> None:
    kit.LOG_DIR.mkdir(parents=True, exist_ok=True)
    with USAGE_LOG.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def write_output(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def estimate_jobs(
    pending: list[tuple[dict[str, Any], int]],
    cfg: dict[str, Any],
    model: str,
    register: str,
    include_notes: bool,
) -> dict[str, Any]:
    system_prompt = kit.build_system_prompt(register)
    prefix_tokens = kit.estimate_tokens(system_prompt)
    chapter_input = 0
    chapter_output = 0
    details = []
    for book, n in pending:
        src = kit.chapter_body_for_translation(
            kit.source_chapter_path(book, n).read_text(encoding="utf-8"),
            include_notes,
        )
        in_tok = kit.estimate_tokens(src)
        # English output is usually similar in length to the German chapter
        # plus a short header; notes are included when requested.
        out_tok = max(32, int(in_tok * 1.05))
        chapter_input += in_tok
        chapter_output += out_tok
        details.append((book["folder"], n, in_tok, out_tok))

    n = len(pending)
    # Uncached: every request pays for the full system prompt.
    uncached_input = prefix_tokens * n + chapter_input
    uncached_cost = kit.estimate_cost_usd(cfg, model, uncached_input, chapter_output, cached_tokens=0)
    # Cached prefix: first request pays full prefix; later requests treat the
    # prefix as cached input. Chapter text is still uncached. This is an
    # optimistic assumption — cache hits are not guaranteed.
    if n == 0:
        cached_cost = 0.0
    else:
        first_in = prefix_tokens + (details[0][2] if details else 0)
        rest_chapter = chapter_input - (details[0][2] if details else 0)
        rest_prefix_cached = prefix_tokens * max(0, n - 1)
        # Cost is computed per request and summed, because long-context
        # pricing is per request, not on a grand total.
        cached_cost_acc = kit.estimate_cost_usd(cfg, model, first_in, details[0][3] if details else 0, cached_tokens=0) or 0.0
        for folder, ch, in_tok, out_tok in details[1:]:
            cached_cost_acc += kit.estimate_cost_usd(
                cfg, model, prefix_tokens + in_tok, out_tok, cached_tokens=prefix_tokens
            ) or 0.0
        cached_cost = cached_cost_acc

    return {
        "chapters": n,
        "prefix_tokens": prefix_tokens,
        "chapter_input_tokens": chapter_input,
        "output_tokens": chapter_output,
        "uncached_input_tokens": uncached_input,
        "uncached_cost": uncached_cost,
        "cached_prefix_cost": cached_cost,
        "details": details,
    }


def user_prompt_for(book: dict[str, Any], chapter: int, source_text: str) -> str:
    return (
        f"Translate the following chapter of Luther's 1545 German Bible "
        f"({book['english']} / {book['german']} {chapter}) according to the "
        f"system instruction and the glossary.\n\n"
        f"{source_text.rstrip()}\n"
    )


def main(argv: list[str] | None = None) -> int:
    kit.configure_stdio()
    args = parse_args(argv)
    cfg = kit.load_config()
    books = kit.load_books()

    if args.list_books:
        print_book_list(books)
        return 0
    if args.status:
        print_status(books)
        return 0

    try:
        jobs = selected_jobs(args, cfg, books)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2

    model = args.model or cfg.get("model") or "grok-4.3"
    register = args.register or cfg.get("register") or "modern"
    reasoning = args.reasoning_effort if args.reasoning_effort is not None else cfg.get("reasoning_effort")
    if reasoning == "":
        reasoning = None
    include_notes = True
    if args.verses_only:
        include_notes = False
    elif args.include_notes is True:
        include_notes = True
    else:
        include_notes = bool(cfg.get("include_notes", True))
    api_base = args.api_base or cfg.get("api_base") or "https://api.x.ai/v1"
    timeout = int(cfg.get("timeout_seconds") or 600)
    max_retries = int(cfg.get("max_retries") or 5)
    backoff = float(cfg.get("retry_backoff_seconds") or 2)
    sleep_s = args.sleep if args.sleep is not None else float(cfg.get("sleep_between_requests") or 0)
    temperature = float(cfg.get("temperature") or 0)

    pending, skipped = pending_jobs(jobs, force=args.force)
    print(f"Selected {len(jobs)} chapter(s); {skipped} already done; {len(pending)} to translate.")
    print(f"Model: {model}    Register: {register}    Notes: {'yes' if include_notes else 'verses only'}")
    if reasoning:
        print(f"Reasoning effort: {reasoning}")

    if not pending:
        print("Nothing to do. Use --force to overwrite existing output.")
        return 0

    estimate = estimate_jobs(pending, cfg, model, register, include_notes)
    print(
        f"Estimated tokens (rough): system prefix ~{estimate['prefix_tokens']:,} each request; "
        f"chapter input ~{estimate['chapter_input_tokens']:,}; "
        f"output ~{estimate['output_tokens']:,}."
    )
    print(
        f"Estimated API cost for this run, based on {cfg.get('pricing_source')} "
        f"(as of {cfg.get('pricing_as_of')}):"
    )
    print(f"  If the system prompt is not cached: {format_money(estimate['uncached_cost'])}")
    print(f"  If the system prompt is cached after the first chapter: {format_money(estimate['cached_prefix_cost'])}")
    print("  These are estimates only. Reasoning tokens, retries, and actual tokenization will change the bill.")
    if not kit.pricing_for(cfg, model):
        print(f"  No built-in price table for {model}. Check https://docs.x.ai/developers/pricing")

    if args.dry_run:
        print("Dry run: no files written, no API calls made.")
        # Show a few examples of what would be sent.
        book, n = pending[0]
        src_path = kit.source_chapter_path(book, n)
        print(f"First chapter that would be sent: {src_path.relative_to(kit.ROOT)}")
        print(f"Output would be written to: {kit.output_chapter_path(book, n).relative_to(kit.ROOT)}")
        return 0

    if args.mock:
        for book, n in pending:
            source_text = kit.chapter_body_for_translation(
                kit.source_chapter_path(book, n).read_text(encoding="utf-8"),
                include_notes,
            )
            out = mock_translation(source_text, book, n, model, register)
            dest = kit.output_chapter_path(book, n)
            write_output(dest, out)
            print(f"MOCK wrote {dest.relative_to(kit.ROOT)}")
        print("Mock run finished. These files are placeholders, not translations.")
        return 0

    api_key = os.environ.get("XAI_API_KEY") or os.environ.get("X_AI_API_KEY")
    if not api_key:
        print(
            "No API key found. Set the XAI_API_KEY environment variable, "
            "or use --dry-run / --mock. See README.txt.",
            file=sys.stderr,
        )
        return 2

    system_prompt = kit.build_system_prompt(register)
    totals = {"prompt_tokens": 0, "completion_tokens": 0, "cached_tokens": 0, "cost": 0.0}
    failures: list[str] = []

    for index, (book, n) in enumerate(pending, start=1):
        src_path = kit.source_chapter_path(book, n)
        dest = kit.output_chapter_path(book, n)
        source_text = kit.chapter_body_for_translation(
            src_path.read_text(encoding="utf-8"), include_notes
        )
        user_prompt = user_prompt_for(book, n, source_text)
        print(f"[{index}/{len(pending)}] {book['folder']} chapter {n} ...")
        started = time.time()
        try:
            data = xai_chat(
                api_base=api_base,
                api_key=api_key,
                model=model,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
                reasoning_effort=reasoning,
                timeout=timeout,
                max_retries=max_retries,
                backoff=backoff,
            )
            text, usage = extract_text_and_usage(data)
        except Exception as exc:
            print(f"  FAILED: {exc}")
            failures.append(f"{book['folder']} ch{n:03d}: {exc}")
            continue

        # Guard: do not save an obviously truncated one-line failure as a finished chapter
        # if the model returned an apology instead of verses. Still write it, but warn.
        if ":" not in text.splitlines()[0] and not any(
            line[:8].replace(" ", "").count(":") >= 1 or (len(line) > 2 and line[0].isdigit())
            for line in text.splitlines()[:8]
        ):
            print("  Warning: the response does not look like verse lines. Saved anyway; review it.")

        header = (
            f"# Luther 1545 English — {book['english']} {n}\n"
            f"# Model: {model}\n"
            f"# Register: {register}\n"
            f"# Translated: {datetime.now().astimezone().isoformat(timespec='seconds')}\n"
        )
        # If the model already wrote a header, keep the model's chapter body
        # and put our metadata on top only if it did not include these fields.
        body = text
        if not body.lstrip().startswith("#"):
            body = header + "\n" + body
        write_output(dest, body if body.endswith("\n") else body + "\n")

        cost = kit.estimate_cost_usd(
            cfg, model, usage["prompt_tokens"], usage["completion_tokens"], usage["cached_tokens"]
        )
        totals["prompt_tokens"] += usage["prompt_tokens"]
        totals["completion_tokens"] += usage["completion_tokens"]
        totals["cached_tokens"] += usage["cached_tokens"]
        if cost is not None:
            totals["cost"] += cost
        elapsed = time.time() - started
        cost_s = format_money(cost) if cost is not None else "n/a"
        print(
            f"  saved {dest.relative_to(kit.ROOT)}  "
            f"tokens in={usage['prompt_tokens']} out={usage['completion_tokens']} "
            f"cached={usage['cached_tokens']}  cost~{cost_s}  {elapsed:.1f}s"
        )
        append_usage(
            {
                "ts": datetime.now(timezone.utc).isoformat(),
                "book": book["folder"],
                "chapter": n,
                "model": model,
                "register": register,
                "prompt_tokens": usage["prompt_tokens"],
                "completion_tokens": usage["completion_tokens"],
                "cached_tokens": usage["cached_tokens"],
                "cost_usd_estimate": cost,
                "seconds": round(elapsed, 2),
                "output": str(dest.relative_to(kit.ROOT)).replace("\\", "/"),
            }
        )
        if sleep_s and index < len(pending):
            time.sleep(sleep_s)

    print(
        f"Done. Tokens this run: in={totals['prompt_tokens']:,} "
        f"out={totals['completion_tokens']:,} cached={totals['cached_tokens']:,}  "
        f"cost~{format_money(totals['cost'] if totals['cost'] else None)}"
    )
    print(f"Usage log: {USAGE_LOG.relative_to(kit.ROOT)}")
    if failures:
        print(f"{len(failures)} chapter(s) failed:")
        for item in failures:
            print(f"  {item}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
