# Pulls books from Open Library (free, open data) and writes data.json next to this file.
# No key needed. Run it from Terminal:  python3 fetch_books.py
import os, re, json, time, urllib.request, urllib.parse, datetime
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "pageturn/1.0 (dcollierphoto@gmail.com)", "accept": "application/json"}
BASE = "https://openlibrary.org"
FIELDS = "key,title,author_name,first_publish_year,cover_i,ratings_average,ratings_count,want_to_read_count,already_read_count,number_of_pages_median,subject,ebook_access"


def get(path):
    for t in range(5):
        try:
            req = urllib.request.Request(BASE + path, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except Exception as e:
            if t == 4:
                raise
            time.sleep(2 + 3 * t)


def search(q, sort="readinglog", limit=60):
    path = "/search.json?q=%s&fields=%s&sort=%s&limit=%d&lang=en" % (urllib.parse.quote(q), FIELDS, sort, limit)
    time.sleep(0.4)
    try:
        return get(path).get("docs", [])
    except Exception as e:
        print("skip search", q[:50], e)
        return []


EN = " language:eng"
docs = {}      # olid -> doc
origin = {}    # olid -> set of tag names from the query that found it
colls = {}     # collection id -> [olid]
coll_meta = []


def add(doc_list, tag=None, cid=None, need=True):
    out = []
    for d in doc_list:
        if not d.get("cover_i") or not d.get("title") or not d.get("author_name"):
            continue
        if need and (d.get("ratings_count", 0) < 20 and d.get("want_to_read_count", 0) < 300):
            continue
        olid = d["key"].split("/")[-1]
        docs.setdefault(olid, d)
        if tag:
            origin.setdefault(olid, set()).add(tag)
        out.append(olid)
    if cid is not None:
        colls[cid] = out
    return out


# ---- main shelves by kind
KINDS = [
    ("Fantasy", 'subject:"fantasy"'), ("Science Fiction", 'subject:"science fiction"'),
    ("Mystery", 'subject:"mystery and detective stories"'), ("Thriller", 'subject:"thriller"'),
    ("Romance", 'subject:"romance"'), ("Horror", 'subject:"horror"'),
    ("Historical", 'subject:"historical fiction"'), ("Biography", 'subject:"biography"'),
    ("History", 'subject:"history"'), ("Self-help", 'subject:"self-help"'),
    ("Business", 'subject:"business"'), ("Humor", 'subject:"humor"'),
    ("Young adult", 'subject:"young adult fiction"'), ("Classics", 'subject:"classic literature"'),
    ("Adventure", 'subject:"adventure"'), ("Crime", 'subject:"crime"'),
    ("Psychology", 'subject:"psychology"'), ("Science", 'subject:"science"'),
    ("Philosophy", 'subject:"philosophy"'), ("Memoir", 'subject:"memoirs"'),
]
for tag, q in KINDS:
    add(search(q + EN, "readinglog", 70), tag)
    add(search(q + EN + " ratings_count:[100 TO *]", "rating", 30), tag)

# ---- ideas / collections: (id, name, blurb, query, sort, limit)
IDEAS = [
    ("classics", "Timeless classics", "Old books that are still worth it.", "first_publish_year:[1800 TO 1949] ratings_count:[100 TO *]", "readinglog", 40),
    ("short", "Under 220 pages", "Short and satisfying.", "number_of_pages_median:[60 TO 220] ratings_average:[4 TO *] ratings_count:[150 TO *]", "readinglog", 40),
    ("gems", "Hidden gems", "Loved by the people who found them.", "ratings_average:[4.4 TO *] ratings_count:[40 TO 400]", "rating", 40),
    ("b80s", "The 80s", "Pages from the decade of big hair.", "first_publish_year:[1980 TO 1989] ratings_count:[100 TO *]", "readinglog", 40),
    ("b90s", "The 90s", "Before everything was on a phone.", "first_publish_year:[1990 TO 1999] ratings_count:[100 TO *]", "readinglog", 40),
    ("y1983", "Books of 1983", "One year, the best of it.", "first_publish_year:1983 ratings_count:[20 TO *]", "rating", 30),
    ("y1999", "Books of 1999", "Maybe the best year.", "first_publish_year:1999 ratings_count:[20 TO *]", "rating", 30),
    ("dystopia", "Dystopian worlds", "Futures you hope never happen.", 'subject:"dystopias"', "readinglog", 40),
    ("time", "Time travel", "Back and forward.", 'subject:"time travel"', "readinglog", 40),
    ("dragons", "Dragons", "Fire, wings and quests.", 'subject:"dragons"', "readinglog", 40),
    ("cozy", "Cozy mysteries", "Tea, small towns and gentle crimes.", 'subject:"cozy mysteries"', "readinglog", 40),
    ("truecrime", "True crime", "Real cases, strange turns.", 'subject:"true crime"', "readinglog", 40),
    ("space", "Out of this world", "Space, ships and the unknown.", 'subject:"space flight" OR subject:"space opera"', "readinglog", 40),
    ("survival", "Survival", "Against the odds.", 'subject:"survival"', "readinglog", 40),
    ("ghost", "Ghost stories", "Lights on, please.", 'subject:"ghost stories"', "readinglog", 40),
    ("war", "War stories", "Courage and cost.", 'subject:"world war, 1939-1945" OR subject:"war stories"', "readinglog", 40),
    ("sports", "Sports", "Games, grit and glory.", 'subject:"sports"', "readinglog", 40),
    ("movies", "Made into movies", "Read it before or after you watch it.", 'subject:"film and video adaptations" OR subject:"motion pictures"', "readinglog", 40),
    ("ya", "Young adult favorites", "Not just for teenagers.", 'subject:"young adult fiction" ratings_count:[200 TO *]', "rating", 40),
    ("habits", "Change your habits", "Small moves, big results.", 'subject:"self-help" ratings_count:[200 TO *]', "rating", 40),
]
for cid, name, blurb, q, sort, lim in IDEAS:
    got = add(search(q + EN, sort, lim), None, cid, need=False)
    if len(got) >= 8:
        coll_meta.append({"id": cid, "name": name, "blurb": blurb})
    else:
        colls.pop(cid, None)

AUTHORS = ["Stephen King", "Agatha Christie", "Douglas Adams", "Terry Pratchett", "Michael Crichton", "Jane Austen",
           "Roald Dahl", "Neil Gaiman", "Kurt Vonnegut", "Ray Bradbury", "Maya Angelou", "Malcolm Gladwell",
           "Brandon Sanderson", "Haruki Murakami", "Toni Morrison", "J. R. R. Tolkien", "Dr. Seuss", "George Orwell",
           "Mark Twain", "Sir Arthur Conan Doyle", "Isaac Asimov", "Bill Bryson", "Colleen Hoover", "John Grisham"]
for nm in AUTHORS:
    cid = "a" + re.sub(r"[^a-z]", "", nm.lower())
    got = add(search('author:"%s"' % nm + EN, "readinglog", 30), None, cid, need=False)
    if len(got) >= 6:
        coll_meta.append({"id": cid, "name": nm + " day", "blurb": "A whole day of " + nm + "."})
    else:
        colls.pop(cid, None)

# ---- trending
def trending(window):
    time.sleep(0.4)
    try:
        return get("/trending/%s.json?limit=100" % window).get("works", [])
    except Exception as e:
        print("skip trending", window, e)
        return []

rank, wk = {}, {}
for window, store in (("daily", rank), ("weekly", wk)):
    ws = trending(window)
    ids = add(ws, None, None, need=False)
    for i, olid in enumerate(ids):
        store.setdefault(olid, i + 1)

# ---- keep the best ~1800
def pop(d):
    return d.get("want_to_read_count", 0) + d.get("already_read_count", 0)

keep = set(rank) | set(wk) | {o for l in colls.values() for o in l}
rest = sorted((o for o in docs if o not in keep), key=lambda o: -pop(docs[o]))
for o in rest:
    if len(keep) >= 1800:
        break
    keep.add(o)
ids = sorted(keep, key=lambda o: -pop(docs[o]))

TAGS = [("Fantasy", r"fantasy"), ("Science Fiction", r"science fiction|sci-fi"), ("Mystery", r"mystery|detective"),
        ("Thriller", r"thriller|suspense"), ("Romance", r"romance|love stor"), ("Horror", r"horror|ghost|vampire"),
        ("Historical", r"historical fiction"), ("Biography", r"biograph|autobiograph"), ("Memoir", r"memoir"),
        ("History", r"^history|world war|ancient"), ("Self-help", r"self-help|self help|personal development|habit"),
        ("Business", r"business|entrepreneur|management"), ("Humor", r"humor|humour|comedy|satire"),
        ("Young adult", r"young adult|juvenile fiction|teen"), ("Adventure", r"adventure"), ("Crime", r"crime"),
        ("Psychology", r"psycholog"), ("Philosophy", r"philosoph"), ("Science", r"^science|physics|biology"),
        ("Classics", r"classic"), ("Nonfiction", r"nonfiction|non-fiction"), ("Fiction", r"fiction")]

def tags_for(olid, d):
    subs = " | ".join(s.lower() for s in d.get("subject", [])[:60])
    got = list(origin.get(olid, []))
    for name, rx in TAGS:
        if name not in got and re.search(rx, subs, re.M):
            got.append(name)
    if d.get("first_publish_year", 9999) < 1950 and "Classics" not in got:
        got.append("Classics")
    got = [g for g in got if g not in ("Fiction", "Nonfiction")] + [g for g in got if g in ("Fiction", "Nonfiction")]
    return got[:4]

def describe(olid):
    try:
        w = get("/works/%s.json" % olid)
        t = w.get("description", "")
        if isinstance(t, dict):
            t = t.get("value", "")
        t = re.sub(r"\s+", " ", re.sub(r"\[.*?\]\(.*?\)|\r|\n|-{3,}.*", " ", t or "")).strip()
        return t[:420] + ("..." if len(t) > 420 else "")
    except Exception as e:
        return ""

with ThreadPoolExecutor(4) as ex:
    descs = list(ex.map(describe, ids))

books = []
inc = {}
for cid, l in colls.items():
    for o in l:
        inc.setdefault(o, []).append(cid)
for n, (olid, syn) in enumerate(zip(ids, descs)):
    d = docs[olid]
    acc = d.get("ebook_access", "")
    authors = d.get("author_name", [])
    books.append({
        "id": n + 1, "ol": olid, "t": d["title"], "a": authors[0] + (" & " + authors[1] if len(authors) == 2 else " & others" if len(authors) > 2 else ""),
        "y": d.get("first_publish_year", 0), "rt": d.get("number_of_pages_median", 0) or 0,
        "g": tags_for(olid, d), "sv": ["O"] if acc == "borrowable" else ["F"] if acc == "public" else [],
        "c": inc.get(olid, []), "rank": rank.get(olid, 0), "wk": wk.get(olid, 0),
        "pop": pop(d), "va": round(d.get("ratings_average", 0) or 0, 1), "syn": syn, "poster": d["cover_i"],
    })
books.sort(key=lambda b: -b["pop"])
json.dump({"updated": datetime.datetime.now().isoformat(timespec="minutes"), "collections": coll_meta, "books": books},
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json"), "w"))
print("ok", len(books), "books,", len(coll_meta), "collections,", sum(1 for b in books if b["sv"]), "free to borrow or read,", sum(1 for b in books if b["syn"]), "descriptions")
