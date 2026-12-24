exec(open('fetch.py').read().split('races=')[0])
for year in [2026,2025,2024,2023]:
 for race in fetch('sessions',year):
  if race.get('is_cancelled') or (year==2023 and race['location']=='Imola'):continue
  k=race['session_key']
  if year==2026:
   for n in ('session_result','laps','drivers','stints'):
    if not fetch(n,k):break
  fetch('race_control',k)

