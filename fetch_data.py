# Pulls trending movies, the most popular movies on each US streaming service,
# and a set of themed collections from TMDB. Reads the token from the TMDB_TOKEN environment variable.
import os, re, json, urllib.request, urllib.parse, datetime
from concurrent.futures import ThreadPoolExecutor
T = "".join(os.environ["TMDB_TOKEN"].split())
H = {"Authorization": "Bearer " + T, "accept": "application/json"}
import time
def get(path):
    for t in range(4):
        try:
            req = urllib.request.Request("https://api.themoviedb.org/3" + path, headers=H)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:
            if t == 3: raise
            time.sleep(1 + t)
def kw(q):
    r = get("/search/keyword?query=" + urllib.parse.quote(q))["results"]
    return r[0]["id"] if r else None
PROV = {8: "N", 9: "P", 337: "D", 1899: "M", 15: "H", 350: "A", 386: "K", 531: "R", 73: "T", 300: "U", 207: "O", 43: "Z", 526: "C", 258: "F", 99: "S", 235: "Y"}

def trending(window):
    ids = []
    for p in range(1, 6):
        ids += [m["id"] for m in get("/trending/movie/%s?language=en-US&page=%d" % (window, p))["results"]]
    return ids
day, week = trending("day"), trending("week")
drank = {m: i + 1 for i, m in enumerate(day)}
wrank = {m: i + 1 for i, m in enumerate(week)}

sr = {}
catalog = set()
for pid, code in PROV.items():
    res = []
    for p in range(1, 9):
        res += get("/discover/movie?language=en-US&watch_region=US&with_watch_providers=%d&with_watch_monetization_types=flatrate%%7Cfree%%7Cads&sort_by=popularity.desc&page=%d" % (pid, p))["results"]
    for i, m in enumerate(res):
        catalog.add(m["id"])
        if i < 30: sr.setdefault(m["id"], {})[code] = i + 1

B = "&include_adult=false&language=en-US"
COLLS = [
 ("80s", "The 80s", "Big hair, bigger movies.", "primary_release_date.gte=1980-01-01&primary_release_date.lte=1989-12-31&vote_count.gte=2000&sort_by=popularity.desc"),
 ("90s", "The 90s", "Rewind to the video store era.", "primary_release_date.gte=1990-01-01&primary_release_date.lte=1999-12-31&vote_count.gte=2000&sort_by=popularity.desc"),
 ("y1983", "Top movies of 1983", "One year, the best of it.", "primary_release_year=1983&vote_count.gte=500&sort_by=vote_average.desc"),
 ("y1999", "Top movies of 1999", "Maybe the best year in movies.", "primary_release_year=1999&vote_count.gte=1000&sort_by=vote_average.desc"),
 ("spooky", "Spooky but PG", "Scares the whole family can handle.", "with_genres=27&certification_country=US&certification.lte=PG&vote_count.gte=300&sort_by=popularity.desc"),
 ("family", "Family movie night", "Something everyone agrees on.", "with_genres=10751&certification_country=US&certification.lte=PG&vote_count.gte=2000&sort_by=popularity.desc"),
 ("laugh", "Laugh out loud", "Comedies that hold up.", "with_genres=35&vote_count.gte=3000&vote_average.gte=7&sort_by=popularity.desc"),
 ("gems", "Hidden gems", "Great movies hardly anyone has seen.", "vote_average.gte=7.5&vote_count.gte=300&vote_count.lte=1500&sort_by=vote_average.desc"),
 ("mind", "Mind benders", "Movies you will argue about afterward.", "with_genres=878,9648&vote_average.gte=7&vote_count.gte=2000&sort_by=popularity.desc"),
 ("date", "Date night", "Romance that is not cheesy.", "with_genres=10749&vote_average.gte=7&vote_count.gte=2000&sort_by=popularity.desc"),
 ("adultanim", "Animation for grown-ups", "Not just for kids.", "with_genres=16&certification_country=US&certification.gte=PG-13&vote_count.gte=300&sort_by=popularity.desc"),
 ("short", "Under 90 minutes", "Short and sweet.", "with_runtime.gte=60&with_runtime.lte=90&vote_average.gte=7&vote_count.gte=1500&sort_by=popularity.desc"),
 ("true", "Based on a true story", "Crazier because it happened.", "with_keywords=KW:based on a true story&vote_count.gte=2000&sort_by=popularity.desc"),
 ("heist", "Heist night", "Plans, crews and things going wrong.", "with_keywords=KW:heist&vote_count.gte=1000&sort_by=popularity.desc"),
 ("cult", "Cult classics", "Weird, loved and quotable.", "with_keywords=KW:cult film&vote_count.gte=500&sort_by=popularity.desc"),
 ("road", "Road trip", "Buckle up.", "with_keywords=KW:road trip&vote_count.gte=500&sort_by=popularity.desc"),
 ("space", "Out of this world", "Space, ships and the unknown.", "with_keywords=KW:space&vote_count.gte=2000&sort_by=popularity.desc"),
 ("book", "Page to screen", "Movies based on books.", "with_keywords=KW:based on novel or book&vote_count.gte=3000&sort_by=popularity.desc"),
]
OSCAR = [("Gladiator",2000),("A Beautiful Mind",2001),("Chicago",2002),("The Lord of the Rings: The Return of the King",2003),("Million Dollar Baby",2004),("Crash",2004),("The Departed",2006),("No Country for Old Men",2007),("Slumdog Millionaire",2008),("The Hurt Locker",2008),("The King's Speech",2010),("The Artist",2011),("Argo",2012),("12 Years a Slave",2013),("Birdman or (The Unexpected Virtue of Ignorance)",2014),("Spotlight",2015),("Moonlight",2016),("The Shape of Water",2017),("Green Book",2018),("Parasite",2019),("Nomadland",2020),("CODA",2021),("Everything Everywhere All at Once",2022),("Oppenheimer",2023),("Anora",2024)]

pname = {}
coll_ids = {}   # collection id -> [movie ids]
colls_out = []
for cid, name, blurb, q in COLLS:
    try:
        q = re.sub(r"KW:([^&]+)", lambda m: str(kw(m.group(1))), q)
        if "None" in q: continue
        res = (get("/discover/movie?" + q + B)["results"] + get("/discover/movie?" + q + B + "&page=2")["results"])[:40]
        if res:
            coll_ids[cid] = [m["id"] for m in res]
            colls_out.append({"id": cid, "name": name, "blurb": blurb})
    except Exception as e:
        print("skip", cid, e)
ids = []
for title, y in OSCAR:
    for yy in (y, y + 1, y - 1):
        try:
            r = get("/search/movie?query=" + urllib.parse.quote(title) + "&primary_release_year=%d" % yy + B)["results"]
        except Exception:
            r = []
        if r:
            ids.append(r[0]["id"]); break
if ids:
    coll_ids["oscar"] = ids
    colls_out.append({"id": "oscar", "name": "Best Picture winners", "blurb": "Every winner from the 2001 to 2025 Academy Awards."})

CULT = [("The Rocky Horror Picture Show",1975),("The Big Lebowski",1998),("Office Space",1999),("Donnie Darko",2001),("Fight Club",1999),("Monty Python and the Holy Grail",1975),("The Princess Bride",1987),("Repo Man",1984),("Heathers",1988),("Evil Dead II",1987),("The Evil Dead",1981),("Re-Animator",1985),("Big Trouble in Little China",1986),("They Live",1988),("The Warriors",1979),("Dazed and Confused",1993),("Clerks",1994),("Pulp Fiction",1994),("Reservoir Dogs",1992),("Napoleon Dynamite",2004),("Rushmore",1998),("Pee-wee's Big Adventure",1985),("Ghost World",2001),("Withnail & I",1987),("Labyrinth",1986),("The Dark Crystal",1982),("Time Bandits",1981),("Brazil",1985),("Blade Runner",1982),("The Thing",1982),("Videodrome",1983),("Eraserhead",1977),("Pink Flamingos",1972),("Harold and Maude",1971),("A Clockwork Orange",1971),("Rocky Horror Picture Show",1975),("Withnail and I",1987),("Spaceballs",1987),("Airplane!",1980),("This Is Spinal Tap",1984),("Caddyshack",1980),("Wet Hot American Summer",2001),("Hot Fuzz",2007),("Shaun of the Dead",2004),("Scott Pilgrim vs. the World",2010),("Idiocracy",2006),("Tank Girl",1995),("The Crow",1994),("Army of Darkness",1992),("Showgirls",1995),("Mars Attacks!",1996),("Gremlins",1984),("The Goonies",1985),("Beetlejuice",1988),("Hackers",1995),("Boondock Saints",1999),("Strange Brew",1983),("Wayne's World",1992),("Bill & Ted's Excellent Adventure",1989),("Fast Times at Ridgemont High",1982),("Sixteen Candles",1984),("Ferris Bueller's Day Off",1986),("Better Off Dead",1985),("Weird Science",1985),("Heavy Metal",1981),("Tremors",1990),("Waiting for Guffman",1996),("Best in Show",2000),("Zoolander",2001),("Anchorman: The Legend of Ron Burgundy",2004),("Hocus Pocus",1993),("Escape from New York",1981),("Barbarella",1968),("Dr. Strangelove or: How I Learned to Stop Worrying and Love the Bomb",1964),("D.E.B.S.",2004),("Jawbreaker",1999),("Cry-Baby",1990),("Serial Mom",1994),("Hairspray",1988),("Mystery Science Theater 3000: The Movie",1996),("Buckaroo Banzai",1984),("Flash Gordon",1980),("Rocketeer",1991),("Phantasm",1979),("Suspiria",1977),("Dawn of the Dead",1978),("Night of the Living Dead",1968),("Carnival of Souls",1962)]
cids = []
for title, y in CULT:
    for yy in (y, y + 1, y - 1):
        try:
            r = get("/search/movie?query=" + urllib.parse.quote(title) + "&primary_release_year=%d" % yy + B)["results"]
        except Exception:
            r = []
        if r:
            if r[0]["id"] not in cids: cids.append(r[0]["id"])
            break
if len(cids) >= 10:
    coll_ids["cult"] = cids
    colls_out[:] = [x for x in colls_out if x["id"] != "cult"]
    colls_out.append({"id": "cult", "name": "Cult classics", "blurb": "Weird, loved and quotable."})

PEOPLE = [("Bill Murray","Bill Murray day","From Ghostbusters to Groundhog Day."),("Harold Ramis","Harold Ramis day","The writer, director and funny guy behind your favorites."),("John Hughes","John Hughes day","Sixteen Candles and the whole teenage 80s."),("Eddie Murphy","Eddie Murphy day","Fast, loud and endlessly quotable."),("Tom Hanks","Tom Hanks day","America's favorite everyman."),("Harrison Ford","Harrison Ford day","Whips, blasters and scowls."),("Michael J. Fox","Michael J. Fox day","Back to the Future and beyond."),("Steve Martin","Steve Martin day","Wild and a little bit wise."),("Robin Williams","Robin Williams day","Pure joy and the occasional gut punch."),("Billy Crystal","Billy Crystal day","City Slickers and more."),("Jim Carrey","Jim Carrey day","Rubber face, big heart."),("Arnold Schwarzenegger","Arnold day","Big action, bigger one-liners."),("Meryl Streep","Meryl Streep day","Pick any year, she is great in it."),("Denzel Washington","Denzel day","Cool, serious and always worth it.")]
for nm, title, blurb in PEOPLE:
    try:
        pr = get("/search/person?query=" + urllib.parse.quote(nm))["results"]
        if not pr: continue
        res = get("/discover/movie?with_people=%d&sort_by=vote_count.desc&vote_count.gte=300" % pr[0]["id"] + B)["results"][:40]
        if len(res) >= 6:
            cid = "p" + str(pr[0]["id"])
            coll_ids[cid] = [m["id"] for m in res]
            pname[cid] = nm
            colls_out.append({"id": cid, "name": title, "blurb": blurb})
    except Exception as e:
        print("skip", nm, e)
classics = []
for lo, hi, vc, pg in ((1960,1969,500,6),(1970,1979,400,12),(1980,1989,200,30),(1990,1999,200,30),(2000,2009,500,16),(2010,2019,1500,10)):
    for p in range(1, pg + 1):
        try:
            classics += [m["id"] for m in get("/discover/movie?primary_release_date.gte=%d-01-01&primary_release_date.lte=%d-12-31&vote_count.gte=%d&sort_by=popularity.desc&page=%d" % (lo, hi, vc, p) + B)["results"]]
        except Exception as e:
            print("skip page", lo, p, e)
MUST = ["Don't Tell Mom the Babysitter's Dead|1991","Uncle Buck|1989","Adventures in Babysitting|1987","Parenthood|1989","Big Business|1988","Dutch|1991","Home Alone|1990","Weekend at Bernie's|1989","Ferris Bueller's Day Off|1986","Better Off Dead|1985","Can't Buy Me Love|1987","Pretty in Pink|1986","The Breakfast Club|1985","Sixteen Candles|1984","Planes, Trains and Automobiles|1987","National Lampoon's Vacation|1983","Caddyshack|1980","Stripes|1981","Ghostbusters|1984","Groundhog Day|1993","City Slickers|1991","Wayne's World|1992","Dazed and Confused|1993","Clueless|1995","Mrs. Doubtfire|1993","Sister Act|1992","Hot Shots!|1991","Naked Gun|1988","Airplane!|1980","Spaceballs|1987","Three Amigos|1986","The Goonies|1985","Gremlins|1984","Stand by Me|1986","Teen Wolf|1985","Mannequin|1987","Overboard|1987","Twins|1988","Kindergarten Cop|1990","Problem Child|1990","Look Who's Talking|1989","Honey, I Shrunk the Kids|1989"]
must_ids = []
for ent in MUST:
    t, y = ent.split("|")
    try:
        r = get("/search/movie?query=%s&year=%s&language=en-US" % (urllib.parse.quote(t), y))["results"]
        if r: must_ids.append(r[0]["id"])
        else: print("not found", t)
    except Exception as e:
        print("skip must", t, e)

inc = {}
for cid, l in coll_ids.items():
    for m in l: inc.setdefault(m, []).append(cid)
theat = {}
for kind, flag in (("now_playing", 1), ("upcoming", 2)):
    for pg in (1, 2, 3):
        try:
            for m in get("/movie/%s?region=US&page=%d" % (kind, pg) + B)["results"]:
                rd = m.get("release_date") or ""
                lo = (datetime.date.today() - datetime.timedelta(days=150)).isoformat() if flag == 1 else datetime.date.today().isoformat()
                if m.get("poster_path") and rd >= lo and m["id"] not in theat: theat[m["id"]] = flag
        except Exception as e:
            print("skip", kind, pg, e)
allids = list(dict.fromkeys(list(theat) + day[:20] + list(catalog) + classics + must_ids + [m for l in coll_ids.values() for m in l]))

def build(mid):
    d = get("/movie/%d?language=en-US&append_to_response=videos,watch/providers,credits,release_dates" % mid)
    prov = d.get("watch/providers", {}).get("results", {}).get("US", {})
    svs = []
    for p in prov.get("flatrate", []) + prov.get("free", []) + prov.get("ads", []):
        c = PROV.get(p["provider_id"])
        if c and c not in svs: svs.append(c)
    known = set(PROV)
    ot, rb = [], []
    for p in prov.get("flatrate", []) + prov.get("free", []) + prov.get("ads", []):
        if p["provider_id"] not in known and p["provider_name"] not in ot: ot.append(p["provider_name"])
    for p in prov.get("rent", []) + prov.get("buy", []):
        if p["provider_name"] not in rb: rb.append(p["provider_name"])
    cr = ""
    for r in d.get("release_dates", {}).get("results", []):
        if r.get("iso_3166_1") == "US":
            for x in r.get("release_dates", []):
                if x.get("certification"): cr = x["certification"]; break
    cred = d.get("credits", {})
    dr = [c["name"] for c in cred.get("crew", []) if c.get("job") == "Director"][:2]
    cast = [c["name"] for c in cred.get("cast", [])][:6]
    vids = [v for v in d.get("videos", {}).get("results", []) if v["site"] == "YouTube" and v["type"] == "Trailer"]
    vids.sort(key=lambda v: (not v.get("official", False), v["published_at"]))
    return {
        "id": mid, "t": d["title"], "y": int((d.get("release_date") or "0")[:4] or 0),
        "rt": d.get("runtime") or 0, "g": [g["name"] for g in d.get("genres", [])][:3],
        "sv": svs, "sr": sr.get(mid, {}), "c": inc.get(mid, []),
        "rank": drank.get(mid, 0), "wk": wrank.get(mid, 0),
        "pop": round(d.get("popularity", 0)), "va": round(d.get("vote_average", 0), 1),
        "syn": d.get("overview", ""), "yt": vids[0]["key"] if vids else "",
        "poster": d.get("poster_path") or "",
        "ot": ot[:6], "rb": rb[:9], "cr": cr, "wl": prov.get("link", ""), "dir": dr, "cast": cast, "cs": [c["name"] for c in cred.get("cast", [])][6:20]
    }
def safe(mid):
    try: return build(mid)
    except Exception as e:
        print("skip", mid, e); return None
with ThreadPoolExecutor(12) as ex:
    out = [m for m in ex.map(safe, allids) if m]
RULES = {
    "spooky": lambda m: "Horror" in m["g"] and m["cr"] in ("G", "PG", "PG-13") and m["va"] >= 6,
    "laugh": lambda m: "Comedy" in m["g"] and not ({"Drama", "Thriller", "Crime", "War", "Horror"} & set(m["g"])) and m["va"] >= 6.8,
    "date": lambda m: "Romance" in m["g"] and not ({"Horror", "Thriller", "Crime", "War", "Science Fiction"} & set(m["g"])) and m["va"] >= 6.8,
    "short": lambda m: 60 <= m["rt"] <= 90 and m["va"] >= 7,
}
for cid, fn in RULES.items():
    ids = {m["id"] for m in sorted([m for m in out if m["poster"] and fn(m)], key=lambda m: -m["pop"])[:60]}
    if len(ids) >= 10:
        for m in out:
            m["c"] = [c for c in m["c"] if c != cid] + ([cid] if m["id"] in ids else [])
for x in colls_out:
    if x["id"] == "spooky": x["name"] = "Spooky but not gory"; x["blurb"] = "Horror rated PG-13 or lower."

def txt(m): return (m["t"] + " " + m["syn"]).lower()
def has(m, *w): return any(x in txt(m) for x in w)
def gs(m, *g): return all(x in m["g"] for x in g)
THEMES = [
 ("t_anim", "Feel-good animation", "Cartoons that work for any age.", lambda m: "Animation" in m["g"] and m["cr"] in ("G","PG") and m["va"] >= 7),
 ("t_scary", "Properly scary", "Horror that actually delivers.", lambda m: "Horror" in m["g"] and m["va"] >= 6.8),
 ("t_slow", "Slow-burn thrillers", "Tension that builds and builds.", lambda m: "Thriller" in m["g"] and m["rt"] >= 115 and m["va"] >= 7.3),
 ("t_war", "War stories", "Courage, loss and survival.", lambda m: "War" in m["g"] and m["va"] >= 7),
 ("t_west", "Saddle up", "Westerns old and new.", lambda m: "Western" in m["g"] and m["va"] >= 6.8),
 ("t_music", "Musical night", "Sing along or just listen.", lambda m: "Music" in m["g"] and m["va"] >= 6.8),
 ("t_crime", "Crime sagas", "Cops, crooks and everything between.", lambda m: "Crime" in m["g"] and "Drama" in m["g"] and m["va"] >= 7.5),
 ("t_myst", "Whodunits", "Who did it? Keep guessing.", lambda m: "Mystery" in m["g"] and m["va"] >= 7),
 ("t_hist", "History comes alive", "Real times and places.", lambda m: "History" in m["g"] and m["va"] >= 7),
 ("t_doc", "Documentary night", "True stories, real people.", lambda m: "Documentary" in m["g"]),
 ("t_fant", "Fantasy escape", "Magic, quests and other worlds.", lambda m: "Fantasy" in m["g"] and m["va"] >= 7),
 ("t_hero", "Superhero night", "Capes, masks and big fights.", lambda m: has(m, "superhero", "super hero", "super-hero")),
 ("t_xmas", "Christmas movies", "Cozy, silly and festive.", lambda m: has(m, "christmas", "santa claus", "north pole")),
 ("t_hall", "Halloween night", "Witches, ghosts and haunted houses.", lambda m: has(m, "halloween", "witch", "haunted", "ghost")),
 ("t_sport", "Sports stories", "Underdogs, coaches and big games.", lambda m: has(m, "coach", "championship", "boxer", "boxing", "football", "baseball", "basketball", "hockey")),
 ("t_short_c", "Quick laughs", "Comedies under 100 minutes.", lambda m: "Comedy" in m["g"] and 60 <= m["rt"] <= 100 and m["va"] >= 6.5),
 ("t_epic", "Settle in for an epic", "Over two and a half hours, worth every minute.", lambda m: m["rt"] >= 150 and m["va"] >= 7.5),
 ("t_teen", "High school days", "Lockers, crushes and bad decisions.", lambda m: has(m, "high school", "teenager", "prom")),
 ("t_pets", "Dogs, cats and friends", "Animals steal the show.", lambda m: has(m, " dog", "puppy", " cat ", "kitten") and m["va"] >= 6.5),
 ("t_zomb", "Zombie night", "Brains optional.", lambda m: has(m, "zombie", "undead", "outbreak")),
 ("t_alien", "They came from somewhere", "Aliens, visitors and first contact.", lambda m: has(m, "alien", "extraterrestrial", "invasion")),
 ("t_vamp", "Vampires and monsters", "Fangs, fur and fear.", lambda m: has(m, "vampire", "werewolf", "monster", "creature")),
 ("t_time", "Time travel", "Past, future and paradoxes.", lambda m: has(m, "time travel", "time machine", "back in time", "time loop")),
 ("t_robot", "Robots and AI", "Machines that think.", lambda m: has(m, "robot", "artificial intelligence", "android", "a.i.")),
 ("t_pirate", "Pirates and treasure", "Sail, scheme and swashbuckle.", lambda m: has(m, "pirate", "treasure", "buccaneer")),
 ("t_spy", "Spies and secrets", "Double agents and close calls.", lambda m: has(m, " spy", "espionage", "secret agent", "cia ", "mi6", "assassin")),
 ("t_prison", "Behind bars", "Escapes and hard time.", lambda m: has(m, "prison", "inmate", "escape from")),
 ("t_court", "Courtroom drama", "Lawyers, juries and verdicts.", lambda m: has(m, "lawyer", "attorney", "trial", "courtroom")),
 ("t_town", "Small town stories", "Everybody knows everybody.", lambda m: has(m, "small town", "small-town")),
 ("t_romcom", "Rom-coms", "Meet cute, mess up, make up.", lambda m: gs(m, "Romance", "Comedy") and m["va"] >= 6.5),
 ("t_winter", "Snowed in", "Cold outside, warm inside.", lambda m: has(m, "snow", "winter", "blizzard", "ski ")),
 ("t_drama", "Rainy day dramas", "Critics and fans both love these.", lambda m: "Drama" in m["g"] and m["va"] >= 8),
 ("t_under", "Underdog stories", "Nobody believed in them.", lambda m: has(m, "underdog", "against all odds", "unlikely")),
 ("t_rev", "Revenge", "Payback time.", lambda m: has(m, "revenge", "avenge", "vengeance")),
 ("t_murder", "Murder most foul", "Detectives and dark secrets.", lambda m: has(m, "murder", "serial killer", "detective") and ("Mystery" in m["g"] or "Crime" in m["g"] or "Thriller" in m["g"])),
 ("t_heart", "Bring tissues", "Romantic dramas that get you.", lambda m: gs(m, "Drama", "Romance") and m["va"] >= 7),
 ("t_edge", "Edge of your seat", "Pulse-pounding thrillers.", lambda m: "Thriller" in m["g"] and m["va"] >= 7),
 ("t_mob", "Mob stories", "Family, loyalty and trouble.", lambda m: has(m, "mafia", "mob boss", "gangster", "organized crime", "crime family")),
 ("t_race", "Fast cars", "Racing, chases and engines.", lambda m: has(m, "racing", "race car", "street race", "driver")),
 ("t_surv", "Survival", "Stranded and fighting to get home.", lambda m: has(m, "survive", "stranded", "wilderness", "shipwreck", "desert island")),
 ("t_age", "Coming of age", "Growing up, one summer at a time.", lambda m: has(m, "coming of age", "coming-of-age", "growing up")),
 ("t_action", "Friday night action", "Big, fast and under two hours.", lambda m: "Action" in m["g"] and m["rt"] <= 120 and m["va"] >= 7),
 ("t_fresh", "Fresh this year", "Recent releases worth your time.", lambda m: m["y"] >= 2025 and m["va"] >= 7),
 ("t_old", "Before 1970", "Black-and-white and early color classics.", lambda m: m["y"] < 1970 and m["va"] >= 7.5),
 ("t_70s", "Gritty 70s", "Raw, daring and unpolished.", lambda m: 1970 <= m["y"] <= 1979 and m["va"] >= 7.5),
 ("t_kids", "Safe for little ones", "G-rated and gentle.", lambda m: m["cr"] == "G" and m["va"] >= 6.5),
 ("t_twist", "Twist endings", "You will not see it coming.", lambda m: has(m, "twist", "secret identity", "not what it seems")),
 ("t_island", "Escape somewhere", "Beaches, islands and getaways.", lambda m: has(m, "island", "vacation", "beach", "resort")),
 ("t_heist2", "Con artists", "Schemes, scams and swindlers.", lambda m: has(m, "con artist", "swindl", "scam", "grifter", "fraud")),
 ("t_gen", "Generations", "Families, parents and growing old.", lambda m: has(m, "grandfather", "grandmother", "grandmother", "father and son", "mother and daughter")),
 ("t_dance", "Dance movies", "Feet that can't stop.", lambda m: has(m, "dance", "dancer", "ballet")),
 ("t_food", "Food on screen", "Chefs, kitchens and feasts.", lambda m: has(m, "chef", "restaurant", "cooking", "bakery")),
 ("t_art", "Art and artists", "Painters, writers and creators.", lambda m: has(m, "painter", "artist", "novelist", "writer", "poet")),
 ("t_dist", "Dystopia", "Bad futures, worse governments.", lambda m: has(m, "dystopia", "post-apocalyptic", "totalitarian", "apocalypse")),
]
for cid, name, blurb, fn in THEMES:
    ids = {m["id"] for m in sorted([m for m in out if m["poster"] and fn(m)], key=lambda m: -m["pop"])[:40]}
    if len(ids) >= 8:
        for m in out:
            if m["id"] in ids: m["c"].append(cid)
        colls_out.append({"id": cid, "name": name, "blurb": blurb})
# people days built from the catalog itself
cnt = {}
for m in out:
    for n in set(m["dir"] + m["cast"][:5]):
        cnt.setdefault(n, []).append(m)
have = set(pname.values())
ranked = sorted([(n, l) for n, l in cnt.items() if len(l) >= 9 and n not in have], key=lambda x: -len(x[1]))[:70]
for n, l in ranked:
    cid = "q" + re.sub(r"[^a-z0-9]", "", n.lower())
    for m in sorted(l, key=lambda m: -m["pop"])[:30]: m["c"].append(cid)
    colls_out.append({"id": cid, "name": n + " day", "blurb": "Movies with " + n + "."})
for m in out:
    m["th"] = theat.get(m["id"], 0)
for m in out:
    m["pp"] = [pname[c] for c in m["c"] if c in pname and pname[c] not in m["dir"] and pname[c] not in m["cast"]]
out.sort(key=lambda m: -m["pop"])
json.dump({"updated": datetime.datetime.now().isoformat(timespec="minutes"), "collections": colls_out, "movies": out},
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json"), "w"))
print("ok", len(out), "movies,", len(colls_out), "collections,", sum(1 for x in out if x["sv"]), "streaming now,", sum(1 for x in out if x["yt"]), "trailers")
