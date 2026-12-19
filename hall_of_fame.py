import os, time, requests

bosses = ["abyssal_sire", "alchemical_hydra", "araxxor"]  # Add any 70+ boss slugs here
for boss in bosses:
    r = requests.get(f"https://wiseoldman.net{os.environ['WOM_GROUP_ID']}/gained", params={"metric": boss, "period": "month", "limit": 3}, headers={"User-Agent": "ClanHallOfFame/1.0"}).json()
    time.sleep(3.2)
