# Raumstudie

**Passt das Sofa besser an die linke oder an die rechte Wand?** Lade einen Grundriss hoch und probiere beide Varianten aus. Raumstudie baut zuerst die leere Wohnung in 3D. Anschliessend kannst du Möbel umstellen und die Varianten aus demselben Blickwinkel vergleichen.

[**Skill für ChatGPT herunterladen ↓**](https://github.com/stiuvou/raumstudie/raw/refs/heads/main/downloads/wohnraum-planen.zip) · [**Testgrundriss herunterladen ↓**](https://github.com/stiuvou/raumstudie/raw/refs/heads/main/beispiel/Testgrundriss-Atelier.pdf) · [Beispielergebnisse als ZIP ↓](https://github.com/stiuvou/raumstudie/raw/refs/heads/main/downloads/Atelier-Ergebnisse.zip)

![Zwei Modellansichten vom selben Standort im fiktiven Atelier. Die Stellpläne darunter zeigen die beiden Positionen von Sofa und Tisch.](beispiel/Atelier-Vergleich.png)

## In ChatGPT testen

1. Lade oben den **Skill für ChatGPT** herunter. Lass die Datei `wohnraum-planen.zip` gepackt.
2. Öffne in ChatGPT **Plugins → Skills → Create → Upload from your computer** und wähle die ZIP-Datei. Der Upload setzt einen dafür freigeschalteten Workspace und die entsprechende Berechtigung voraus. [ChatGPT-Hilfe zum Skill-Upload](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)
3. Starte einen neuen Chat mit Dateiverarbeitung und Python. Hänge den **Testgrundriss** an und kopiere den folgenden Auftrag hinein.

> Nutze den Skill «wohnraum-planen». Wie wirkt dieses Atelier mit einem salbeigrünen Zweisitzer und einem kleinen Holztisch? Baue zuerst das leere 3D-Modell. Zeige mir danach zwei Stellpläne und die Ansichten vom Eingang aus.

Im fiktiven Grundriss stehen die Innenmasse von **5,00 × 4,00 m**. Die Deckenhöhe ist absichtlich offen. Wenn Raumstudie danach fragt, antworte mit **«Die lichte Raumhöhe ist 2,60 m.»** Im Ergebnis kannst du kontrollieren, ob die Tür dem zweigeteilten Fenster gegenüberliegt und ob das Sofa bei gleichbleibender Kamera die Seite wechselt.

**Ohne Skill-Upload:** Die [Beispielergebnisse](https://github.com/stiuvou/raumstudie/raw/refs/heads/main/downloads/Atelier-Ergebnisse.zip) kannst du direkt herunterladen und entpacken. Öffne `Vergleich.html` im Browser für die beiden Stellpläne und 3D-Dateien. In `Ansicht-A` und `Ansicht-B` findest du die Originalansichten. Für eigene Grundrisse steht auch der lokale Codex-Weg offen.

## Den eigenen Grundriss verwenden

Hänge einen gut lesbaren Grundriss als PDF, PNG oder JPEG an. Eine beschriftete Wandlänge oder eine klar abgegrenzte Nettofläche hilft beim Skalieren. Gib die lichte Raumhöhe an, wenn du sie kennst. Für ein vorhandenes Möbel helfen ein Foto und die Aussenmasse.

Du erhältst ein **3D-Modell als GLB**, einen **Stellplan als SVG** und auf Wunsch eine **Ansicht aus dem möblierten Modell**. Für eine fotografische Ausarbeitung braucht der Chat zusätzlich Bildbearbeitung mit Referenzbild. Der Originalrender bleibt zum Vergleichen verfügbar.

## Das vollständige Plugin installieren

| Umgebung | Installation |
| --- | --- |
| **Verwalteter ChatGPT-Workspace** | Als uploadberechtigte:r Administrator:in das [Plugin-ZIP 0.3.2](https://github.com/stiuvou/raumstudie/raw/refs/heads/main/downloads/Raumstudie-0.3.2-Plugin.zip) herunterladen. In der Admin-Konsole den Workspace auswählen, dann **Plugins → Add → Upload plugin** öffnen und den vorgesehenen Tester:innen Zugriff geben. [OpenAI-Anleitung](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt) |
| **Codex lokal** | Mit einer aktuellen Codex CLI die beiden Befehle unten ausführen und eine neue Sitzung öffnen. [Dokumentation zu Plugin-Marktplätzen](https://developers.openai.com/plugins/build/plugins/) |

```sh
codex plugin marketplace add stiuvou/raumstudie --ref v0.3.2
codex plugin add raumstudie@wohnatelier
```

<details>
<summary>Beispiel auf dem eigenen Rechner nachbauen</summary>

Im entpackten Repository ausführen. Der Modellexport benötigt Python ab 3.9, die Kamera zusätzlich NumPy und Pillow. Für die Verarbeitung einer PDF-Seite eignet sich pypdfium2 oder PyMuPDF. Die folgenden Befehle verwenden eine Shell unter macOS oder Linux und schreiben in neue Ausgabeordner.

```sh
basis=plugins/raumstudie/skills/wohnraum-planen
python3 -B "$basis/werkzeuge/planen.py" "$basis/beispiel/Plan.json" Ausgaben/Leer
python3 -B "$basis/werkzeuge/planen.py" "$basis/beispiel/Plan.json" "$basis/beispiel/Varianten.json" Ausgaben/Atelier

python3 -m venv Ausgaben/kamera-venv
Ausgaben/kamera-venv/bin/python -m pip install numpy Pillow
for variante in A B; do
  Ausgaben/kamera-venv/bin/python "$basis/werkzeuge/ansicht.py" rendern \
    "Ausgaben/Atelier/$variante.glb" "$basis/beispiel/Kamera.json" "Ausgaben/Ansicht-$variante"
  python3 "$basis/werkzeuge/ansicht.py" bildvorlage \
    "Ausgaben/Atelier/$variante.glb" "Ausgaben/Ansicht-$variante" \
    "$basis/beispiel/Plan.json" Ausgaben/Leer/Architektur.glb
done
```

Öffne `Ausgaben/Atelier/Vergleich.html`. Zu jeder Modellansicht gehören das Bild `Original.png` und ein Nachweis mit Kameraposition und den Prüfsummen von Modell und Bild.

</details>

## Rückmeldung zum Test

Hilfreich sind der verwendete Client, dein Auftrag und die Stelle, an der Ergebnis und Erwartung auseinanderliegen. Verwende im öffentlichen Issue den fiktiven Testgrundriss. Persönliche Fragen beantwortet Nicolas Glauser für die Stiuvou GmbH. [GitHub-Issue eröffnen](https://github.com/stiuvou/raumstudie/issues/new) · [nicolas@stiuvou.ch](mailto:nicolas@stiuvou.ch)
