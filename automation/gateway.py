"""Local, lab-only openNDS management adapter. No shell or network listener."""
from __future__ import annotations

import argparse
import ipaddress
import json
import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
LAN = ipaddress.ip_network("172.30.81.0/24")
CLIENTS = {ipaddress.ip_address("172.30.81.11"), ipaddress.ip_address("172.30.81.12")}
LOG = logging.getLogger("gateway")


class GatewayError(RuntimeError):
    pass


def client_ip(value: str) -> str:
    addr = ipaddress.ip_address(value)
    if addr not in CLIENTS:
        raise ValueError(f"Only the two lab clients in {LAN} are permitted")
    return str(addr)


@dataclass(frozen=True)
class Grant:
    client: str
    minutes: int = 5
    upload_kbps: int = 512
    download_kbps: int = 1024

    def __post_init__(self):
        client_ip(self.client)
        for value, lo, hi in [(self.minutes, 1, 60), (self.upload_kbps, 1, 100000),
                              (self.download_kbps, 1, 100000)]:
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError("Duration or bandwidth outside permitted lab bounds")


def docker_runner(argv: list[str]) -> str:
    try:
        result = subprocess.run(
            ["docker", "compose", "-f", str(ROOT / "compose.yaml"), "exec", "-T",
             "gateway", "ndsctl", *argv],
            cwd=ROOT, shell=False, check=True, capture_output=True, text=True, timeout=15,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise GatewayError(f"ndsctl {argv[0]} failed; inspect daemon health") from exc
    return result.stdout.strip()


def parse_client(raw: str, target: str) -> dict:
    """Accept direct client object or nested object/list; fail closed on ambiguity."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise GatewayError("Unexpected ndsctl JSON") from exc
    matches = []

    def visit(obj):
        if isinstance(obj, dict):
            if obj.get("ip") == target and isinstance(obj.get("state"), str):
                matches.append(obj)
            for value in obj.values():
                if isinstance(value, (dict, list)):
                    visit(value)
        elif isinstance(obj, list):
            for item in obj:
                visit(item)

    visit(data)
    if len(matches) != 1:
        raise GatewayError("Client not discovered or JSON schema differs; probe HTTP, inspect ndsctl json")
    return matches[0]


class Gateway:
    def __init__(self, runner: Callable[[list[str]], str] = docker_runner):
        self.run = runner

    def status(self, client: str) -> dict:
        ip = client_ip(client)
        return parse_client(self.run(["json", ip]), ip)

    def authorized(self, client: str) -> bool:
        return self.status(client)["state"].casefold() == "authenticated"

    def grant(self, request: Grant) -> str:
        ip = client_ip(request.client)
        state = self.status(ip)["state"].casefold()
        if state == "authenticated":
            return "already authorized; expiry unchanged"
        if state != "preauthenticated":
            raise GatewayError(f"Refusing unexpected client state: {state}")
        self.run(["auth", ip, str(request.minutes), str(request.upload_kbps),
                  str(request.download_kbps)])
        if not self.authorized(ip):
            raise GatewayError("Authorization not confirmed")
        LOG.info("grant verified for %s, duration=%s min", ip, request.minutes)
        return "authorized"

    def revoke(self, client: str) -> str:
        ip = client_ip(client)
        state = self.status(ip)["state"].casefold()
        if state == "preauthenticated":
            return "already blocked"
        if state != "authenticated":
            raise GatewayError(f"Refusing unexpected client state: {state}")
        self.run(["deauth", ip])
        # Some releases remove clients on deauth. Require a fresh probe before
        # retrying rather than interpreting command output as proof of denial.
        if self.status(ip)["state"].casefold() != "preauthenticated":
            raise GatewayError("Revocation not confirmed")
        LOG.info("revoke verified for %s", ip)
        return "revoked"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    for name in ["status", "grant", "revoke"]:
        cmd = sub.add_parser(name)
        cmd.add_argument("client")
        if name == "grant":
            cmd.add_argument("--minutes", type=int, default=5)
            cmd.add_argument("--upload", type=int, default=512)
            cmd.add_argument("--download", type=int, default=1024)
    args = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    gateway = Gateway()
    try:
        if args.action == "status":
            info = gateway.status(args.client)
            print(json.dumps({"ip": info["ip"], "state": info["state"]}))
        elif args.action == "grant":
            print(gateway.grant(Grant(args.client, args.minutes, args.upload, args.download)))
        else:
            print(gateway.revoke(args.client))
    except (ValueError, GatewayError) as exc:
        p.exit(1, f"Error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
