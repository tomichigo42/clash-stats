"""Écrit site/data.json : un combat par ligne, les calculs se font dans la page."""
import json
import sqlite3
from datetime import datetime, timezone

from analysis import PARIS, parse_time
from build_db import build
from collect import ROOT, read_jsonl


def rounded(value, digits=1):
    return None if value is None else round(value, digits)


def export(db, data, names):
    db.row_factory = sqlite3.Row
    cards, decks, players = {}, {}, []

    def card(row):
        key = f"{row['card_id']}.{row['evolution'] or 0}"
        cards[key] = {"n": row["name"], "c": row["cost"], "i": row["icon"]}
        return key

    for (tag,) in db.execute("SELECT DISTINCT player FROM battles ORDER BY player").fetchall():
        battles, others = [], {}
        for b in db.execute("SELECT * FROM battles WHERE player=? ORDER BY time", (tag,)).fetchall():
            if b["mode"] not in ("classe", "ladder") or b["result"] == "draw" or not b["deck_id"]:
                count = others.setdefault(b["mode"], [0, 0])
                count[0] += 1
                count[1] += b["result"] == "win"
                continue
            sides = {"me": [], "opp": []}
            for row in db.execute("SELECT * FROM battle_cards WHERE battle_id=? ORDER BY rowid", (b["id"],)):
                sides[row["side"]].append(card(row))
            decks[b["deck_id"]] = sides["me"]
            when = parse_time(b["time"])
            battles.append({
                "t": int(when.timestamp()), "h": when.astimezone(PARIS).hour,
                "mo": "c" if b["mode"] == "classe" else "t", "w": b["result"] == "win",
                "cr": [b["crowns"], b["opp_crowns"]], "dk": b["deck_id"], "op": sides["opp"],
                "a": b["opp_type"] or "Autre", "gp": rounded(b["margin"]), "k": b["margin_level"],
                "lv": rounded(b["level_gap"], 2), "tw": b["tower_gap"],
                "el": rounded(b["leaked"]), "oe": rounded(b["opp_leaked"]), "ls": b["losses_before"], "tc": b["trophy_change"] or 0,
            })
        profiles = read_jsonl(data / "profiles" / f"{tag}.jsonl")
        last = profiles[-1] if profiles else {}
        league = lambda key: (last.get(key) or {}).get("leagueNumber")
        players.append({
            "tag": tag, "name": last.get("name") or names.get(tag, tag),
            "league": league("currentPathOfLegendSeasonResult"),
            "last": league("lastPathOfLegendSeasonResult"), "trophies": last.get("trophies"),
            "since": int(parse_time(db.execute("SELECT MIN(time) FROM battles WHERE player=?", (tag,)).fetchone()[0]).timestamp()),
            "gaps": sum(g["tag"] == tag for g in read_jsonl(data / "gaps.jsonl")),
            "battles": battles, "others": others,
        })
    return {"at": int(datetime.now(timezone.utc).timestamp()), "players": players, "decks": decks, "cards": cards}


if __name__ == "__main__":
    roster = json.loads((ROOT / "players.json").read_text(encoding="utf-8"))
    out = export(build(ROOT / "data", ROOT / "clash.db"), ROOT / "data",
                 {p["tag"].lstrip("#"): p.get("name") for p in roster})
    out["players"].sort(key=lambda p: [r["tag"].lstrip("#") for r in roster].index(p["tag"])
                        if any(r["tag"].lstrip("#") == p["tag"] for r in roster) else 99)
    (ROOT / "site" / "data.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(*(f"{p['name']} : {len(p['battles'])} combats dans le profil" for p in out["players"]), sep="\n")
