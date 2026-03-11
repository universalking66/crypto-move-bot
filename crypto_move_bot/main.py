from __future__ import annotations

import argparse

from crypto_move_bot.app import MoveAlertApp, run_self_test
from crypto_move_bot.config import load_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Free MVP crypto move alert bot.")
    parser.add_argument(
        "--config",
        default="crypto_move_bot.example.json",
        help="Path to the JSON config file.",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run a synthetic signal test and exit.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.self_test:
        run_self_test()
        return 0

    config = load_config(args.config)
    app = MoveAlertApp(config)
    app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
