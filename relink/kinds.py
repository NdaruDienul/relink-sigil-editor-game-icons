"""Groups for browsing. Character owners: The Outerhaven and Fextralife guides; Tweyen, Seofon and Sandalphon
were matched with the owners stored in the save."""
import core

_FAMILY = {
    "Fearless": "Gran / Djeeta", "Guardian's": "Katalina", "Helmsman's": "Rackam", "Mage's": "Io",
    "Veteran's": "Eugen", "Rose's": "Rosetta", "Phantasm's": "Ferry", "White Dragon's": "Lancelot", "Hero's": "Vane",
    "Lord's": "Percival", "Dragonslayer's": "Siegfried", "Holy Knight's": "Charlotta", "Swordmaster's": "Yodarha",
    "Butterfly's": "Narmaya", "Eternal Rage's": "Ghandagoza", "Founder's": "Cagliostro", "Crimson's": "Zeta",
    "Ebony's": "Vaseraga", "Versalis": "Id", "Supreme Primarch's": "Sandalphon", "Spirit Edge's": "Seofon",
    "Dark Huntress's": "Tweyen", "Gladiator's": "Gallanza", "Bladequeen's": "Maglielle", "Ultramarine's": "Beatrix",
    "Thunderwolf's": "Eustace", "Enchantress's": "Fraux", "The Black's": "Fediel"}
CHARACTER = {t: c for t in core.PAIRS for f, c in _FAMILY.items() if t.startswith(f + " ")}
ROSTER = {}
for _t, _c in CHARACTER.items():
    ROSTER.setdefault(_c, []).append(_t)
_BASIC = {"ATK", "HP", "Critical Hit Rate", "Stun Power"}
_ATTACK = set("""Enmity|Stamina|Critical Hit DMG|Tyranny|Life on the Line|DMG Cap|Linked Together|Supplementary DMG|Spartan Echo
|Charged Attack DMG|Quick Charge|Throw DMG|Overdrive Assassin|Break Assassin|Fatebreaker|Power Hungry|Dodge Payback|Less Is More
|Glass Cannon|War Elemental|Celestial Nyx|Celestial Lumen|Weak Point DMG|Celestial Terra|Celestial Ventus|Skilled Assault
|Combo Booster|Berserker Echo|Combo Finisher DMG|Lucky Charge|Concentrated Fire|Injury to Insult|Celestial Incendo|Celestial Aqua
|Head Start|Guard Payback|Super Ultimate Perfect Dodge|Berserker|Roll of the Die""".replace("\n", "").split("|"))


def group(t):
    return ("Character" if t in CHARACTER else "Basic stats" if t in _BASIC else "Attack" if t in _ATTACK
            else "Defense & support")
