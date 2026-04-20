# ColorPalette
Plane perfekte Farbschemata für den Modellbau! Die App bietet ein erweitertes Farbrad mit echten AK Interactive Farben. Wähle Formen wie das abgerundete Dreieck oder das abgerundete Viereck, fixiere sie und drehe das Farbrad stufenlos im Hintergrund. Finde spielend leicht harmonische AK-Farbkombinationen für dein Projekt!

## Architektur (Python MVC)

Die Umsetzung ist strikt im MVC-Muster aufgeteilt:

- `Model/`: nur Daten und Modelle.
	- `Model/data/ak_colors.json`: AK-Palette als Datenquelle.
	- `Model/models.py`: Datenmodell (`ColorEntry`).
	- `Model/color_repository.py`: Laden der Daten.
- `Controller/`: Verknüpfung und sämtliche Berechnungen.
	- `Controller/calculations.py`: Sortierung, Gruppen, aktive Farben, Empfehlungen.
	- `Controller/app_controller.py`: HTTP-Routing und API-Antworten.
- `View/`: nur Präsentation im Browser.
	- `View/templates/index.html`
	- `View/static/styles.css`
	- `View/static/app.js`
- `main.py`: Startpunkt der App (HTTP-Server).

## Starten

Voraussetzung: Python 3.10+.

```bash
python main.py
```

Danach im Browser öffnen:

```text
http://127.0.0.1:8000
```

## Datenstand

- `Model/data/ak_colors.json` wird aus `PDF/ACRYLICSCOLORCHART+EQUIVALENCES.pdf` erzeugt (236 AK-Einträge).
- Namen und Artikelnummern stammen direkt aus dem PDF.
- RGB-Werte stammen aus den gesampelten PDF-Swatches; HSV-Werte werden daraus abgeleitet.

## PDF Import Neu Erzeugen

```bash
python Controller/pdf_palette_import_controller.py
```
