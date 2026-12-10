"""Talk to PartCraft's monitoring Grafana from a shell: one client, any endpoint, one stored token.

The Model Overview dashboard is the only UI for this deployment, but everything behind it is a
plain Grafana HTTP API: Prometheus proxying, dashboard metadata, short-link resolution. Rather than
a script per question, this is the single entry point, plus the credential plumbing that a shell
curl never gets right.

Five properties of this instance are load-bearing, and each one fails *silently* or misleadingly if
ignored:

1. Auth is the browser's ``access_token`` cookie, not a bearer header. A JWT is sent as a cookie;
   anything else (a service-account token) as ``Authorization: Bearer``. ``--auth`` overrides.
2. Prometheus is behind ``prom-label-proxy``, which rejects any query lacking a ``namespace``
   parameter with a 400. Every ``prom`` call adds it.
3. The datasource uid is discovered, not pinned: Grafana re-creates it on some redeploys, and a
   stale uid returns "datasource not found" from a path that looks correct.
4. ``/goto/<uid>`` is not an API. It is a browser redirect, and on this cluster it points at
   ``app_url = http://localhost:3000``, so it 308s into nowhere. Resolve short links through
   ``/api/short-urls/<uid>`` instead, which is what ``short`` does.
5. Tokens expire. The browser cookie lasts about twelve hours; the expiry claim is checked before
   the first request because an expired one returns a bare 401.
6. Cloudflare in front of the host bans the default ``Python-urllib/3.x`` User-Agent with error
   1010 (``browser_signature_banned``) before Grafana ever sees the request. That is why curl
   worked and this did not. Any explicit UA passes, so one is always sent; ``--user-agent``
   overrides it.

The token lives in the repo's ``.env`` (gitignored, mode 600), the same file ``run_corpus.sh``
sources, so there is one place for local secrets and no copy under ``~/.config`` that a
``nixos-rebuild`` or a fresh clone would not know about.

Usage::

    uv run scripts/grafana.py token save <<< "$COOKIE"   # stores GRAFANA_TOKEN in .env
    uv run scripts/grafana.py token check                # who am I, when does it expire
    uv run scripts/grafana.py health
    uv run scripts/grafana.py search model
    uv run scripts/grafana.py short sh9648               # short link -> dashboard path
    uv run scripts/grafana.py dash 6da4098d7009a0e0e9e040894df77c04
    uv run scripts/grafana.py prom 'up'                  # instant PromQL as a table
    uv run scripts/grafana.py prom 'rate(x[5m])' --range --start -1h --step 60
    uv run scripts/grafana.py rates --by workload        # token throughput
    uv run scripts/grafana.py api GET /api/search --param query=model --param limit=5
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, NamedTuple

REPO_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = REPO_ROOT / ".env"
ENV_KEY = "GRAFANA_TOKEN"

DEFAULT_GRAFANA = "https://monitoring.partcraft-6atuog.cloud.cohere.com"
DEFAULT_NAMESPACE = "gf-partcraft-6atuog"
# Never the urllib default: Cloudflare answers it with 1010 before Grafana runs.
DEFAULT_USER_AGENT = "partcraft-grafana/1.0"

# Each grouping key maps to the label that carries it. vllm -> otel has all three; dory has only
# model_service, so a --by model attempt against dory comes back empty and falls through.
GROUP_LABELS = {"model": "model_name", "workload": "model_service", "pod": "pod"}

# Ordered as the dashboard orders them: dory first, then the current vllm counter, then the
# pre-rename one. dory_token_count_total has no series in this namespace today, so the panel only
# shows numbers because of this fallback.
INPUT_CANDIDATES = (
    ("dory_token_count_total", "input"),
    ("vllm:prompt_tokens_total", None),
    ("vllm:prompt_tokens", None),
)
OUTPUT_CANDIDATES = (
    ("dory_token_count_total", "output"),
    ("vllm:generation_tokens_total", None),
    ("vllm:generation_tokens", None),
)


# --------------------------------------------------------------------------------------------
# Credentials
# --------------------------------------------------------------------------------------------


def decode_jwt_claims(token: str) -> dict[str, Any]:
    """Return a JWT payload without verifying it; this only ever drives a message."""
    parts = token.split(".")
    if len(parts) != 3:
        return {}
    payload = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        return json.loads(base64.urlsafe_b64decode(payload))
    except (ValueError, json.JSONDecodeError):
        return {}


def read_env_file(path: Path) -> dict[str, str]:
    """Parse the KEY=VALUE subset of .env this repo actually uses."""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        values[key.strip()] = value.strip().strip("'\"")
    return values


def write_env_value(path: Path, key: str, value: str) -> None:
    """Replace or append one key, leaving every other line untouched and the file mode 600."""
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    kept, replaced = [], False
    for line in lines:
        if line.strip().startswith(f"{key}="):
            kept.append(f"{key}={value}")
            replaced = True
        else:
            kept.append(line)
    if not replaced:
        kept.append(f"{key}={value}")
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")
    path.chmod(0o600)


def resolve_token(explicit: str | None) -> tuple[str, str]:
    """Return (token, where it came from). Explicit flag beats the environment beats .env."""
    if explicit:
        return explicit, "--token"
    if os.environ.get(ENV_KEY):
        return os.environ[ENV_KEY], f"${ENV_KEY}"
    stored = read_env_file(ENV_FILE).get(ENV_KEY, "")
    if stored:
        return stored, str(ENV_FILE)
    return "", ""


def auth_headers(token: str, mode: str) -> dict[str, str]:
    if mode == "auto":
        mode = "cookie" if len(token.split(".")) == 3 else "bearer"
    if mode == "cookie":
        return {"Cookie": f"access_token={token}"}
    return {"Authorization": f"Bearer {token}"}


# --------------------------------------------------------------------------------------------
# Client
# --------------------------------------------------------------------------------------------


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse every redirect, so the 3xx is observable as a status plus a Location header."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001, N802
        return None


class Reply(NamedTuple):
    status: int
    headers: dict[str, str]
    payload: Any
    raw: str


class Grafana:
    def __init__(
        self,
        base: str,
        token: str,
        auth: str = "auto",
        timeout: float = 20.0,
        user_agent: str = DEFAULT_USER_AGENT,
    ) -> None:
        self.base = base.rstrip("/")
        self.headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": user_agent,
            **auth_headers(token, auth),
        }
        self.timeout = timeout

    def request(
        self,
        method: str,
        path: str,
        params: dict[str, str] | None = None,
        body: Any = None,
        follow: bool = True,
        allow_error: bool = False,
    ) -> Reply:
        """Return status, headers, parsed JSON (or raw text) and raw text for one request."""
        url = f"{self.base}{path}"
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"
        payload = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(
            url, data=payload, headers=self.headers, method=method.upper()
        )
        # A custom handler is the only way to observe a redirect instead of following it.
        opener = urllib.request.build_opener(*([] if follow else [_NoRedirect]))
        try:
            with opener.open(request, timeout=self.timeout) as response:
                status = response.status
                headers = {k: v for k, v in response.headers.items()}
                raw = response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            # A 3xx lands here too when redirects are disabled; 4xx/5xx lands here always.
            status = exc.code
            headers = {k: v for k, v in exc.headers.items()} if exc.headers else {}
            raw = exc.read().decode("utf-8", "replace")
            if status >= 400 and not allow_error:
                # 401/403 here usually means an expired cookie, not a bad path; Cloudflare's own
                # 1010/1015 bodies are the exception, and say so themselves.
                hint = ""
                if status in (401, 403) and "cloudflare" not in raw:
                    hint = " (token expired or lacks scope: run `grafana.py token check`)"
                raise SystemExit(
                    f"{method} {path} -> HTTP {status}{hint}\n{raw.strip()[:600]}"
                ) from exc
        except urllib.error.URLError as exc:
            raise SystemExit(f"{url} unreachable: {exc.reason}") from exc
        try:
            parsed: Any = json.loads(raw)
        except json.JSONDecodeError:
            parsed = raw
        return Reply(status, headers, parsed, raw)

    def get(self, path: str, params: dict[str, str] | None = None) -> Any:
        return self.request("GET", path, params).payload

    def prometheus_uid(self) -> str:
        for source in self.get("/api/datasources"):
            if source.get("type") == "prometheus":
                return source["uid"]
        raise SystemExit("no Prometheus datasource visible to this token")

    def prom(
        self, expr: str, namespace: str, uid: str | None = None, **extra: str
    ) -> dict[str, Any]:
        uid = uid or self.prometheus_uid()
        endpoint = "query_range" if "start" in extra else "query"
        params = {"query": expr, "namespace": namespace, **extra}
        payload = self.get(f"/api/datasources/proxy/uid/{uid}/api/v1/{endpoint}", params)
        if payload.get("status") != "success":
            raise SystemExit(f"Prometheus rejected the query: {payload}")
        return payload["data"]


# --------------------------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------------------------


def cmd_token(client_args: argparse.Namespace, args: argparse.Namespace) -> int:
    if args.token_action == "save":
        token = args.token or sys.stdin.read().strip()
        if not token:
            return fail("no token on stdin or --token")
        claims = decode_jwt_claims(token)
        write_env_value(ENV_FILE, ENV_KEY, token)
        expiry = format_expiry(claims)
        print(f"saved {ENV_KEY} to {ENV_FILE} (mode 600, gitignored){expiry}")
        return 0

    token, origin = resolve_token(args.token)
    if not token:
        return fail(f"no token: set {ENV_KEY}, pass --token, or run `token save`")
    claims = decode_jwt_claims(token)
    print(f"source: {origin}")
    print(f"kind:   {'JWT cookie' if claims else 'opaque bearer token'}")
    print(f"expiry: {format_expiry(claims) or 'unknown (no exp claim)'}")
    if claims.get("aud"):
        print(f"aud:    {', '.join(map(str, claims['aud']))}")
    if claims.get("exp") and claims["exp"] < time.time():
        return 1
    return 0


def format_expiry(claims: dict[str, Any]) -> str:
    expires = claims.get("exp")
    if not expires:
        return ""
    stamp = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(expires))
    remaining = expires - time.time()
    if remaining < 0:
        return f"expired {stamp}"
    return f"valid until {stamp} ({remaining / 3600:.1f}h left)"


def cmd_api(client: Grafana, args: argparse.Namespace) -> int:
    params = dict(item.split("=", 1) for item in args.param or [])
    body = json.loads(args.data) if args.data else None
    reply = client.request(args.method, args.path, params, body)
    emit(reply.payload, reply.raw, args.as_json)
    return 0


def cmd_health(client: Grafana, args: argparse.Namespace) -> int:
    emit(client.get("/api/health"), None, args.as_json)
    return 0


def cmd_search(client: Grafana, args: argparse.Namespace) -> int:
    params = {"query": args.query, "limit": str(args.limit)}
    for hit in client.get("/api/search", params):
        print(f"{hit.get('uid')}  {hit.get('type'):<8} {hit.get('title')}  -> {hit.get('url')}")
    return 0


def cmd_dash(client: Grafana, args: argparse.Namespace) -> int:
    payload = client.get(f"/api/dashboards/uid/{args.uid}")
    if args.panels:
        for panel in payload.get("dashboard", {}).get("panels", []):
            print(f"[{panel.get('id')}] {panel.get('type')} :: {panel.get('title')}")
            for target in panel.get("targets", []):
                print(f"    {target.get('refId')}: {target.get('expr')}")
        return 0
    emit(payload, None, args.as_json)
    return 0


def resolve_short(
    client: Grafana, code: str, org: str
) -> tuple[str, str, str, int, int]:
    """One resolution attempt: (path, source, uid, api_status, goto_status).

    Two read paths, because this cluster runs both at once: ``/api/short-urls/<uid>`` when the
    replica still serves the legacy short-URL store, and otherwise the ``/goto/<uid>`` redirect
    observed without following it. Mixed-version replicas flap between the two, so callers retry
    rather than trusting a single attempt.
    """
    via_api = client.request("GET", f"/api/short-urls/{code}", allow_error=True)
    if via_api.status < 400 and isinstance(via_api.payload, dict) and via_api.payload.get("path"):
        return (
            via_api.payload["path"],
            "/api/short-urls",
            via_api.payload.get("uid", code),
            via_api.status,
            0,
        )

    via_goto = client.request(
        "GET", f"/goto/{code}", {"orgId": org}, follow=False, allow_error=True
    )
    location = next((v for k, v in via_goto.headers.items() if k.lower() == "location"), "")
    parts = urllib.parse.urlsplit(location)
    path = parts.path.lstrip("/")
    # A 308 to a bare app_url is the "not found" branch, not a resolution.
    if path.startswith("d/"):
        if parts.query:
            path = f"{path}?{parts.query}"
        source = f"/goto redirect (HTTP {via_goto.status})"
        return path, source, code, via_api.status, via_goto.status
    return "", "", code, via_api.status, via_goto.status


def cmd_short(client: Grafana, args: argparse.Namespace) -> int:
    code = args.code.rstrip("/").rsplit("/", 1)[-1].split("?", 1)[0]
    path, source, uid = "", "", code
    api_status = goto_status = 0
    for attempt in range(1, args.retries + 1):
        path, source, uid, api_status, goto_status = resolve_short(client, code, args.org)
        if path:
            break
        if attempt < args.retries:
            time.sleep(args.retry_delay)

    if not path:
        return fail(
            f"could not resolve {code} after {args.retries} attempts: /api/short-urls -> HTTP "
            f"{api_status}, /goto -> HTTP {goto_status} with no dashboard path. The replicas "
            "behind this host serve different short-URL stores; a retry may land on a good one, "
            "and the link itself may also be gone."
        )

    if args.as_json:
        print(json.dumps({"uid": uid, "path": path, "source": source}, indent=2))
        return 0
    print(f"uid:    {uid}")
    print(f"path:   /{path}")
    print(f"source: {source}")
    print(f"open:   {client.base}/{path}")
    print("note:   /goto advertises app_url http://localhost:3000 (server-side misconfig), so the")
    print("        short link itself does not open outside the cluster; use the open URL above.")
    return 0


def cmd_prom(client: Grafana, args: argparse.Namespace) -> int:
    extra: dict[str, str] = {}
    if args.range:
        now = int(time.time())
        extra = {
            "start": str(now - parse_duration(args.start)) if args.start.startswith("-")
            else args.start,
            "end": str(now),
            "step": args.step,
        }
    data = client.prom(args.expr, args.namespace, args.datasource, **extra)
    if args.as_json:
        emit(data, None, True)
        return 0
    if data["resultType"] == "vector":
        if not data["result"]:
            print("no series (check --namespace, the label filters, and the metric name)")
        for item in data["result"]:
            labels = ",".join(f"{k}={v}" for k, v in sorted(item["metric"].items())
                              if k != "__name__")
            print(f"{float(item['value'][1]):>14,.3f}  {labels or item['metric'].get('__name__')}")
    else:
        for item in data["result"]:
            labels = ",".join(f"{k}={v}" for k, v in sorted(item["metric"].items()))
            print(f"# {labels or 'value'}")
            for stamp, value in item["values"]:
                when = time.strftime("%H:%M:%S", time.gmtime(float(stamp)))
                print(f"{when}  {float(value):>14,.3f}")
    return 0


def parse_duration(text: str) -> int:
    """Parse Prometheus-style -1h / -30m / -90s offsets into seconds."""
    units = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}
    text = text.lstrip("-")
    if text and text[-1] in units:
        return int(float(text[:-1]) * units[text[-1]])
    return int(text)


def label_selector(namespace: str, direction: str | None, model: str, workload: str) -> str:
    labels = [f'namespace="{namespace}"']
    if direction:
        labels.append(f'direction="{direction}"')
    if model:
        labels.append(f'model_name=~"{model}"')
    if workload:
        labels.append(f'model_service=~"{workload}"')
    return "{" + ",".join(labels) + "}"


def rates_by(
    client: Grafana,
    candidates: tuple[tuple[str, str | None], ...],
    label: str,
    args: argparse.Namespace,
) -> tuple[dict[str, float], str]:
    """First candidate metric that returns series wins, mirroring the panel's ``or`` chain."""
    for metric, direction in candidates:
        # dory labels the workload but not the model, so a model filter would zero that branch.
        model = "" if metric.startswith("dory_") else args.model
        selector = label_selector(args.namespace, direction, model, args.workload)
        data = client.prom(
            f"sum by ({label}) (rate({metric}{selector}[{args.window}]))",
            args.namespace,
            args.datasource,
        )
        if data["result"]:
            found = {
                item["metric"].get(label, "") or "<unlabelled>": float(item["value"][1])
                for item in data["result"]
            }
            return found, metric
    return {}, ""


def cmd_rates(client: Grafana, args: argparse.Namespace) -> int:
    label = GROUP_LABELS[args.by]
    while True:
        ins, source_in = rates_by(client, INPUT_CANDIDATES, label, args)
        outs, source_out = rates_by(client, OUTPUT_CANDIDATES, label, args)
        rows = [
            (key, ins.get(key, 0.0), outs.get(key, 0.0))
            for key in dict.fromkeys([*ins, *outs])
        ]
        rows.sort(key=lambda row: row[1] + row[2], reverse=True)

        if args.as_json:
            print(json.dumps({
                "timestamp": time.time(),
                "window": args.window,
                "group_by": args.by,
                "sources": {"input": source_in, "output": source_out},
                "rows": rows,
            }, indent=2))
        else:
            stamp = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
            print(f"# {stamp}  window={args.window}  by={args.by}  "
                  f"in={source_in or '-'} out={source_out or '-'}")
            if not rows:
                print("no token metrics for this namespace/filter: check --namespace, --model, "
                      "and that the workload is serving")
            else:
                print(render_rates(rows))
        if not args.watch:
            return 0
        sys.stdout.flush()
        time.sleep(args.watch)


def render_rates(rows: list[tuple[str, float, float]]) -> str:
    width = max(len(row[0]) for row in rows + [("TOTAL", 0.0, 0.0)])
    rule = f"{'-' * width}  {'-' * 11}  {'-' * 11}  {'-' * 11}  {'-' * 7}"
    lines = [
        f"{'GROUP':<{width}}  {'IN tok/s':>11}  {'OUT tok/s':>11}  {'TOTAL tok/s':>11}  "
        f"{'IN:OUT':>7}",
        rule,
    ]

    def row(name: str, rate_in: float, rate_out: float) -> str:
        ratio = f"{rate_in / rate_out:6.2f}" if rate_out else "   inf"
        return (f"{name:<{width}}  {rate_in:>11,.1f}  {rate_out:>11,.1f}  "
                f"{rate_in + rate_out:>11,.1f}  {ratio:>7}")

    lines += [row(*item) for item in rows]
    lines.append(rule)
    lines.append(row("TOTAL", sum(r[1] for r in rows), sum(r[2] for r in rows)))
    return "\n".join(lines)


def emit(payload: Any, raw: str | None, as_json: bool) -> None:
    if as_json or not isinstance(payload, str):
        print(json.dumps(payload, indent=2, sort_keys=not as_json))
    else:
        print(raw if raw is not None else payload)


def fail(message: str) -> int:
    print(f"error: {message}", file=sys.stderr)
    return 1


# --------------------------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------------------------


def add_json_alias(parser: argparse.ArgumentParser) -> None:
    """Accept --json after the subcommand too; SUPPRESS so an absent flag changes nothing."""
    parser.add_argument("--json", action="store_true", dest="as_json",
                        default=argparse.SUPPRESS, help="machine-readable output")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Query PartCraft's monitoring Grafana (API, Prometheus, short links, token "
                    "rates) with one stored credential."
    )
    parser.add_argument("--grafana", default=os.environ.get("GRAFANA_URL", DEFAULT_GRAFANA))
    parser.add_argument("--token", help=f"override {ENV_KEY} for one call")
    parser.add_argument("--auth", choices=("auto", "cookie", "bearer"), default="auto")
    parser.add_argument("--user-agent", default=DEFAULT_USER_AGENT,
                        help="Cloudflare rejects urllib's default UA (error 1010)")
    parser.add_argument("--namespace", default=DEFAULT_NAMESPACE,
                        help="Prometheus tenant (prom-label-proxy requires it)")
    parser.add_argument("--datasource", help="Prometheus datasource uid (default: discovered)")
    parser.add_argument("--json", action="store_true", dest="as_json")
    subparsers = parser.add_subparsers(dest="command", required=True)

    token = subparsers.add_parser("token", help="store, inspect, or verify the credential")
    token.add_argument("token_action", choices=("save", "check"))
    token.set_defaults(handler=cmd_token, needs_client=False)

    health = subparsers.add_parser("health", help="GET /api/health")
    health.set_defaults(handler=cmd_health, needs_client=True)

    search = subparsers.add_parser("search", help="GET /api/search")
    search.add_argument("query", nargs="?", default="")
    search.add_argument("--limit", type=int, default=20)
    search.set_defaults(handler=cmd_search, needs_client=True)

    dash = subparsers.add_parser("dash", help="fetch a dashboard, or just its panel queries")
    dash.add_argument("uid")
    dash.add_argument("--panels", action="store_true", help="print panel targets instead of JSON")
    add_json_alias(dash)
    dash.set_defaults(handler=cmd_dash, needs_client=True)

    short = subparsers.add_parser("short", help="resolve a /goto/<uid> link to its real path")
    short.add_argument("code", help="short uid, or the full /goto/ URL")
    short.add_argument("--org", default="1", help="orgId for the /goto redirect probe")
    short.add_argument("--retries", type=int, default=4,
                       help="attempts across mixed-version replicas (default 4)")
    short.add_argument("--retry-delay", type=float, default=0.4)
    short.set_defaults(handler=cmd_short, needs_client=True)

    prom = subparsers.add_parser("prom", help="instant or range PromQL through the datasource")
    prom.add_argument("expr")
    prom.add_argument("--range", action="store_true", help="query_range instead of query")
    prom.add_argument("--start", default="-1h", help="range start: -1h or unix seconds")
    prom.add_argument("--step", default="60", help="range step in seconds (default 60)")
    add_json_alias(prom)
    prom.set_defaults(handler=cmd_prom, needs_client=True)

    rates = subparsers.add_parser("rates", help="token throughput in tokens/second")
    rates.add_argument("--by", choices=tuple(GROUP_LABELS), default="model")
    rates.add_argument("--model", default=".+", help="regex over model_name")
    rates.add_argument("--workload", default="", help="regex over model_service")
    rates.add_argument("--window", default="5m", help="PromQL rate window (default 5m)")
    rates.add_argument("--watch", type=float, metavar="SECONDS", help="refresh continuously")
    add_json_alias(rates)
    rates.set_defaults(handler=cmd_rates, needs_client=True)

    api = subparsers.add_parser("api", help="raw passthrough: api GET /path [--param k=v]")
    api.add_argument("method")
    api.add_argument("path")
    api.add_argument("--param", action="append", metavar="KEY=VALUE")
    api.add_argument("--data", help="JSON request body")
    add_json_alias(api)
    api.set_defaults(handler=cmd_api, needs_client=True)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.needs_client:
        return args.handler(args, args)

    token, origin = resolve_token(args.token)
    if not token:
        return fail(
            f"no token: run `{Path(__file__).name} token save`, set {ENV_KEY}, or pass --token"
        )
    claims = decode_jwt_claims(token)
    if claims.get("exp") and claims["exp"] < time.time():
        return fail(f"token from {origin} is {format_expiry(claims)}; save a fresh access_token")
    client = Grafana(args.grafana, token, args.auth, user_agent=args.user_agent)
    try:
        return args.handler(client, args)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
