"""Flask web application for the CodeAlpha Language Translation Tool."""

from __future__ import annotations

import json
import os
import ssl
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

MAX_TEXT_LENGTH = 5000
REQUEST_TIMEOUT = 15

# Supported languages: (code, display_name)
LANGUAGES: list[tuple[str, str]] = [
    ("af", "Afrikaans"),
    ("sq", "Albanian"),
    ("am", "Amharic"),
    ("ar", "Arabic"),
    ("hy", "Armenian"),
    ("az", "Azerbaijani"),
    ("eu", "Basque"),
    ("be", "Belarusian"),
    ("bn", "Bengali"),
    ("bs", "Bosnian"),
    ("bg", "Bulgarian"),
    ("ca", "Catalan"),
    ("ceb", "Cebuano"),
    ("zh-CN", "Chinese (Simplified)"),
    ("zh-TW", "Chinese (Traditional)"),
    ("hr", "Croatian"),
    ("cs", "Czech"),
    ("da", "Danish"),
    ("nl", "Dutch"),
    ("en", "English"),
    ("eo", "Esperanto"),
    ("et", "Estonian"),
    ("tl", "Filipino (Tagalog)"),
    ("fi", "Finnish"),
    ("fr", "French"),
    ("gl", "Galician"),
    ("ka", "Georgian"),
    ("de", "German"),
    ("el", "Greek"),
    ("gu", "Gujarati"),
    ("ht", "Haitian Creole"),
    ("ha", "Hausa"),
    ("he", "Hebrew"),
    ("hi", "Hindi"),
    ("hu", "Hungarian"),
    ("is", "Icelandic"),
    ("id", "Indonesian"),
    ("ga", "Irish"),
    ("it", "Italian"),
    ("ja", "Japanese"),
    ("kn", "Kannada"),
    ("kk", "Kazakh"),
    ("km", "Khmer"),
    ("ko", "Korean"),
    ("ky", "Kyrgyz"),
    ("lo", "Lao"),
    ("la", "Latin"),
    ("lv", "Latvian"),
    ("lt", "Lithuanian"),
    ("mk", "Macedonian"),
    ("ms", "Malay"),
    ("ml", "Malayalam"),
    ("mt", "Maltese"),
    ("mi", "Maori"),
    ("mr", "Marathi"),
    ("mn", "Mongolian"),
    ("my", "Myanmar (Burmese)"),
    ("ne", "Nepali"),
    ("no", "Norwegian"),
    ("or", "Odia (Oriya)"),
    ("ps", "Pashto"),
    ("fa", "Persian"),
    ("pl", "Polish"),
    ("pt", "Portuguese"),
    ("pa", "Punjabi"),
    ("ro", "Romanian"),
    ("ru", "Russian"),
    ("sr", "Serbian"),
    ("si", "Sinhala"),
    ("sk", "Slovak"),
    ("sl", "Slovenian"),
    ("so", "Somali"),
    ("es", "Spanish"),
    ("sw", "Swahili"),
    ("sv", "Swedish"),
    ("ta", "Tamil"),
    ("te", "Telugu"),
    ("th", "Thai"),
    ("tr", "Turkish"),
    ("uk", "Ukrainian"),
    ("ur", "Urdu"),
    ("uz", "Uzbek"),
    ("vi", "Vietnamese"),
    ("cy", "Welsh"),
    ("xh", "Xhosa"),
    ("yi", "Yiddish"),
    ("yo", "Yoruba"),
    ("zu", "Zulu"),
]

VALID_TARGET_CODES = {code for code, _ in LANGUAGES}
LANGUAGE_NAMES = dict(LANGUAGES)


SSL_CONTEXT = ssl.create_default_context()


def _fetch_json(url: str, params: dict[str, str]) -> Any:
    """Perform an HTTPS GET request using the OS certificate store and parse JSON."""
    full_url = f"{url}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(
        full_url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            )
        },
    )
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT, context=SSL_CONTEXT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _translate_with_google(text: str, source_lang: str, target_lang: str) -> dict[str, Any]:
    """Translate text using Google Translate's primary public endpoint."""
    payload = _fetch_json(
        "https://translate.googleapis.com/translate_a/single",
        {
            "client": "gtx",
            "sl": source_lang,
            "tl": target_lang,
            "dt": "t",
            "q": text,
        },
    )

    if not isinstance(payload, list) or not payload or not payload[0]:
        raise ValueError("Unexpected response format from Google Translate")

    translated_parts = [segment[0] for segment in payload[0] if segment and segment[0]]
    translated_text = "".join(translated_parts).strip()
    if not translated_text:
        raise ValueError("Empty translation returned from Google Translate")

    detected_code = payload[2] if len(payload) > 2 and isinstance(payload[2], str) else source_lang
    return {
        "translated_text": translated_text,
        "detected_language": detected_code,
        "detected_language_name": LANGUAGE_NAMES.get(detected_code, detected_code),
        "provider": "Google Translate",
    }


def _translate_with_google_mirror(text: str, source_lang: str, target_lang: str) -> dict[str, Any]:
    """Secondary Google Translate endpoint fallback."""
    payload = _fetch_json(
        "https://clients5.google.com/translate_a/t",
        {
            "client": "dict-chrome-ex",
            "sl": source_lang,
            "tl": target_lang,
            "q": text,
        },
    )

    if not isinstance(payload, list) or not payload:
        raise ValueError("Unexpected response format from Google Translate mirror")

    first = payload[0]
    if isinstance(first, list):
        translated_text = str(first[0]).strip() if first else ""
        detected_code = str(first[1]).strip() if len(first) > 1 and first[1] else source_lang
    elif isinstance(first, str):
        translated_text = first.strip()
        detected_code = source_lang
    else:
        raise ValueError("Unexpected item format from Google Translate mirror")

    if not translated_text:
        raise ValueError("Empty translation returned from Google Translate mirror")

    return {
        "translated_text": translated_text,
        "detected_language": detected_code,
        "detected_language_name": LANGUAGE_NAMES.get(detected_code, detected_code),
        "provider": "Google Translate",
    }


def _translate_with_mymemory(text: str, source_lang: str, target_lang: str) -> dict[str, Any]:
    """Final fallback translation using the MyMemory public API."""
    effective_source = "en" if source_lang == "auto" else source_lang
    payload = _fetch_json(
        "https://api.mymemory.translated.net/get",
        {"q": text, "langpair": f"{effective_source}|{target_lang}"},
    )

    if payload.get("responseStatus") != 200:
        raise ValueError(payload.get("responseDetails") or "MyMemory translation failed")

    translated_text = (payload.get("responseData") or {}).get("translatedText", "").strip()
    if effective_source != target_lang and translated_text.lower() == text.strip().lower():
        for match in payload.get("matches") or []:
            candidate = str(match.get("translation", "")).strip()
            if candidate and candidate.lower() != text.strip().lower():
                translated_text = candidate
                break

    if not translated_text:
        raise ValueError("Empty translation returned from MyMemory")
    if effective_source != target_lang and translated_text.lower() == text.strip().lower():
        raise ValueError("MyMemory returned untranslated source text")

    return {
        "translated_text": translated_text,
        "detected_language": effective_source,
        "detected_language_name": LANGUAGE_NAMES.get(effective_source, effective_source),
        "provider": "MyMemory",
    }


def translate_text(text: str, source_lang: str, target_lang: str) -> dict[str, Any]:
    """Translate text across Google endpoints with MyMemory fallback."""
    errors: list[str] = []
    for translator in (_translate_with_google, _translate_with_google_mirror, _translate_with_mymemory):
        try:
            return translator(text, source_lang, target_lang)
        except (urllib.error.URLError, ValueError, KeyError, IndexError, TimeoutError) as err:
            errors.append(str(err))

    raise RuntimeError(f"Translation services unavailable ({'; '.join(errors)})")


@app.route("/")
def index():
    """Render the main translation UI."""
    return render_template("index.html", languages=LANGUAGES, max_length=MAX_TEXT_LENGTH)


@app.route("/api/languages")
def get_languages():
    """Return the list of supported languages."""
    return jsonify([{"code": code, "name": name} for code, name in LANGUAGES])


@app.route("/api/translate", methods=["POST"])
def api_translate():
    """Translate submitted text between source and target languages."""
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()
    source_lang = str(data.get("source_lang", "auto")).strip() or "auto"
    target_lang = str(data.get("target_lang", "")).strip()

    if not text:
        return jsonify({"error": "Please enter some text to translate."}), 400
    if len(text) > MAX_TEXT_LENGTH:
        return jsonify({"error": f"Text must be {MAX_TEXT_LENGTH} characters or fewer."}), 400
    if target_lang not in VALID_TARGET_CODES:
        return jsonify({"error": "Please select a valid target language."}), 400
    if source_lang != "auto" and source_lang not in VALID_TARGET_CODES:
        return jsonify({"error": "Please select a valid source language."}), 400
    if source_lang == target_lang:
        return jsonify(
            {
                "translated_text": text,
                "detected_language": source_lang,
                "detected_language_name": LANGUAGE_NAMES.get(source_lang, source_lang),
                "provider": "Direct (same language)",
            }
        )

    try:
        result = translate_text(text, source_lang, target_lang)
        return jsonify(result)
    except RuntimeError as err:
        return jsonify({"error": str(err)}), 502


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=True)
