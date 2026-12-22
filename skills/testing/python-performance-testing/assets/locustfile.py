"""Load on a running application. Exit code 1 if an approved target is not met.

Usage: locust -f tests/performance/locustfile.py --headless --reset-stats --host URL
"""

import random
import sys
import tomllib
from pathlib import Path
from typing import Any

from locust import HttpUser, constant_throughput, events, task
from locust.argument_parser import LocustArgumentParser
from locust.env import Environment

TARGETS = tomllib.loads(
    Path(__file__).with_name("targets.toml").read_text(encoding="utf-8")
)
LOAD = TARGETS["load"]
ENOUGH_RATE = 0.9
MINIMUM_REQUESTS = 200


class Customer(HttpUser):
    """Customer who reviews recent orders."""

    wait_time = constant_throughput(LOAD["requests_per_second"] / LOAD["users"])

    @task
    def recent_orders(self) -> None:
        """Ask for a different customer each time, so that caches do not help."""
        customer = random.randint(1, TARGETS["data"]["customers"])  # noqa: S311
        self.client.get(f"/orders?customer_id={customer}", name="/orders")


@events.init_command_line_parser.add_listener
def use_targets(parser: LocustArgumentParser) -> None:
    """Take users and duration from the approved file."""
    seconds = LOAD["seconds"]
    parser.set_defaults(
        num_users=LOAD["users"], spawn_rate=LOAD["users"], run_time=f"{seconds}s"
    )


@events.init.add_listener
def only_allowed_hosts(environment: Environment, **_: object) -> None:
    """Refuse to load a system that the user has not approved."""
    if environment.host not in LOAD["allowed_hosts"]:
        sys.exit(f"{environment.host} is not in allowed_hosts of targets.toml")


@events.quitting.add_listener
def check(environment: Environment, **_: object) -> None:
    """Compare the results with the targets."""
    failures = list(problems(environment.stats))
    for failure in failures:
        print(f"TARGET NOT MET: {failure}")  # noqa: T201
    environment.process_exit_code = int(bool(failures))


def problems(stats: Any) -> list[str]:  # noqa: ANN401
    """Return the targets that were not met."""
    found = []
    total = stats.total
    if total.num_requests < MINIMUM_REQUESTS:
        found.append(f"only {total.num_requests} requests: not enough to conclude")
    if total.fail_ratio > LOAD["error_rate"]:
        found.append(f"errors {total.fail_ratio:.1%}, maximum {LOAD['error_rate']:.1%}")
    if total.total_rps < LOAD["requests_per_second"] * ENOUGH_RATE:
        wanted = LOAD["requests_per_second"]
        found.append(f"{total.total_rps:.0f} requests/s served of {wanted}")
    for name, maximum in LOAD["p95_ms"].items():
        method, path = name.split(" ")
        entry = stats.get(path, method)
        if entry.num_requests == 0:
            found.append(f"{name}: no requests; check its name")
            continue
        p95 = entry.get_response_time_percentile(0.95)
        if p95 > maximum:
            found.append(f"{name}: p95 {p95:.0f} ms, maximum {maximum} ms")
    untargeted = {f"{method} {path}" for path, method in stats.entries} - set(
        LOAD["p95_ms"]
    )
    found += [f"{name}: has no target" for name in sorted(untargeted)]
    return found
