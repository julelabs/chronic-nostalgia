"""Prüft songs.tsv gegen iTunes (Vorschau, Kennung) und MusicBrainz (Erstveröffentlichung).

Aufruf: python3 -I tools/check_songs.py   (aus dem Ordner Musikspiel)
Schreibt data/songs_checked.json und gibt Abweichungen aus.
iTunes erlaubt etwa 20 Anfragen pro Minute, MusicBrainz 1 pro Sekunde.
"""
import csv, json, re, subprocess, sys, time, unicodedata, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = "silvester-musikspiel/0.1 (private party game)"
OUT = ROOT / "data" / "songs_checked.json"
BAD = re.compile(r"\b(live|karaoke|instrumental|acoustic|remaster(ed)?\s*20(1|2)\d|cover|tribute|re-?recorded|sped up|slowed|8-bit)\b", re.I)


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def get(url):
    # curl statt urllib: dem Python auf diesem Mac fehlen die SSL-Zertifikate
    for attempt in range(4):
        p = subprocess.run(["curl", "-sf", "--max-time", "20", "-A", UA, url], capture_output=True)
        if p.returncode == 0:
            try:
                return json.loads(p.stdout)
            except ValueError:
                pass
        time.sleep(10 * (attempt + 1))  # 403/503 bei Rate-Limit
    return None


# Zusätze im Tracknamen, die eine andere Fassung bedeuten. Erlaubt bleiben Radio Edit, Single Edit/Version/Mix,
# Radio Version/Mix und 7" Mix: das sind die Fassungen, die im Radio liefen.
OK_SUFFIX = re.compile(r"^(radio|single|7\"?|7 inch|original|album)\s*(edit|version|mix)$|^feat\b|^with\b|^from\b|^aserej", re.I)
COMP = re.compile(r"hits|best of|greatest|collection|essential|bravo|now that|kuschelrock|anthology|playlist|mixtape|party|fetenhits|rock cl|pure", re.I)


def clean_version(track_name, title):
    """True, wenn alle Klammerzusätze erlaubt sind (keine Remixe, Demos, Akustik, Neuaufnahmen).
    Zusätze, die schon im Titel der Liste stehen, z.B. '(Backstreet's Back)', zählen nicht."""
    own = {norm(e) for e in re.findall(r"[(\[]([^)\]]*)[)\]]", title)}
    extras = [e for e in re.findall(r"[(\[]([^)\]]*)[)\]]", track_name) if norm(e) not in own]
    if re.search(r"\b2\.0\b", track_name):
        return False
    return all(OK_SUFFIX.search(e.strip()) for e in extras)


def artist_ok(want, got):
    """Erster Interpret muss als ganzes Wort am Anfang stehen: 'Cro' passt nicht zu 'Sheryl Crow'."""
    first = norm(re.split(r" feat\.| & |, ", want)[0])
    g = norm(got)
    return g == first or g.startswith(first + " ")


def itunes(artist, title, expected=None):
    first_artist = re.split(r" feat\.| & |, ", artist)[0]
    t = re.sub(r"\s*\(.*?\)", "", title)
    nt = norm(title)
    good = []
    for cc in ("de", "us"):
        q = urllib.parse.urlencode({"term": f"{first_artist} {t}", "entity": "song", "country": cc, "limit": 50})
        d = get(f"https://itunes.apple.com/search?{q}") or {"results": []}
        for r in d["results"]:
            if not r.get("previewUrl") or not artist_ok(artist, r["artistName"]):
                continue
            tn = norm(r["trackName"])
            rest = tn[len(nt):] if tn.startswith(nt) else ""
            if re.search(r"\b(remix|rmx|mix|mashup|medley|demo|acoustic|akustik|live|version|edit|instrumental|x)\b", rest):
                continue  # z.B. "EASY X FELIX JAEHN REMIX" ohne Klammern
            if not (tn == nt or tn.startswith(nt + " ")) or not clean_version(r["trackName"], title):
                continue
            if BAD.search(r.get("collectionName", "")):
                continue
            r["country"] = cc
            good.append(r)
        if good:
            break
        time.sleep(3.2)
    if not good:
        return None
    # Originalalbum oder Single vor Compilation, dann nah am erwarteten Jahr, dann ohne Zusatz im Namen
    good.sort(key=lambda r: (bool(COMP.search(r.get("collectionName", ""))),
                             abs(int(r["releaseDate"][:4]) - expected) > 1 if expected else 0,
                             r["releaseDate"][:10], len(r["trackName"])))
    r = good[0]
    return {k: r.get(k) for k in ("trackId", "trackName", "artistName", "collectionName", "releaseDate", "previewUrl", "country")}


def wikidata(artist, title):
    """Erstveröffentlichung (P577) des Songs oder der Single, Interpret über P175."""
    t = re.sub(r"\s*\(.*?\)", "", title).replace('"', '\\"')
    a = re.split(r" feat\.| & |, ", artist)[0].lower().replace('"', '')
    q = f"""SELECT ?d WHERE {{ VALUES ?t {{ "{t}"@en "{t}"@de "{title}"@en }}
      ?i rdfs:label ?t; wdt:P175 ?p; wdt:P577 ?d. ?p rdfs:label ?pl.
      FILTER(LANG(?pl)="en" && CONTAINS(LCASE(?pl), "{a}")) }}"""
    d = get("https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": q, "format": "json"}))
    time.sleep(1.0)
    if not d:
        return None
    ys = [b["d"]["value"][:4] for b in d["results"]["bindings"] if b["d"]["value"][:1] in "12"]
    return int(min(ys)) if ys else None


def musicbrainz(artist, title):
    first_artist = re.split(r" feat\.| & |, ", artist)[0]
    t = re.sub(r"\s*\(.*?\)", "", title).replace('"', "")
    q = f'recording:"{t}" AND artist:"{first_artist}"'
    d = get("https://musicbrainz.org/ws/2/recording?" + urllib.parse.urlencode({"query": q, "fmt": "json", "limit": 40}))
    time.sleep(1.1)
    if not d:
        return None
    dates = [r["first-release-date"][:4] for r in d.get("recordings", [])
             if r.get("score", 0) >= 85 and r.get("first-release-date") and norm(t) in norm(r["title"])]
    return min(dates) if dates else None


def main():
    rows = list(csv.DictReader(open(ROOT / "songs.tsv", encoding="utf-8"), delimiter="\t"))
    old = {}
    if OUT.exists():
        old = {(s["artist"], s["title"]): s for s in json.load(open(OUT, encoding="utf-8"))}
    keep = {(r["artist"], r["title"]) for r in rows}
    old = {k: v for k, v in old.items() if k in keep}
    out = []
    for i, row in enumerate(rows, 1):
        key = (row["artist"], row["title"])
        y = int(row["year"])
        s = old.get(key) or {"artist": row["artist"], "title": row["title"], "mb_year": None}
        s["year"] = y; s["de"] = row["de"] == "de"
        it_old = s.get("itunes")
        if row.get("itunes"):  # feste Apple-Kennung, z.B. "560097550:us"
            tid, cc = row["itunes"].split(":")
            if not it_old or str(it_old.get("trackId")) != tid:
                r = (get(f"https://itunes.apple.com/lookup?id={tid}&country={cc}") or {"results": []})["results"]
                s["itunes"] = {k: r[0].get(k) for k in ("trackId", "trackName", "artistName", "collectionName", "releaseDate", "previewUrl")} if r else None
                if s["itunes"]: s["itunes"]["country"] = cc
                time.sleep(3.2)
        elif not it_old or int(it_old["releaseDate"][:4]) != y or "--fresh" in sys.argv or "--itunes" in sys.argv:
            s["itunes"] = itunes(row["artist"], row["title"], y) or it_old
            time.sleep(3.2)
        if "mb_year" not in s or "--fresh" in sys.argv:
            mb = musicbrainz(row["artist"], row["title"]); s["mb_year"] = int(mb) if mb else None
        if "wd_year" not in s or "--fresh" in sys.argv:
            s["wd_year"] = wikidata(row["artist"], row["title"])
        s["it_year"] = int(s["itunes"]["releaseDate"][:4]) if s["itunes"] else None
        out.append(s)
        print(f"{i:3} {s['year']} it={s['it_year']} wd={s['wd_year']} mb={s['mb_year']}  {s['artist']} - {s['title']}", flush=True)
    OUT.parent.mkdir(exist_ok=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nAbweichungen:")
    for s in out:
        if not s["itunes"]:
            print(f"  KEINE VORSCHAU  {s['artist']} - {s['title']}")
        elif s["year"] != s["wd_year"] or s["year"] != s["it_year"]:
            print(f"  {s['year']} it={s['it_year']} wd={s['wd_year']} mb={s['mb_year']}  {s['artist']} - {s['title']}")
    bad = [s for s in out if s["itunes"] and not version_ok(s)]
    print(f"\nFassung prüfen ({len(bad)}):")
    for s in bad:
        print(f"  {s['artist']} - {s['title']}  ->  {s['itunes']['artistName']} - {s['itunes']['trackName']} [{s['itunes']['trackId']}]")
    if bad:
        sys.exit(1)


# Von Hand geprüfte Kennungen, deren Namen der Filter sonst ablehnt:
# Blue = Gabry Ponte Ice Pop Radio (die Radiofassung), Ketchup Song = Spanglish Version (der Hit),
# Mambo No. 5 = Albumfassung mit Zusatz im Namen, Liebes Lied = Beginner (früher Absolute Beginner).
ALLOW = {257425340, 1362216210, 1322068804, 1440731825}


def version_ok(s):
    """Gilt auch für fest eingetragene Kennungen: richtiger Interpret, gleicher Titelkern, keine Sonderfassung."""
    it = s["itunes"]
    if it["trackId"] in ALLOW:
        return True
    tn, nt = norm(it["trackName"]), norm(s["title"])
    rest = tn[len(nt):] if tn.startswith(nt) else None
    return (artist_ok(s["artist"], it["artistName"]) and rest is not None
            and not re.search(r"\b(remix|rmx|mix|mashup|medley|demo|acoustic|akustik|live|version|edit|instrumental|x)\b", rest)
            and "mashup" not in it["trackName"].lower()
            and clean_version(it["trackName"], s["title"]))


if __name__ == "__main__":
    main()
