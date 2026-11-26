# Raumstudie

**Passt das Sofa besser an die linke oder an die rechte Wand?** Lade einen Grundriss hoch und probiere beide Varianten aus. Raumstudie baut zuerst die leere Wohnung in 3D. Anschliessend kannst du Möbel umstellen und die Varianten aus demselben Blickwinkel vergleichen.

[**Raumstudie 0.3.2 · Plugin-ZIP herunterladen**](https://github.com/stiuvou/raumstudie/releases/download/v0.3.2/Raumstudie-0.3.2-Plugin.zip) · [Testgrundriss (PDF)](https://github.com/stiuvou/raumstudie/releases/download/v0.3.2/Testgrundriss-Atelier.pdf)

![Zwei Modellansichten vom Eingang des fiktiven Ateliers. Die Stellpläne darunter zeigen die beiden Positionen von Sofa und Tisch.](beispiel/Atelier-Vergleich.png)

## Plugin hochladen und in ChatGPT Desktop verwenden

**Der ZIP-Upload erfolgt im Browser.** Eine Person mit Upload-Berechtigung im verwalteten ChatGPT-Workspace richtet das Plugin einmal ein. Wer im Workspace Zugriff erhält, kann es anschliessend in der Desktop-App auswählen.

1. Lade **`Raumstudie-0.3.2-Plugin.zip`** über den Link oben herunter. Lass die Datei gepackt.
2. Öffne die [OpenAI-Admin-Konsole](https://admin.openai.com/) **im Browser** und wähle deinen ChatGPT-Workspace. Gehe zu **Plugins → Hinzufügen → Plugin hochladen** und wähle die ZIP-Datei. Gib Raumstudie für die vorgesehenen Tester:innen frei.
3. Öffne **ChatGPT Desktop** mit demselben Workspace. Wähle in der Seitenleiste **Plugins → Dein Workspace → Raumstudie**. Klicke auf **Installieren**, falls die Schaltfläche erscheint.
4. Starte einen neuen Chat, tippe `@` und wähle **Raumstudie**. Hänge jetzt deinen Grundriss oder das Test-PDF an.

Fehlt der Upload in der Admin-Konsole, kann eine berechtigte Person in deinem Workspace den Import übernehmen. Für ein persönliches Konto mit lokalem Codex gibt es den folgenden Installationsweg. [OpenAI-Hilfe zum Plugin-Upload](https://help.openai.com/de-de/articles/20001256-plugins-in-chatgpt)

## Lokal in ChatGPT Desktop testen

Wer **Work oder Codex lokal** in der Desktop-App nutzt und die **Codex CLI mit Plugin-Unterstützung** installiert hat, kann Raumstudie direkt aus diesem GitHub-Repository einrichten. Führe im Terminal aus:

```sh
codex plugin marketplace add stiuvou/raumstudie --ref v0.3.2
codex plugin add raumstudie@wohnatelier
```

Beende die Desktop-App vollständig und öffne sie erneut. Starte eine **lokale** Work- oder Codex-Sitzung. Im Plugin-Verzeichnis findest du Raumstudie unter der Quelle **Wohnatelier**. [OpenAI-Dokumentation zu lokalen Plugin-Marktplätzen](https://developers.openai.com/plugins/build/plugins/)

## Erster Test mit dem Atelier

Hänge den [Testgrundriss](https://github.com/stiuvou/raumstudie/releases/download/v0.3.2/Testgrundriss-Atelier.pdf) in einem neuen Chat mit Raumstudie an und gib diesen Auftrag ein:

> Plane dieses Atelier mit einem salbeigrünen Zweisitzer und einem kleinen Holztisch. Baue zuerst das leere 3D-Modell. Zeige mir danach zwei Stellpläne und beide Ansichten vom Eingang aus.

Im Plan stehen die Innenmasse von **5,00 × 4,00 m**. Die Raumhöhe ist absichtlich offen. Wenn Raumstudie danach fragt, antworte mit **«Die lichte Raumhöhe beträgt 2,60 m.»** Prüfe anschliessend, ob die Tür dem zweigeteilten Fenster gegenüberliegt und ob das Sofa bei gleichem Kamerastandort die Seite wechselt.

Du kannst die [Beispielergebnisse als ZIP](https://github.com/stiuvou/raumstudie/releases/download/v0.3.2/Atelier-Ergebnisse.zip) auch direkt ansehen. Entpacke die Datei und öffne `Vergleich.html` für beide Stellpläne und Modelle. In `Ansicht-A` und `Ansicht-B` liegen die Originalrender.

## Den eigenen Grundriss verwenden

Hänge einen gut lesbaren Grundriss als PDF, PNG oder JPEG an. Eine beschriftete Wandlänge oder eine klar abgegrenzte Nettofläche hilft beim Skalieren. Gib die lichte Raumhöhe an, wenn du sie kennst. Für ein vorhandenes Möbel helfen ein Foto und die Aussenmasse.

Du erhältst ein **3D-Modell als GLB**, einen **Stellplan als SVG** und auf Wunsch eine **Ansicht aus dem möblierten Modell**. Für eine fotografische Ausarbeitung braucht der Chat zusätzlich Bildbearbeitung mit Referenzbild. Der Originalrender bleibt zum Vergleichen verfügbar.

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
