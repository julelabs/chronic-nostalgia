# Chronic Nostalgia: Millennial Trauma Edition

Ein selbst gebautes Musik-Zeitleistenspiel für Silvester. Man scannt eine Karte, hört 30 Sekunden eines Songs und legt die Karte dort in die eigene Zeitleiste, wo man das Jahr vermutet. Dann wird umgedreht. Schwerpunkt: 90er und frühe 2000er, dazu genug Aktuelles, dass Teenager mithalten können, und ein Block Metal und Punk.

Gebaut für eine Party, ohne Anspruch auf Vollständigkeit. *(English: a DIY music timeline party game. Print the cards, host the small web page, scan, listen, guess the year.)*

| Vorderseite | Rückseite | Handy |
| --- | --- | --- |
| ![Kartenvorderseiten](docs/karten-vorne.png) | ![Kartenrückseiten](docs/karten-hinten.png) | ![Spielseite](docs/handy.png) |

## Was drin ist

- `app/`: die Spielseite. Eine einzelne HTML-Seite ohne Server-Logik. Der QR-Code öffnet sie mit einer Kartennummer, sie zeigt nur einen Play-Knopf und spielt die 30-Sekunden-Vorschau von Apple ab. Titel und Jahr verrät sie nicht. Mit „Nächste Karte scannen“ scannt man direkt in der Seite weiter.
- `cards/cards.html`: der Druckbogen. A4, 12 Karten je Bogen, 55 mm quadratisch, Vorderseite mit QR-Code, Rückseite mit Jahr, Titel und Interpret. Mit Passermarken im Silhouette-Stil zum Ausschneiden mit einem Schneideplotter.
- `songs.tsv`: die Songliste (Jahr, Interpret, Titel, Apple-Kennung). Jahr heißt hier: Jahr der Single-Veröffentlichung.
- `tools/`: Skripte zum Prüfen der Liste, Bauen der Daten und Erzeugen der PDFs.

## Eigenes Spiel bauen

Voraussetzungen: Python 3, Google Chrome (für die PDFs), `curl`, ein Ort für eine statische Webseite (zum Beispiel Cloudflare Workers/Pages, GitHub Pages, Netlify).

1. **Songliste anpassen** in `songs.tsv`. Die Spalte `itunes` (Kennung:Land, z. B. `269573364:de`) kann leer bleiben, dann sucht das Prüfskript selbst.
2. **Prüfen:** `python3 -I tools/check_songs.py` sucht für jeden Song die Vorschau bei Apple, gleicht Jahre mit Wikidata und MusicBrainz ab und stoppt, wenn eine Remix-, Live- oder Akustikfassung erwischt wurde. Die Abweichungsliste am Ende lohnt einen Blick.
3. **Adresse eintragen:** in `tools/build.py` bei `BASE_URL` die Adresse, unter der deine Spielseite laufen wird. Sie steckt in jedem QR-Code und darf sich nach dem Druck nicht mehr ändern.
4. **Bauen:** `python3 -I tools/build.py` schreibt `app/data.js` und `cards/cards-data.js`. Kartennummern werden gemischt vergeben (damit die Nummer nichts verrät) und bleiben fest, auch wenn später Songs dazukommen.
5. **Veröffentlichen:** nur den Ordner `app/` hochladen, nichts anderes. Sonst stehen Songliste und Druckdaten mit allen Lösungen im Netz. Mit Cloudflare zum Beispiel `wrangler deploy` (Name in `wrangler.jsonc` anpassen).
6. **Drucken:** `python3 -I tools/make_print.py` erzeugt in `cards/` das Druck-PDF, einen Probebogen, getrennte PDFs für Vorder- und Rückseiten (für Drucker, die dickes Papier nur einseitig nehmen) und `Schneidelinien.svg` für den Plotter.

## Drucken und Schneiden

- Beidseitig über die lange Kante, 100 Prozent, nicht „an Seite anpassen“. Kann der Drucker dickes Papier nicht beidseitig: erst alle Vorderseiten, dann denselben Stapel für die Rückseiten wieder einlegen. Oben auf jeder Seite steht „Bogen X von Y“ zur Kontrolle.
- Erst einen Probebogen auf Kopierpapier und gegen das Licht halten. Die Gestaltung verträgt 1 bis 2 mm Versatz zwischen Vorder- und Rückseite.
- Plotter: `Schneidelinien.svg` als A4 hochkant, Passermarken an, 15 mm Abstand vom Rand, Bogen mit der QR-Seite nach oben einlegen. Getestet mit einer Silhouette Cameo 5 auf 250-g-Karton. Ohne Plotter geht auch Schneidemaschine oder Schere.

## Spielregeln

1. Jedes Team bekommt eine Startkarte, Jahr nach oben.
2. Wer dran ist, scannt die oberste Karte und hört den Song.
3. Karte verdeckt in die eigene Zeitleiste legen: davor, dahinter oder dazwischen.
4. Umdrehen. Richtig: bleibt liegen. Falsch: fliegt raus.
5. Gewonnen hat, wer zuerst zehn Karten richtig liegen hat. Gleiches Jahr zählt in beide Richtungen.

## Hinweise

- Die Musik kommt als 30-Sekunden-Vorschau aus der öffentlichen iTunes-Suche von Apple, ohne Login. Gedacht ist das Ganze für private Spieleabende. Die Songs gehören ihren Rechteinhabern, hier liegen nur Titel, Jahre und Verweise.
- Apple ändert gelegentlich Vorschau-Adressen. Die Seite holt sich dann eine neue über die Kennung. Verschwindet ein Song ganz aus dem Store, hilft nur eine neue Kennung in `songs.tsv`.
- Die Jahreszahlen sind sorgfältig geprüft, aber nicht unfehlbar. Wer einen Fehler findet: gern melden.
- Das Spielprinzip ist frei nachgebaut. Name, Gestaltung und Songauswahl sind eigen.

## Lizenz

Code und Gestaltung: MIT, siehe `LICENSE`. Mitgeliefert und unter eigenen Lizenzen (siehe `licenses/`): [jsQR](https://github.com/cozmo/jsQR) (Apache 2.0), [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) (MIT), die Schriften [VT323](https://github.com/phoenixart/vt323) und [DotGothic16](https://github.com/fontworks-fonts/DotGothic16) (SIL Open Font License 1.1).
