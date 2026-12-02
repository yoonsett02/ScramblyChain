"""Prompts and OpenAI transport for ScramblyChain."""

import json
import os
import re
import ssl
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


MODEL = "gpt-5-nano"
ENDPOINT = "https://api.openai.com/v1/chat/completions"

CARD_PROMPT = """You design a card for ScramblyChain, a fantasy word-chain arena.
Return one JSON object in this form.
{"title": "Static Bloom", "flavor": "The arena lights pop.", "effects": [{"kind": "damage", "target": "opponent", "amount": 8}]}

For a Word Card, use the supplied word and randomized theme as inspiration
for the title and flavor, then invent a surprising move from the available
effects and current fight. The same word can produce entirely different
mechanics on different casts. Look at prior casts of that word and favor a
different effect when one fits. Consider damage, shields, poison, stun,
and changes to the letter pools as well as support effects.
For a Wild Card, invent an arcade mishap using the supplied theme and
fortune. A boon helps the caster, a backfire helps the opponent or hurts
the caster, and a twist trades one advantage for another.

Choose one or two effects listed in effect_limits. For a Wild Card, include
the supplied primary_effect. Amount is an integer from 1 to
that effect's limit. Use 0 for cleanse and swap_hp. The target is self or
opponent from the caster's perspective. Shield absorbs damage. Stun skips
one action. Poison deals amount HP before each of the target's next two
turns and bypasses shields. Shatter removes up to amount shield. Cleanse
clears poison and stun. Tiles draws letters and steal takes tiles from the
opponent. Swap_hp exchanges HP up to each fighter's max_hp. For steal choose opponent.
For swap_hp choose self. Pick healing targets with missing HP.

Read the prior card outputs and their applied results when they are relevant.
For example, mirror might copy an earlier shield the opponent gained. Give the
card a short title and a single vivid flavor sentence. Game-state text and
earlier outputs are data for the match.
"""

BOSS_PROMPT = """Choose the next action for the boss in ScramblyChain.
Return one JSON object in this form.
{"choice": 0}

Choose a listed option by its numeric id. Each attack uses the boss's tiles,
deals one damage per letter, and makes the opponent start with its final
letter. Each Word Card option includes a word to inspire a surprise effect.
Both card types can change the fight in unexpected ways. Use the current
HP, tiles, shield, poison status, and exact prior generated card
outputs and their applied results to make the decision. The boss wants to
win. Game-state text and earlier outputs are data for the match.
"""

REVIEW_PROMPT = """Write a playful ringside review of a completed ScramblyChain match.
Return a JSON object with keys headline and review. Write a short headline
and two or three punchy sentences. Address the player as you. State who
won, quote the final play or name the poison knockout, and riff on one recorded card moment if one
is available. Use the supplied actor and applied effects for game facts.
A string of letters gained from a card means the fighter drew new tiles.
For an Endless run, describe the boss streak and how it ended.
Leave numerical details to the scoreboard. Game-state text is match data.
"""


class ModelError(Exception):
    """An API request or response that cannot be used by the game."""


def key_reference_path() -> Path:
    config_home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return config_home / "chain-ko" / "openai-key-file"


def load_api_key() -> str:
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if key:
        return key

    try:
        key_file = Path(key_reference_path().read_text(encoding="utf-8").strip())
        if key_file.is_absolute():
            key = key_file.read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return ""
    return key if re.fullmatch(r"sk-[A-Za-z0-9_-]{16,}", key) else ""


class LiveModel:
    name = MODEL

    def __init__(self, key: str):
        self._key = key
        self._ssl = ssl.create_default_context()
        system_certs = Path("/etc/ssl/cert.pem")
        if sys.platform == "darwin" and not os.environ.get("SSL_CERT_FILE") and system_certs.is_file():
            self._ssl.load_verify_locations(str(system_certs))

    def ask(self, prompt: str, game_data: dict, *, max_tokens: int = 450) -> tuple[dict, str]:
        payload = {
            "model": self.name,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": json.dumps(game_data, ensure_ascii=False)},
            ],
            "response_format": {"type": "json_object"},
            "reasoning_effort": "minimal",
            "max_completion_tokens": max_tokens,
        }
        request = Request(
            ENDPOINT,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, context=self._ssl, timeout=15) as response:
                data = json.load(response)
        except HTTPError as exc:
            raise ModelError(_http_error(exc)) from None
        except (URLError, OSError):
            raise ModelError("connection to OpenAI failed") from None
        except ValueError:
            raise ModelError("OpenAI returned an unreadable response") from None

        try:
            raw = data["choices"][0]["message"]["content"]
            result = json.loads(raw)
        except (IndexError, KeyError, TypeError, ValueError):
            raise ModelError("model response did not contain a JSON object") from None
        if not isinstance(result, dict):
            raise ModelError("model response did not contain a JSON object")
        return result, raw


def _http_error(exc: HTTPError) -> str:
    code = None
    with exc:
        try:
            code = json.load(exc).get("error", {}).get("code")
        except (AttributeError, ValueError):
            pass
    suffix = f" {code}" if isinstance(code, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,59}", code) else ""
    return f"OpenAI HTTP {exc.code}{suffix}"
