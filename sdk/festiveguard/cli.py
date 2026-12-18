import argparse
import json
import httpx


def replay(request_id: str, target: str, backend_url: str):
    backend = backend_url.rstrip("/")
    preview = httpx.get(f"{backend}/api/v1/replay/{request_id}", timeout=5.0)
    preview.raise_for_status()
    original = preview.json()

    response = httpx.post(
        f"{backend}/api/v1/replay/{request_id}",
        json={"target_base_url": target},
        timeout=15.0,
    )
    if response.status_code >= 400:
        print(json.dumps(response.json(), indent=2))
        return 2

    result = response.json()
    print(json.dumps({
        "captured_request": original,
        "replay_result": result,
    }, indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(prog="festiveguard")
    sub = parser.add_subparsers(dest="command", required=True)
    replay_parser = sub.add_parser("replay")
    replay_parser.add_argument("request_id")
    replay_parser.add_argument("--target", default="http://127.0.0.1:8001",
                               help="Explicit local development target base URL")
    replay_parser.add_argument("--backend", default="http://127.0.0.1:8000")
    args = parser.parse_args()

    if args.command == "replay":
        raise SystemExit(replay(args.request_id, args.target, args.backend))
