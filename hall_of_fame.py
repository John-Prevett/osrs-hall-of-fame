import argparse
import os
import re
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import requests

parser = argparse.ArgumentParser(description="Generate Wise Old Man Hall of Fame report.")
parser.add_argument(
    "--dry-run",
    action="store_true",
    help="Print the formatted output to the terminal instead of posting to Discord."
)
args = parser.parse_args()

GROUP_ID = os.environ["WOM_GROUP_ID"]
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK", "")

if not args.dry_run and not WEBHOOK_URL:
    raise KeyError("DISCORD_WEBHOOK environment variable is required unless running with --dry-run.")

FALLBACK_BOSSES = [
    "abyssal_sire", "alchemical_hydra", "amoxliatl", "araxxor", "artio",
    "barrows_chests", "brutus", "bryophyta", "callisto", "calvarion", "cerberus",
    "chambers_of_xeric", "chambers_of_xeric_challenge_mode", "chaos_elemental",
    "chaos_fanatic", "commander_zilyana", "corporeal_beast", "crazy_archaeologist",
    "dagannoth_prime", "dagannoth_rex", "dagannoth_supreme", "deranged_archaeologist",
    "doom_of_mokhaiotl", "duke_sucellus", "general_graardor", "giant_mole",
    "grotesque_guardians", "hespori", "kalphite_queen", "king_black_dragon",
    "kraken", "kreearra", "kril_tsutsaroth", "lunar_chests", "mad_angel",
    "maggot_king", "mimic", "nex", "nightmare", "phosanis_nightmare", "obor",
    "phantom_muspah", "sarachnis", "scorpia", "scurrius", "shellbane_gryphon",
    "skotizo", "sol_heredit", "spindel", "tempoross", "the_gauntlet",
    "the_corrupted_gauntlet", "the_fractured_archive", "the_hueycoatl",
    "the_leviathan", "the_royal_titans", "the_whisperer", "theatre_of_blood",
    "theatre_of_blood_hard_mode", "thermonuclear_smoke_devil", "tombs_of_amascut",
    "tombs_of_amascut_expert", "tzkal_zuk", "tztok_jad", "vardorvis",
    "venenatis", "vetion", "vorkath", "wintertodt", "yama", "zalcano", "zulrah"
]

EXTRA_METRICS = [
    "collections_logged", "clue_scrolls_all", "clue_scrolls_beginner",
    "clue_scrolls_easy", "clue_scrolls_medium", "clue_scrolls_hard",
    "clue_scrolls_elite", "clue_scrolls_master"
]

CUSTOM_NAMES = {
    "chambers_of_xeric_challenge_mode": "Chambers of Xeric (CM)",
    "kreearra": "Kree'arra",
    "kril_tsutsaroth": "K'ril Tsutsaroth",
    "phosanis_nightmare": "Nightmare (Phosani's)",
    "the_corrupted_gauntlet": "Gauntlet (Corrupted)",
    "theatre_of_blood_hard_mode": "Theatre of Blood (HM)",
    "tombs_of_amascut_expert": "Tombs of Amascut (Expert)",
    "tzkal_zuk": "TzKal-Zuk",
    "tztok_jad": "TzTok-Jad",
    "collections_logged": "Collection Log Slots",
    "clue_scrolls_all": "Clue Scrolls (All)",
    "clue_scrolls_beginner": "Clue Scrolls (Beginner)",
    "clue_scrolls_easy": "Clue Scrolls (Easy)",
    "clue_scrolls_medium": "Clue Scrolls (Medium)",
    "clue_scrolls_hard": "Clue Scrolls (Hard)",
    "clue_scrolls_elite": "Clue Scrolls (Elite)",
    "clue_scrolls_master": "Clue Scrolls (Master)",
}

def get_display_title(metric):
    if metric in CUSTOM_NAMES:
        title = CUSTOM_NAMES[metric]
    else:
        title = re.sub(r"^the_", "", metric, flags=re.IGNORECASE)

        suffix_patterns = {
            r"_challenge_mode$": " (CM)",
            r"_hard_mode$": " (HM)",
            r"_expert$": " (Expert)",
            r"_corrupted$": " (Corrupted)",
            r"_awakened$": " (Awakened)",
        }

        suffix = ""
        for pattern, label in suffix_patterns.items():
            if re.search(pattern, title, flags=re.IGNORECASE):
                title = re.sub(pattern, "", title, flags=re.IGNORECASE)
                suffix = label
                break

        title = title.replace("_", " ").title() + suffix

    return re.sub(r"^the\s+", "", title, flags=re.IGNORECASE)

def update_hardcoded_list(new_bosses):
    try:
        with open(__file__, "r", encoding="utf-8") as f:
            content = f.read()
        formatted_items = ",\n    ".join(
            ", ".join(f'"{b}"' for b in new_bosses[i:i+5])
            for i in range(0, len(new_bosses), 5)
        )
        replacement = f"FALLBACK_BOSSES = [\n    {formatted_items}\n]"
        updated_content = re.sub(
            r"FALLBACK_BOSSES\s*=\s*\[.*?\]",
            replacement,
            content,
            count=1,
            flags=re.DOTALL
        )
        if updated_content != content:
            with open(__file__, "w", encoding="utf-8") as f:
                f.write(updated_content)
            print("Updated FALLBACK_BOSSES in hall_of_fame.py!")
    except Exception as e:
        print(f"Could not update hardcoded list: {e}")

def get_live_bosses():
    scheme = "https" + "://"
    raw_host = "raw." + "githubusercontent.com"
    repo_path = "/wise-old-man/wise-old-man/master/server/src/types/boss.ts"
    try:
        resp = requests.get(scheme + raw_host + repo_path, timeout=10)
        if resp.status_code == 200:
            match = re.search(r"BOSSES\s*=\s*\[(.*?)\]", resp.text, re.DOTALL)
            if match:
                parsed = re.findall(r"['\"]([a-z0-9_]+)['\"]", match.group(1))
                if len(parsed) >= 60:
                    print(f"Loaded {len(parsed)} bosses dynamically from WOM GitHub.")
                    if set(parsed) != set(FALLBACK_BOSSES):
                        update_hardcoded_list(parsed)
                    return parsed
    except Exception as e:
        print(f"Could not fetch live boss list, using fallback: {e}")
    return FALLBACK_BOSSES

def send_or_preview(chunk, chunk_num, is_dry_run):
    if is_dry_run:
        print(f"\n{'=' * 20} DISCORD MESSAGE #{chunk_num} ({len(chunk)} chars) {'=' * 20}\n")
        print(chunk)
    else:
        requests.post(WEBHOOK_URL, json={"content": chunk})
        time.sleep(1)

sorted_bosses = sorted(get_live_bosses(), key=lambda b: get_display_title(b).lower())
METRICS = sorted_bosses + EXTRA_METRICS
POINTS_BY_RANK = {1: 3, 2: 2, 3: 1}

headers = {"User-Agent": "ClanHallOfFameBot/1.0"}
scheme = "https" + "://"
domain = "api.wiseoldman.net"
path = "/v2/groups/" + GROUP_ID + "/gained"
url = scheme + domain + path

now = datetime.now(timezone.utc)
report_date = (now.replace(day=1) - timedelta(days=1)) if now.day <= 3 else now
header = f"# 🏆 Hall of Fame — {report_date.strftime('%B %Y')}"

category_sections = []
player_stats = defaultdict(lambda: {"points": 0, "firsts": 0, "seconds": 0, "thirds": 0})

for boss in METRICS:
    try:
        res = requests.get(
            url,
            params={"metric": boss, "period": "month", "limit": 3},
            headers=headers,
            timeout=15
        )
        if res.status_code == 200:
            data = res.json()
            valid_entries = [
                entry for entry in data
                if entry.get("data", {}).get("gained", 0) > 0
            ]
            valid_entries.sort(key=lambda x: x["data"]["gained"], reverse=True)
            top_three = valid_entries[:3]
            
            leaders = []
            for i, entry in enumerate(top_three, start=1):
                name = entry["player"]["displayName"]
                gained = entry["data"]["gained"]
                leaders.append(f"{i}. {name} ({gained:,})")
                
                player_stats[name]["points"] += POINTS_BY_RANK[i]
                if i == 1:
                    player_stats[name]["firsts"] += 1
                elif i == 2:
                    player_stats[name]["seconds"] += 1
                elif i == 3:
                    player_stats[name]["thirds"] += 1

            if leaders:
                boss_title = get_display_title(boss)
                category_sections.append(f"**{boss_title}**\n" + "\n".join(leaders))
    except Exception as e:
        print(f"Error fetching {boss}: {e}")
    
    time.sleep(3.2)

sections = [header]

if player_stats:
    ranked_players = sorted(
        player_stats.items(),
        key=lambda item: (item[1]["points"], item[1]["firsts"], item[1]["seconds"]),
        reverse=True
    )[:3]
    mvp_lines = [
        f"{i}. **{name}** — {stats['points']} pts ({stats['firsts']}x 🥇, {stats['seconds']}x 🥈, {stats['thirds']}x 🥉)"
        for i, (name, stats) in enumerate(ranked_players, start=1)
    ]
    sections.append("**👑 Overall Monthly MVPs**\n" + "\n".join(mvp_lines))

    medal_lines = []
    for medal_key, label in [
        ("firsts", "🥇 Most 1st Places"),
        ("seconds", "🥈 Most 2nd Places"),
        ("thirds", "🥉 Most 3rd Places"),
    ]:
        max_count = max(stats[medal_key] for stats in player_stats.values())
        if max_count > 0:
            winners = [
                f"**{name}**" for name, stats in sorted(player_stats.items())
                if stats[medal_key] == max_count
            ]
            medal_lines.append(f"{label}: {', '.join(winners)} ({max_count})")
    if medal_lines:
        sections.append("**🎖️ Medal Leaders**\n" + "\n".join(medal_lines))

if category_sections:
    sections.extend(category_sections)
else:
    sections.append("No activity recorded for this period.")

message_chunk = ""
chunk_count = 1
for section in sections:
    if len(message_chunk) + len(section) + 2 > 1900:
        send_or_preview(message_chunk, chunk_count, args.dry_run)
        chunk_count += 1
        message_chunk = section
    else:
        message_chunk = f"{message_chunk}\n\n{section}" if message_chunk else section

if message_chunk:
    send_or_preview(message_chunk, chunk_count, args.dry_run)
