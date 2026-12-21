from types import SimpleNamespace

import asyncio

from freefall.cli import _listen_async, build_parser


def test_listen_defaults_to_dry_run():
    args = build_parser().parse_args(["listen"])
    assert args.live is False


def test_listen_live_requires_emergency_stop_monitor():
    args = SimpleNamespace(live=True, no_tap=True)
    assert asyncio.run(_listen_async(args, cfg=None)) == 2
