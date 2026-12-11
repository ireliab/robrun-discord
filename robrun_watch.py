#!/usr/bin/env python3
"""Post to a Discord channel when a new ROB RUN server ("State") opens.

Data: robruntracker.com (https://robruntracker.com), which reads the
in-game State Selection list continuously. Its data is free to reuse
with visible attribution and a link; see https://robruntracker.com/api.

Environment:
  DISCORD_WEBHOOK_URL   channel webhook to post to (required unless --dry-run)
  ROBRUN_REGION         us-0 / eu-0 / all            (default: us-0)
  ROBRUN_TYPE           first-timers / veterans / all (default: all)
  ROBRUN_STATE          file remembering seen servers (default: seen.json)

Usage:
  python3 robrun_watch.py            # check once and post new servers
  python3 robrun_watch.py --dry-run  # print what would be posted
"""
import argparse, json, os, sys, time, urllib.error, urllib.request

DATA_URL = "https://robruntracker.com/serveurs.json"
UA = "robrun-discord-watch (personal new-server alert)"
KEEP_FOR = 8 * 24 * 3600   # servers live 7 days; forget them after 8
STALE_AFTER = 30 * 60      # tracker data older than this -> warn


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    return json.load(urllib.request.urlopen(req, timeout=30))


def servers(data):
    """Yield (key, region, kind, server) for every server in the tracker data."""
    for region, r in data.get("regions", {}).items():
        for s in r.get("servers", []):
            yield f"{region}/first-timers/{s['id']}", region, "first-timers", s
        for s in r.get("veterans", {}).get("servers", []):
            yield f"{region}/veterans/{s['id']}", region, "veterans", s


def embed(region, kind, s):
    return {
        "title": f"🆕 New ROB RUN server: {region.upper()} {s['id']}",
        "color": 0x2ECC71 if kind == "first-timers" else 0xE67E22,
        "fields": [
            {"name": "Type", "value": kind.title(), "inline": True},
            {"name": "Opened", "value": f"<t:{int(s['opened'])}:t> (<t:{int(s['opened'])}:R>)", "inline": True},
            {"name": "Players", "value": f"{s.get('pop', 0):,}", "inline": True},
            {"name": "Wipes", "value": f"<t:{int(s['opened']) + 7 * 24 * 3600}:f>", "inline": False},
        ],
        "footer": {"text": "Data: robruntracker.com"},
        "url": "https://robruntracker.com",
    }


def post(webhook, embeds):
    # Discord accepts up to 10 embeds per message.
    for i in range(0, len(embeds), 10):
        body = json.dumps({"username": "ROB RUN Watch", "embeds": embeds[i:i + 10]}).encode()
        for attempt in range(3):
            req = urllib.request.Request(webhook, data=body, method="POST",
                                         headers={"Content-Type": "application/json", "User-Agent": UA})
            try:
                urllib.request.urlopen(req, timeout=30)
                break
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt < 2:
                    time.sleep(float(json.load(e).get("retry_after", 2)))
                    continue
                raise


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--test", action="store_true", help="post the newest matching server as a test message")
    a = p.parse_args()

    region_f = os.environ.get("ROBRUN_REGION", "us-0").lower()
    type_f = os.environ.get("ROBRUN_TYPE", "all").lower()
    state_file = os.environ.get("ROBRUN_STATE", "seen.json")
    webhook = os.environ.get("DISCORD_WEBHOOK_URL", "")
    if not webhook and not a.dry_run:
        sys.exit("DISCORD_WEBHOOK_URL is not set.")

    data = get_json(DATA_URL)
    now = data.get("now", time.time())
    rows = list(servers(data))
    if not rows:
        sys.exit("No servers in the tracker data - its format may have changed.")
    for region, r in data.get("regions", {}).items():
        age = now - r.get("updated", 0)
        if region_f in ("all", region) and age > STALE_AFTER:
            print(f"::warning::robruntracker {region} data is {age / 60:.0f} min old")

    if a.test:
        pick = [(r, k, s) for _, r, k, s in rows if region_f in ("all", r) and type_f in ("all", k)]
        region, kind, s = max(pick, key=lambda x: x[2]["opened"])
        e = embed(region, kind, s)
        e["title"] = "🧪 Test message: " + e["title"].replace("🆕 New ", "newest ")
        e["description"] = "The watcher is connected. Real alerts look like this."
        if a.dry_run:
            print(json.dumps(e, indent=2, ensure_ascii=False))
        else:
            post(webhook, [e])
            print("Posted a test message to Discord.")
        return

    first_run = not os.path.exists(state_file)
    seen = {} if first_run else json.load(open(state_file))
    new = []
    for key, region, kind, s in rows:
        if key not in seen and region_f in ("all", region) and type_f in ("all", kind):
            new.append((region, kind, s))
        seen[key] = s["opened"]
    seen = {k: t for k, t in seen.items() if now - t < KEEP_FOR}

    if first_run:
        print(f"First run: recorded {len(seen)} existing servers; nothing posted.")
    elif new:
        new.sort(key=lambda x: x[2]["opened"])
        for region, kind, s in new:
            print(f"New: {region} {kind} {s['id']} opened {s['opened']:.0f} pop {s.get('pop', 0)}")
        if a.dry_run:
            print(json.dumps([embed(*n) for n in new], indent=2, ensure_ascii=False))
        else:
            post(webhook, [embed(*n) for n in new])
            print(f"Posted {len(new)} server(s) to Discord.")
    else:
        print("No new servers.")

    # Save state only after posting succeeded, so a failed post is retried next run.
    json.dump(seen, open(state_file, "w"))


if __name__ == "__main__":
    main()
