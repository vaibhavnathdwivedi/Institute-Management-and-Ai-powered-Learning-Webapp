import os
import json
import time
import hashlib
import re
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.contrib.auth.decorators import login_required
from django.utils.html import escape
from django.core.cache import cache
import requests

API_KEY = os.environ.get("GEMINI_API_KEY", "")

# Inbuilt system prompt (short and focused)
SYSTEM_PROMPT = (
    "You are Learnify, a math and science tutor for school students. "
    "Answer only the question, in 4–7 clear numbered steps, with concise explanations."
)

# Simple helper: throttling (e.g., 1 request / 3 seconds per user)
def _throttle(user_id: int, window_seconds: int = 3) -> bool:
    # Use email as identifier since CustomUser uses email as primary key
    key = f"learnify_throttle_{user_id}"
    if cache.get(key):
        return True
    cache.set(key, 1, timeout=window_seconds)
    return False

def _format_steps(text: str) -> str:
    """
    Formats multi-line text into <ol><li>...</li></ol> if it looks like steps.
    Processes Markdown formatting and LaTeX math.
    Falls back to simple paragraphs if not.
    """
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return "<p>(No content)</p>"

    # Process Markdown formatting in each line
    def process_markdown_line(line: str) -> str:
        # Handle **bold** text
        line = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', line)

        # Handle *italic* text
        line = re.sub(r'\*(.*?)\*', r'<em>\1</em>', line)

        # Handle LaTeX math $...$
        line = re.sub(r'\$([^$]+)\$', r'<span class="math">$\1$</span>', line)

        # Handle inline code `...`
        line = re.sub(r'`([^`]+)`', r'<code>\1</code>', line)

        return line

    # Heuristic: if multiple lines, treat them as steps
    if len(lines) > 1:
        items = ""
        for i, line in enumerate(lines, 1):
            # Check if line starts with a number (like "1.", "2.", etc.)
            if re.match(r'^\d+\.', line):
                # Remove the number prefix and process the rest
                clean_line = re.sub(r'^\d+\.\s*', '', line)
                processed_line = process_markdown_line(clean_line)
                items += f"<li>{processed_line}</li>"
            else:
                processed_line = process_markdown_line(line)
                items += f"<li>{processed_line}</li>"

        return f"<ol>{items}</ol>"
    # Single line fallback
    processed_line = process_markdown_line(lines[0])
    return f"<p>{processed_line}</p>"

def _call_gemini(user_message: str) -> str:
    if not API_KEY:
        return "Error: Gemini API key is not configured on the server."

    # Use Gemini 2.5 Flash (latest). If it fails, error is surfaced.
    models_to_try = [
        "gemini-2.5-flash",
    ]

    for model in models_to_try:
        GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"text": f"{SYSTEM_PROMPT}\n\nQuestion/Problem:\n{user_message}\n\nExplain in steps."}
                    ],
                }
            ]
        }

        try:
            print(f"DEBUG: Trying model {model}...")
            r = requests.post(
                GEMINI_URL,
                params={"key": API_KEY},
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=30,
            )
            print(f"DEBUG: {model} response status: {r.status_code}")

            if r.status_code == 200:
                data = r.json()
                reply = (
                    data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text", "")
                )
                if reply:
                    print(f"DEBUG: Successfully got response from {model}")
                    return reply
                else:
                    print(f"DEBUG: {model} returned empty response")
                    continue
            elif r.status_code == 429:
                print(f"DEBUG: {model} quota exceeded")
                continue
            elif r.status_code == 404:
                print(f"DEBUG: {model} not found")
                continue
            else:
                print(f"DEBUG: {model} error: {r.status_code}")
                continue

        except requests.exceptions.RequestException as e:
            print(f"DEBUG: {model} network error: {e}")
            continue
        except Exception as e:
            print(f"DEBUG: {model} error: {e}")
            continue

    # If all models failed
    return "Sorry, the AI service is currently at capacity. Please try again in a few minutes, or contact your teacher for assistance."

@require_POST
@login_required
@ensure_csrf_cookie
def learnify_chat(request):
    """
    JSON API: accepts {"message": "..."} and returns {"reply_html": "..."}.
    Only authenticated users can use it.
    """
    if _throttle(request.user.email, window_seconds=3):
        return JsonResponse({"error": "You are sending messages too fast. Please wait a moment."}, status=429)

    try:
        data = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON."}, status=400)

    user_message = (data.get("message") or "").strip()
    if not user_message:
        return JsonResponse({"error": "Message cannot be empty."}, status=400)

    # Optionally gate by role (students only). Comment out if teachers also need it.
    # if not request.user.groups.filter(name="Student").exists():
    #     return JsonResponse({"error": "Only students can use Learnify Assistant."}, status=403)

    raw_reply = _call_gemini(user_message)
    reply_html = _format_steps(raw_reply)

    return JsonResponse({"reply_html": reply_html})
