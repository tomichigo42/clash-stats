"""Récupère les derniers combats de chaque joueur et n'ajoute que les nouveaux.

Aucune dépendance externe. Les fichiers JSONL de data/ sont la source de vérité,
la base SQLite est reconstruite à partir d'eux (voir build_db.py).
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
API = os.environ.get("CR_API_BASE", "https://proxy.royaleapi.dev/v1").rstrip("/")
PROFILE_FIELDS = (
    "name", "expLevel", "trophies", "bestTrophies", "wins", "losses", "battleCount",
    "threeCrownWins", "currentPathOfLegendSeasonResult",
    "lastPathOfLegendSeasonResult", "bestPathOfLegendSeasonResult", "progress",
)


class Maintenance(RuntimeError):
    """Supercell a coupé l'API : la prochaine collecte rattrapera."""


def fetch(path, token, tries=3):
    req = urllib.request.Request(
        API + path,
        headers={"Authorization": f"Bearer {token}", "User-Agent": "clash-stats"},
    )
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as err:
            body = err.read().decode("utf-8", "replace")[:500]
            if err.code in (429, 500, 502, 503, 504) and attempt < tries:
                time.sleep(5 * attempt)
                continue
            kind = Maintenance if err.code == 503 and "inMaintenance" in body else RuntimeError
            raise kind(f"HTTP {err.code} sur {path} : {body}") from err
        except (urllib.error.URLError, TimeoutError) as err:
            if attempt == tries:
                raise RuntimeError(f"Réseau indisponible sur {path} : {err}") from err
            time.sleep(5 * attempt)


def battle_key(battle):
    """Identifie un combat : l'API ne fournit pas d'identifiant."""
    opponents = sorted(p.get("tag", "") for p in battle.get("opponent", []))
    return "|".join([battle["battleTime"], battle.get("type", ""), *opponents])


def read_jsonl(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def append_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def save_battles(data, tag, battles, now):
    """Ajoute les combats inconnus. Renvoie (nombre ajouté, trou détecté)."""
    folder = data / "battles" / tag
    known = {battle_key(b) for f in folder.glob("*.jsonl") for b in read_jsonl(f)}
    fresh = {}
    for battle in battles:
        key = battle_key(battle)
        if key not in known:
            fresh[key] = battle
    # Aucun combat en commun avec l'historique : il en manque sans doute entre les deux.
    gap = bool(known and battles and len(fresh) == len({battle_key(b) for b in battles}))
    months = {}
    for battle in sorted(fresh.values(), key=lambda b: b["battleTime"]):
        months.setdefault(f"{battle['battleTime'][:4]}-{battle['battleTime'][4:6]}", []).append(battle)
    for month, rows in months.items():
        append_jsonl(folder / f"{month}.jsonl", rows)
    if gap:
        append_jsonl(data / "gaps.jsonl", [{
            "tag": tag,
            "after": max(k.split("|")[0] for k in known),
            "before": min(b["battleTime"] for b in fresh.values()),
            "detected": now,
        }])
    return len(fresh), gap


def save_profile(data, tag, profile, now):
    """Garde une photo du profil, seulement s'il a changé."""
    snap = {f: profile[f] for f in PROFILE_FIELDS if f in profile}
    path = data / "profiles" / f"{tag}.jsonl"
    rows = read_jsonl(path)
    if rows and {k: v for k, v in rows[-1].items() if k != "at"} == snap:
        return False
    append_jsonl(path, [{"at": now, **snap}])
    return True


def run(players, token, data, get=fetch):
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.000Z")
    errors = paused = 0
    for player in players:
        tag = player["tag"].upper().lstrip("#")
        path = "/players/" + urllib.parse.quote("#" + tag, safe="")
        try:
            added, gap = save_battles(data, tag, get(path + "/battlelog", token), now)
            save_profile(data, tag, get(path, token), now)
            print(f"{tag} : {added} nouveau(x) combat(s)" + (" | TROU POSSIBLE" if gap else ""))
        except Maintenance:
            paused += 1
            print(f"{tag} : API en maintenance, on réessaie à la prochaine collecte")
        except RuntimeError as err:
            errors += 1
            print(f"{tag} : ÉCHEC : {err}", file=sys.stderr)
    last = data / "last_run.txt"
    if paused:
        # Une pause courte est normale. Au-delà de la veille, des combats risquent de se perdre : on alerte.
        yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y%m%d")
        if last.exists() and last.read_text(encoding="utf-8").strip() < yesterday:
            errors += paused
            print("L'API est en maintenance depuis plus d'un jour.", file=sys.stderr)
    if errors + paused < len(players):
        # Change une fois par jour : preuve de vie, et GitHub ne met pas le planning en pause.
        data.mkdir(parents=True, exist_ok=True)
        last.write_text(now[:8] + "\n", encoding="utf-8")
    return errors


if __name__ == "__main__":
    api_token = os.environ.get("CR_API_TOKEN", "").strip()
    if not api_token:
        sys.exit("CR_API_TOKEN est absent : ajoute-le dans les secrets du repo.")
    roster = json.loads((ROOT / "players.json").read_text(encoding="utf-8"))
    sys.exit(1 if run(roster, api_token, ROOT / "data") else 0)
