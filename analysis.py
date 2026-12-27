"""Calculs par combat : type de deck, vie des tours, marge, session."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
SESSION_BREAK = timedelta(minutes=30)
TIGHT, CLEAR = 15, 40

# Vie maximale (roi, princesse) observée avec Tower Princess, par niveau.
TOWERS = {15: (7032, 4424), 16: (7728, 4858)}

TANKS = {"Golem", "Lava Hound", "Electro Giant", "Giant", "Goblin Giant", "Elixir Golem", "Royal Giant"}
BAIT = {"Goblin Barrel", "Skeleton Barrel", "Princess", "Goblin Gang", "Dart Goblin", "Skeleton Army", "Rascals"}
BRIDGE = {"Battle Ram", "Ram Rider", "Bandit", "Royal Ghost", "Dark Prince", "Elite Barbarians"}
FAST = {"Hog Rider", "Miner", "Royal Hogs", "Wall Breakers", "Goblin Drill"}


def deck_type(cards):
    names = {c["name"] for c in cards}
    costs = [c["elixirCost"] for c in cards if c.get("elixirCost")]
    if names & {"X-Bow", "Mortar"}:
        return "Siège"
    if names & TANKS:
        return "Beatdown"
    if ("Goblin Barrel" in names and len(names & BAIT) >= 2) or len(names & BAIT) >= 3:
        return "Bait"
    if names & {"Battle Ram", "Ram Rider"} or len(names & BRIDGE) >= 2:
        return "Bridge spam"
    if names & FAST and costs and sum(costs) / len(costs) <= 3.3:
        return "Cycle"
    if names & {"Graveyard", "Miner"}:
        return "Contrôle"
    return "Autre"


def tower_troop(player):
    return (player.get("supportCards") or [{}])[0]


def tower_from_max(player):
    troop = tower_troop(player)
    return troop["level"] - troop["maxLevel"] if "level" in troop and "maxLevel" in troop else None


def tower_life(player):
    """Vie restante des trois tours, de 0 à 100. Une tour détruite est absente de l'API."""
    king, princess = TOWERS.get(16 + (tower_from_max(player) or 0), TOWERS[16])
    total = min(1, (player.get("kingTowerHitPoints") or 0) / king)
    total += sum(min(1, hp / princess) for hp in player.get("princessTowersHitPoints") or [] if hp > 0)
    return total / 3 * 100


def margin_level(margin, won):
    """0 serré, 1 net, 2 écrasant."""
    if (margin > 0) != won or abs(margin) < TIGHT:
        return 0
    return 1 if abs(margin) < CLEAR else 2


def parse_time(text):
    return datetime.strptime(text, "%Y%m%dT%H%M%S.%fZ").replace(tzinfo=timezone.utc)


def session_ranks(rows):
    """rows : (heure, résultat) triés. Renvoie (rang, défaites d'affilée avant) par combat."""
    out, previous, rank, losses = [], None, 0, 0
    for time, result in rows:
        now = parse_time(time)
        if previous is None or now - previous > SESSION_BREAK:
            rank = losses = 0
        rank += 1
        out.append((rank, losses))
        losses = losses + 1 if result == "loss" else 0
        previous = now
    return out
