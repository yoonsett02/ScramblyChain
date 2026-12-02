"""Serve the ScramblyChain arena and its shared Python game logic on loopback."""

import argparse
import json
import random
import secrets
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

from chain_ko import (
    GAME_MODES, START_WORD, EndlessRun, InvalidMove, Match, begin_turn, boss_turn, fighter_state,
    load_dictionary, match_summary, next_endless_boss, player_action, player_hint, ringside_review,
    save_run, start_fighters,
)
from chain_ko_model import LiveModel, load_api_key


ROOT = Path(__file__).resolve().parent
ASSETS = {
    "/": ("index.html", "text/html"),
    "/arena.css": ("arena.css", "text/css"),
    "/arena.js": ("arena.js", "text/javascript"),
}


class BrowserMatch:
    def __init__(self, rng, model, words, output, game_mode="classic"):
        self.match = Match(rng, model, quiet=True, endless=EndlessRun() if game_mode == "endless" else None)
        self.player, self.boss = start_fighters(self.match)
        self.words = words
        self.output = output
        self.chain = START_WORD
        self.best_word = ""
        self.phase = "roll"
        self.revision = 0
        self.last_roll = None
        self.exchange: list[dict] = []
        self.summary = None
        self.review = None
        self.directory = None
        self.save_error = False
        self.lock = Lock()

    def advance(self, action: str, word: str) -> None:
        if self.phase == "roll" and action == "roll":
            self.exchange = []
            can_act, self.last_roll = begin_turn(
                self.player, self.chain[-1], self.match, self.capture_frame,
            )
            self.phase = "act"
            if not can_act:
                self.after_player_move()
        elif self.phase == "act" and action != "roll":
            self.chain = player_action(
                action, word.strip().lower(), self.chain,
                self.player, self.boss, self.words, self.match,
            )
            if action == "attack" and len(self.chain) > len(self.best_word):
                self.best_word = self.chain
            self.exchange = []
            self.after_player_move()
        elif self.phase == "boss" and action == "boss":
            self.exchange = []
            self.chain = boss_turn(self.chain, self.player, self.boss, self.match, self.capture_frame)
            self.capture_frame()
            self.match.score_boss(self.boss)
            self.end_turn()
        elif self.phase == "next_boss" and action == "next_boss":
            self.exchange = []
            self.boss = next_endless_boss(self.player, self.match)
            self.last_roll = None
            self.phase = "roll"
        elif self.phase == "recap" and action == "recap":
            self.exchange = []
            self.finish_match()
        else:
            messages = {
                "roll": "Roll the die first.",
                "act": "Play a word, a card, or pass.",
                "boss": "The boss is up next.",
                "next_boss": "Start the next boss fight.",
                "recap": "The match is ready for its recap.",
                "finished": "Start a new match.",
            }
            raise InvalidMove(messages[self.phase])
        self.revision += 1

    def after_player_move(self) -> None:
        self.capture_frame()
        self.match.score_boss(self.boss)
        if self.player.hp and self.boss.hp:
            self.phase = "boss"
        else:
            self.end_turn()

    def end_turn(self) -> None:
        self.match.round_number += 1
        if self.player.hp and self.boss.hp:
            self.phase = "roll"
            return
        if self.player.hp and self.match.endless:
            self.phase = "next_boss"
            return
        self.phase = "recap"
        self.summary = match_summary(self.match, self.player, self.boss, self.chain, self.best_word)

    def finish_match(self) -> None:
        self.review = ringside_review(self.summary, self.match)
        try:
            self.directory = save_run(self.output, self.summary, self.review, self.match)
        except OSError:
            self.save_error = True
        self.phase = "finished"

    def capture_frame(self) -> None:
        event = {key: value for key, value in self.match.history[-1].items() if key != "model_output"}
        if self.exchange and self.exchange[-1]["event"] == event:
            return
        self.exchange.append({
            "event": event,
            "player": fighter_state(self.player),
            "boss": fighter_state(self.boss),
        })

    def state(self, match_id: str) -> dict:
        events = [
            event for event in self.match.history
            if event["event"] in ("attack", "card", "pass", "stunned", "fallback", "poison_tick", "boss_defeated")
            or (event["event"] == "roll" and event["actor"] == "Boss")
        ]
        return {
            "id": match_id,
            "revision": self.revision,
            "phase": self.phase,
            "round": self.match.round_number - int(self.phase in ("next_boss", "recap", "finished")),
            "chain": self.chain,
            "player": fighter_state(self.player),
            "boss": fighter_state(self.boss),
            "last_roll": self.last_roll,
            "hints_left": self.match.hints_left,
            "exchange": self.exchange,
            "mode": self.match.model.name if self.match.model else "offline",
            "endless": self.match.endless.state() if self.match.endless else None,
            "events": [
                {key: value for key, value in event.items() if key != "model_output"}
                for event in events[-10:]
            ],
            "result": self.summary and self.summary["outcome"],
            "review": self.review and {
                key: self.review[key] for key in ("headline", "review", "source")
            },
            "saved": self.directory is not None,
            "save_error": self.save_error,
        }


class ArenaServer(ThreadingHTTPServer):
    def __init__(self, port, model, seed, output):
        super().__init__(("127.0.0.1", port), ArenaHandler)
        self.matches = {}
        self.words = load_dictionary()
        self.model = model
        self.seed = seed
        self.output = output
        self.hosts = {f"127.0.0.1:{self.server_port}", f"localhost:{self.server_port}"}


class ArenaHandler(BaseHTTPRequestHandler):
    server: ArenaServer

    def log_message(self, *args) -> None:
        pass

    def local_request(self) -> bool:
        host = self.headers.get("Host")
        origin = self.headers.get("Origin")
        if host in self.server.hosts and origin in (None, f"http://{host}"):
            return True
        self.json_response({"error": "Open the arena from its local URL."}, HTTPStatus.FORBIDDEN)
        return False

    def send_body(self, body: bytes, media_type: str, status=HTTPStatus.OK, filename=None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", f"{media_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def json_response(self, data: dict, status=HTTPStatus.OK) -> None:
        self.send_body(json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json", status)

    def do_GET(self) -> None:
        if not self.local_request():
            return
        path = urlsplit(self.path).path
        if path in ASSETS:
            filename, media_type = ASSETS[path]
            self.send_body((ROOT / "web" / filename).read_bytes(), media_type)
            return
        parts = path.split("/")
        if len(parts) in (4, 5) and parts[:3] == ["", "api", "match"]:
            game = self.server.matches.get(parts[3])
            if game:
                with game.lock:
                    if len(parts) == 4:
                        self.json_response(game.state(parts[3]))
                        return
                    name = parts[4]
                    if game.directory and name in ("run.json", "review.txt"):
                        file = game.directory / name
                        if file.is_file():
                            media_type = "application/json" if name == "run.json" else "text/plain"
                            self.send_body(file.read_bytes(), media_type, filename=name)
                            return
        self.json_response({"error": "That arena resource is unavailable."}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if not self.local_request():
            return
        try:
            count = int(self.headers.get("Content-Length", "0"))
            if self.headers.get_content_type() != "application/json" or not 0 < count <= 8192:
                raise ValueError
            data = json.loads(self.rfile.read(count))
            if not isinstance(data, dict):
                raise ValueError
        except ValueError:
            self.json_response({"error": "Send a valid game action."}, HTTPStatus.BAD_REQUEST)
            return

        path = urlsplit(self.path).path
        if path == "/api/start":
            game_mode = data.get("game_mode", "classic")
            if game_mode not in GAME_MODES:
                self.json_response({"error": "Choose Classic 1V1 or Endless Mode."}, HTTPStatus.BAD_REQUEST)
                return
            match_id = secrets.token_urlsafe(18)
            game = BrowserMatch(
                random.Random(self.server.seed), self.server.model,
                self.server.words, self.server.output, game_mode,
            )
            self.server.matches[match_id] = game
            self.json_response(game.state(match_id), HTTPStatus.CREATED)
            return
        parts = path.split("/")
        if len(parts) != 5 or parts[:3] != ["", "api", "match"] or parts[4] != "action":
            self.json_response({"error": "Unknown game action."}, HTTPStatus.NOT_FOUND)
            return
        match_id = parts[3]
        game = self.server.matches.get(match_id)
        if game is None:
            self.json_response({"error": "This match expired. Start a new one."}, HTTPStatus.NOT_FOUND)
            return
        action, word, revision = data.get("action"), data.get("word", ""), data.get("revision")
        if not isinstance(action, str) or not isinstance(word, str) or type(revision) is not int:
            self.json_response({"error": "Choose a valid game action."}, HTTPStatus.BAD_REQUEST)
            return
        with game.lock:
            if revision != game.revision:
                self.json_response(
                    {"error": "This turn already changed.", "state": game.state(match_id)},
                    HTTPStatus.CONFLICT,
                )
                return
            if action == "hint" and game.phase == "act":
                try:
                    hint = player_hint(game.player, game.chain, game.words, game.match)
                except InvalidMove as exc:
                    self.json_response({"error": str(exc)}, HTTPStatus.UNPROCESSABLE_ENTITY)
                    return
                if hint:
                    game.revision += 1
                self.json_response({
                    "hint": hint, "hints_left": game.match.hints_left, "revision": game.revision,
                })
                return
            try:
                game.advance(action, word)
            except InvalidMove as exc:
                self.json_response({"error": str(exc)}, HTTPStatus.UNPROCESSABLE_ENTITY)
                return
            self.json_response(game.state(match_id))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Use the saved OpenAI key for live cards, boss, and review.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--output", type=Path, default=ROOT / "runs")
    args = parser.parse_args()
    model = None
    if args.live:
        key = load_api_key()
        if not key:
            parser.error("--live needs the saved course key or OPENAI_API_KEY.")
        model = LiveModel(key)

    with ArenaServer(args.port, model, args.seed, args.output) as server:
        print(f"ScramblyChain | {model.name if model else 'offline'} | http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
