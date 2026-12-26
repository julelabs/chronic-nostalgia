"""Erzeugt das Druck-PDF (alle Bögen und einen Probebogen) und die Schneidedatei für den Plotter.

Aufruf: python3 -I tools/make_print.py   (aus dem Ordner Musikspiel, vorher tools/build.py)

Das PDF entsteht aus cards/cards.html mit Chrome ohne Fenster. Chrome braucht dafür einen
lokalen Webserver, weil die Seite Schriften und Skripte nachlädt; das Skript startet ihn selbst.
"""
import subprocess, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 8766

# Muss zu cards/cards.html passen
CARD, GAP, COLS, ROWS, INSET, RADIUS = 55, 5, 3, 4, 15, 2.5
PAGE_W, PAGE_H = 210, 297


def cutfile():
    gw, gh = COLS * CARD + (COLS - 1) * GAP, ROWS * CARD + (ROWS - 1) * GAP
    x0, y0 = (PAGE_W - gw) / 2, INSET + (PAGE_H - 2 * INSET - gh) / 2
    rects = "\n".join(
        f'  <rect x="{x0 + c * (CARD + GAP):g}" y="{y0 + r * (CARD + GAP):g}" width="{CARD}" height="{CARD}" rx="{RADIUS}" ry="{RADIUS}"/>'
        for r in range(ROWS) for c in range(COLS))
    svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- Chronic Nostalgia: Schneidelinien für einen A4-Bogen. In der Plotter-Software: Medium A4 hochkant, Passermarken an, Abstand vom Rand {INSET} mm. -->
<svg xmlns="http://www.w3.org/2000/svg" width="{PAGE_W}mm" height="{PAGE_H}mm" viewBox="0 0 {PAGE_W} {PAGE_H}">
 <g fill="none" stroke="#ff0000" stroke-width="0.25">
{rects}
 </g>
</svg>
'''
    out = ROOT / "cards/Schneidelinien.svg"
    out.write_text(svg, encoding="utf-8")
    print("Schneidedatei:", out)


def pdf(query, name):
    out = ROOT / "cards" / name
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=15000",
                    f"--print-to-pdf={out}", f"http://127.0.0.1:{PORT}/cards/cards.html{query}"],
                   check=True, capture_output=True)
    print("PDF:", out)


def main():
    if ".invalid" in (ROOT / "cards/cards-data.js").read_text(encoding="utf-8") and "--entwurf" not in __import__("sys").argv:
        raise SystemExit("Die QR-Adresse ist noch der Platzhalter (BASE_URL in tools/build.py). Kein PDF erzeugt.")
    cutfile()
    srv = subprocess.Popen(["python3", "-I", "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1)
        pre = "ENTWURF-" if "--entwurf" in __import__("sys").argv else ""   # Entwurf nie unter dem Druck-Namen
        pdf("", pre + "Chronic-Nostalgia-Karten.pdf")
        pdf("?probe=1", pre + "Chronic-Nostalgia-Probebogen.pdf")
        # Für Drucker, die dickes Papier nur einseitig nehmen: Vorder- und Rückseiten getrennt
        pdf("?seite=vorne", pre + "Chronic-Nostalgia-nur-Vorderseiten.pdf")
        pdf("?seite=hinten", pre + "Chronic-Nostalgia-nur-Rueckseiten.pdf")
        pdf("?probe=1&seite=vorne", pre + "Probebogen-nur-Vorderseite.pdf")
        pdf("?probe=1&seite=hinten", pre + "Probebogen-nur-Rueckseite.pdf")
    finally:
        srv.terminate()


if __name__ == "__main__":
    main()
