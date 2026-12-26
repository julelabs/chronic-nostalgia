"""Baut aus data/songs_checked.json die Daten für Spielseite und Druckbogen.

Aufruf: python3 -I tools/build.py   (aus dem Ordner Musikspiel)

- data/cards.json: feste Kartennummern (gemischt, damit die Nummer nichts verrät).
  Einmal gedruckt, dürfen sich die Nummern nicht mehr ändern: Das Skript vergibt
  nur für neue Songs neue Nummern und lässt bestehende in Ruhe.
- app/data.js: Nummer -> Apple-Kennung und Vorschau. Keine Titel, keine Jahre.
- cards/cards-data.js: alles für den Druck, plus die Adresse für die QR-Codes.
"""
import json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Adresse der Spielseite. Muss vor dem Druck feststehen, sie steckt in jedem QR-Code.
BASE_URL = "https://DEINE-ADRESSE.example/"


def main():
    songs = json.load(open(ROOT / "data/songs_checked.json", encoding="utf-8"))
    nums_path = ROOT / "data/cards.json"
    nums = json.load(open(nums_path, encoding="utf-8")) if nums_path.exists() else {}
    key = lambda s: f"{s['artist']}|{s['title']}"
    keys = {key(s) for s in songs}
    gone = [k for k in nums if k not in keys]
    if gone:
        print("Nicht mehr in der Liste (Nummer bleibt reserviert):", ", ".join(gone))
    used = set(nums.values())
    # Neue Songs bekommen Nummern hinter den bisherigen, damit die schon gedruckten Bögen gleich bleiben
    start = max((int(n) for n in used), default=0) + 1
    new = sum(1 for s in songs if key(s) not in nums)
    free = [f"{n:03d}" for n in range(start, start + max(new * 2, 1))]
    rnd = random.Random(20261231)
    rnd.shuffle(free)
    for s in songs:
        if key(s) not in nums:
            nums[key(s)] = free.pop()
    json.dump(dict(sorted(nums.items(), key=lambda kv: kv[1])), open(nums_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    app, cards = {}, []
    for s in songs:
        n, it = nums[key(s)], s["itunes"]
        if not it:
            raise SystemExit(f"Keine Vorschau für {key(s)}")
        app[n] = {"t": it["trackId"], "p": it["previewUrl"], "c": it.get("country", "de")}
        cards.append({"n": n, "year": s["year"], "title": s["title"], "artist": s["artist"]})
    cards.sort(key=lambda c: c["n"])
    (ROOT / "app/data.js").write_text("window.CARDS=" + json.dumps(dict(sorted(app.items())), separators=(",", ":")) + ";\n", encoding="utf-8")
    (ROOT / "cards/cards-data.js").write_text(
        "window.BASE_URL=" + json.dumps(BASE_URL) + ";\nwindow.CARDS=" + json.dumps(cards, ensure_ascii=False, indent=0) + ";\n", encoding="utf-8")
    print(f"{len(cards)} Karten, Adresse {BASE_URL}")


if __name__ == "__main__":
    main()
