"""Summarize a pull request diff with Google Gemini and post a GitHub comment.

Environment variables:
  GEMINI_API_KEY   — required to call Gemini (set as GitHub Actions secret).
  GEMINI_MODEL     — optional, default: gemini-2.0-flash
  GITHUB_EVENT_PATH, GITHUB_REPOSITORY, GITHUB_TOKEN — provided in Actions.
  PR_DIFF_FILE     — path to diff text (default: pr.diff)

If GEMINI_API_KEY is unset, the script exits successfully without posting.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request


def _gemini_generate(api_key: str, model: str, user_text: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": user_text}],
            }
        ],
        "generationConfig": {
            "maxOutputTokens": 2048,
            "temperature": 0.3,
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "x-goog-api-key": api_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"No candidates in Gemini response: {data!r:.2000}")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    if not parts or "text" not in parts[0]:
        raise RuntimeError(f"Unexpected Gemini shape: {data!r:.2000}")
    return parts[0]["text"].strip()


def main() -> None:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("GEMINI_API_KEY not set; skipping AI summary.")
        return

    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if not event_path:
        print("No GITHUB_EVENT_PATH; skipping.")
        return

    with open(event_path, encoding="utf-8") as f:
        event = json.load(f)
    pr = event.get("pull_request") or {}
    pr_number = pr.get("number")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    token = (os.environ.get("GITHUB_TOKEN") or "").strip()

    diff_path = os.environ.get("PR_DIFF_FILE", "pr.diff")
    try:
        with open(diff_path, encoding="utf-8", errors="replace") as f:
            diff = f.read()[:120000]
    except OSError:
        diff = ""
    if not diff.strip():
        diff = "(empty diff — possibly merge or no file changes)"

    model = (os.environ.get("GEMINI_MODEL") or "gemini-2.0-flash").strip()
    system_preamble = (
        "You are a concise senior engineer. Summarize the pull request diff in 5–10 bullet points "
        "for teammates. Focus on user-visible behavior, risks, and follow-ups. Use clear English.\n\n"
    )
    user_block = f"Repository: {repo}\n\nDiff:\n{diff}"
    text = _gemini_generate(api_key, model, system_preamble + user_block)
    comment = "## AI summary of changes\n\n" + text

    if pr_number and token and repo:
        url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
        cr = urllib.request.Request(
            url,
            data=json.dumps({"body": comment}).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            method="POST",
        )
        with urllib.request.urlopen(cr, timeout=60) as r2:
            print("Posted comment:", r2.status)
    else:
        print("Would post comment (missing token/repo/pr):\n", comment[:500])


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace")
        print("HTTP error:", e.code, err[:2000], file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print("Error:", e, file=sys.stderr)
        sys.exit(1)
