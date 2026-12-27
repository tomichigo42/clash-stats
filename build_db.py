"""Reconstruit clash.db (SQLite) à partir des fichiers JSONL de data/."""
import json
import sqlite3
from pathlib import Path

from analysis import (deck_type, margin_level, session_ranks, tower_from_max, tower_life,
                      tower_troop)
from collect import ROOT, battle_key, read_jsonl

MODES = {"PvP": "ladder", "pathOfLegend": "classe", "competitiveDuel": "duel"}

SCHEMA = """
CREATE TABLE battles (
  id INTEGER PRIMARY KEY, player TEXT, key TEXT, time TEXT, type TEXT, game_mode TEXT,
  mode TEXT, result TEXT, crowns INTEGER, opp_crowns INTEGER,
  trophies INTEGER, trophy_change INTEGER, opp_trophies INTEGER,
  deck_id TEXT, opp_tag TEXT, opp_deck_id TEXT, level_gap REAL,
  league INTEGER, life REAL, opp_life REAL, margin REAL, margin_level INTEGER,
  leaked REAL, opp_leaked REAL, tower TEXT, opp_tower TEXT, tower_gap INTEGER,
  opp_type TEXT, session_rank INTEGER, losses_before INTEGER,
  UNIQUE (player, key));
CREATE TABLE battle_cards (
  battle_id INTEGER REFERENCES battles(id), side TEXT, card_id INTEGER, name TEXT,
  evolution INTEGER, level INTEGER, max_level INTEGER, cost INTEGER, icon TEXT);
CREATE TABLE decks (deck_id TEXT PRIMARY KEY, cards TEXT);
CREATE TABLE profiles (player TEXT, at TEXT, name TEXT, trophies INTEGER,
  best_trophies INTEGER, ranked TEXT);
CREATE INDEX battle_cards_idx ON battle_cards (battle_id, side);

CREATE VIEW deck_stats AS
SELECT b.player, b.mode, b.deck_id, d.cards, COUNT(*) AS battles,
  SUM(result = 'win') AS wins, SUM(result = 'loss') AS losses,
  ROUND(100.0 * SUM(result = 'win') / COUNT(*), 1) AS win_rate,
  ROUND(AVG(level_gap), 2) AS avg_level_gap, MIN(time) AS first, MAX(time) AS last
FROM battles b JOIN decks d USING (deck_id)
GROUP BY b.player, b.mode, b.deck_id;

CREATE VIEW opponent_card_stats AS
SELECT b.player, b.mode, b.deck_id, c.name AS opp_card, c.evolution,
  COUNT(*) AS battles, SUM(b.result = 'win') AS wins,
  ROUND(100.0 * SUM(b.result = 'win') / COUNT(*), 1) AS win_rate
FROM battles b JOIN battle_cards c ON c.battle_id = b.id AND c.side = 'opp'
GROUP BY b.player, b.mode, b.deck_id, c.name, c.evolution;
"""


def deck_id(cards):
    """8 cartes et leur évolution. Changer une carte crée une nouvelle version."""
    if len(cards) != 8:
        return None  # duel : plusieurs decks dans le même combat
    return "-".join(sorted(f"{c['id']}.{c.get('evolutionLevel', 0)}" for c in cards))


def from_max(cards):
    """Moyenne des niveaux par rapport au maximum, comparable entre raretés."""
    gaps = [c["level"] - c["maxLevel"] for c in cards if "level" in c and "maxLevel" in c]
    return sum(gaps) / len(gaps) if gaps else None


def icon(card):
    urls = card.get("iconUrls") or {}
    wanted = {1: "evolutionMedium", 2: "heroMedium"}.get(card.get("evolutionLevel"), "medium")
    return urls.get(wanted) or urls.get("medium")


def number_sessions(db):
    for (player,) in db.execute("SELECT DISTINCT player FROM battles").fetchall():
        rows = db.execute("SELECT id, time, result FROM battles WHERE player=? ORDER BY time", (player,)).fetchall()
        ranks = session_ranks([row[1:] for row in rows])
        db.executemany("UPDATE battles SET session_rank=?, losses_before=? WHERE id=?",
                       [(*rank, row[0]) for rank, row in zip(ranks, rows)])


def insert_battle(db, player, battle):
    team, opps = battle.get("team") or [], battle.get("opponent") or []
    if not team or not opps:
        return
    me = next((p for p in team if p.get("tag", "").lstrip("#") == player), team[0])
    opp = opps[0]
    mine, theirs = me.get("crowns", 0), opp.get("crowns", 0)
    mode = "2v2" if len(team) > 1 else MODES.get(battle.get("type"), "autre")
    sides = {"me": me.get("cards", []), "opp": [c for p in opps for c in p.get("cards", [])]}
    ids = {"me": deck_id(sides["me"]), "opp": deck_id(sides["opp"])}
    for side, did in ids.items():
        if did:
            names = sorted(c["name"] + (f" [{c['evolutionLevel']}]" if c.get("evolutionLevel") else "")
                           for c in sides[side])
            db.execute("INSERT OR IGNORE INTO decks VALUES (?, ?)", (did, ", ".join(names)))
    a, b = from_max(sides["me"]), from_max(sides["opp"])
    result = "win" if mine > theirs else "loss" if mine < theirs else "draw"
    ta, tb = tower_from_max(me), tower_from_max(opp)
    single = len(team) == 1 and mode != "duel"  # duel et 2v2 : tours non comparables
    life, opp_life = (tower_life(me), tower_life(opp)) if single else (None, None)
    margin = life - opp_life if single else None
    cur = db.execute(
        "INSERT OR IGNORE INTO battles VALUES (NULL" + ",?" * 27 + ",NULL,NULL)",
        (player, battle_key(battle), battle["battleTime"], battle.get("type"),
         (battle.get("gameMode") or {}).get("name"), mode,
         result, mine, theirs,
         me.get("startingTrophies"), me.get("trophyChange"), opp.get("startingTrophies"),
         ids["me"], opp.get("tag"), ids["opp"],
         None if a is None or b is None else a - b,
         battle.get("leagueNumber"), life, opp_life, margin,
         None if margin is None or result == "draw" else margin_level(margin, result == "win"),
         me.get("elixirLeaked"), opp.get("elixirLeaked"),
         tower_troop(me).get("name"), tower_troop(opp).get("name"),
         None if ta is None or tb is None else ta - tb,
         deck_type(sides["opp"]) if ids["opp"] else None))
    if cur.rowcount:
        db.executemany("INSERT INTO battle_cards VALUES (?,?,?,?,?,?,?,?,?)", [
            (cur.lastrowid, side, c["id"], c["name"], c.get("evolutionLevel", 0),
             c.get("level"), c.get("maxLevel"), c.get("elixirCost"), icon(c)) for side, cards in sides.items() for c in cards])


def build(data, target):
    Path(target).unlink(missing_ok=True)
    db = sqlite3.connect(target)
    db.executescript(SCHEMA)
    for path in sorted((data / "battles").glob("*/*.jsonl")):
        for battle in read_jsonl(path):
            insert_battle(db, path.parent.name, battle)
    number_sessions(db)
    for path in sorted((data / "profiles").glob("*.jsonl")):
        db.executemany("INSERT INTO profiles VALUES (?,?,?,?,?,?)", [
            (path.stem, r["at"], r.get("name"), r.get("trophies"), r.get("bestTrophies"),
             json.dumps(r.get("currentPathOfLegendSeasonResult"))) for r in read_jsonl(path)])
    db.commit()
    return db


if __name__ == "__main__":
    base = build(ROOT / "data", ROOT / "clash.db")
    for label, query in {
        "Combats par type": "SELECT player, type, mode, COUNT(*) FROM battles GROUP BY 1, 2, 3",
        "Decks": "SELECT player, mode, battles, win_rate, avg_level_gap, cards "
                 "FROM deck_stats ORDER BY battles DESC LIMIT 15",
    }.items():
        print(f"\n{label}")
        for row in base.execute(query):
            print("  ", *row, sep=" | ")
