"""Run one deterministic UI shard. Shards have disjoint stable node-ID assignments."""

import argparse
import hashlib
import os

import pytest


class Partition:
    def __init__(self, index: int, total: int):
        self.index, self.total = index, total

    def pytest_collection_modifyitems(
        self, config: pytest.Config, items: list[pytest.Item]
    ) -> None:
        selected: list[pytest.Item] = []
        excluded: list[pytest.Item] = []
        for item in items:
            value = int.from_bytes(
                hashlib.sha256(item.nodeid.encode()).digest()[:8], "big"
            )
            (selected if value % self.total == self.index - 1 else excluded).append(
                item
            )
        config.hook.pytest_deselected(items=excluded)
        items[:] = selected


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", type=int, required=True)
    parser.add_argument("--total", type=int, default=3)
    namespace, args = parser.parse_known_args()
    if not 1 <= namespace.index <= namespace.total:
        parser.error("index must be between 1 and total")
    # xdist workers load this plugin through PYTEST_PLUGINS, using identical settings.
    os.environ["EDU_SHARD_INDEX"] = str(namespace.index)
    os.environ["EDU_SHARD_TOTAL"] = str(namespace.total)
    return pytest.main(["-p", "utils.shard", *args])


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    index = int(os.getenv("EDU_SHARD_INDEX", "1"))
    total = int(os.getenv("EDU_SHARD_TOTAL", "1"))
    Partition(index, total).pytest_collection_modifyitems(config, items)


if __name__ == "__main__":
    raise SystemExit(main())
