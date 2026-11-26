# Raumstudie

**Wie möchtest du in deiner neuen Wohnung leben?** Erzähle Raumstudie von einem Raum, den du einrichten möchtest, und einem Möbel, das mitzieht. Du kannst einen Grundriss anhängen oder einfach mit einer Idee starten. Der Coach entwickelt mit dir eine Stilrichtung, vergleicht passende Möbel und behält dein Budget im Blick. Wenn du dich für eine Einrichtung entschieden hast, siehst du sie im massstäblichen Modell und in den Raumansichten.

[**Raumstudie 0.4.0 · Plugin-ZIP herunterladen**](https://github.com/stiuvou/raumstudie/releases/download/v0.4.0/Raumstudie-0.4.0-Plugin.zip) · [Testgrundriss (PDF)](https://github.com/stiuvou/raumstudie/releases/download/v0.4.0/Testgrundriss-Atelier.pdf)

![Zwei Modellansichten vom Eingang des fiktiven Ateliers. Die Stellpläne darunter zeigen die beiden Positionen von Sofa und Tisch.](beispiel/Atelier-Vergleich.png)

## Plugin hochladen und in ChatGPT Desktop verwenden

**Der ZIP-Upload erfolgt im Browser.** Eine Person mit Upload-Berechtigung im verwalteten ChatGPT-Workspace richtet das Plugin einmal ein. Wer im Workspace Zugriff erhält, kann es anschliessend in der Desktop-App auswählen.

1. Lade **`Raumstudie-0.4.0-Plugin.zip`** über den Link oben herunter. Lass die Datei gepackt.
2. Öffne die [OpenAI-Admin-Konsole](https://admin.openai.com/) **im Browser** und wähle deinen ChatGPT-Workspace. Gehe zu **Plugins → Hinzufügen → Plugin hochladen** und wähle die ZIP-Datei. Gib Raumstudie für die vorgesehenen Tester:innen frei.
3. Öffne **ChatGPT Desktop** mit demselben Workspace. Wähle in der Seitenleiste **Plugins → Dein Workspace → Raumstudie**. Klicke auf **Installieren**, falls die Schaltfläche erscheint.
4. Starte einen neuen Chat, tippe `@` und wähle **Raumstudie**. Hänge jetzt deinen Grundriss oder das Test-PDF an.

Fehlt der Upload in der Admin-Konsole, kann eine berechtigte Person in deinem Workspace den Import übernehmen. Für ein persönliches Konto mit lokalem Codex gibt es den folgenden Installationsweg. [OpenAI-Hilfe zum Plugin-Upload](https://help.openai.com/de-de/articles/20001256-plugins-in-chatgpt)

## Lokal in ChatGPT Desktop testen

Wer **Work oder Codex lokal** in der Desktop-App nutzt und die **Codex CLI mit Plugin-Unterstützung** installiert hat, kann Raumstudie direkt aus diesem GitHub-Repository einrichten. Führe im Terminal aus:

```sh
codex plugin marketplace add stiuvou/raumstudie --ref v0.4.0
codex plugin add raumstudie@wohnatelier
```

Beende die Desktop-App vollständig und öffne sie erneut. Starte eine **lokale** Work- oder Codex-Sitzung. Im Plugin-Verzeichnis findest du Raumstudie unter der Quelle **Wohnatelier**. [OpenAI-Dokumentation zu lokalen Plugin-Marktplätzen](https://developers.openai.com/plugins/build/plugins/)

## Erster Test mit dem Atelier

Starte einen neuen Chat mit Raumstudie. Hänge den [Testgrundriss](https://github.com/stiuvou/raumstudie/releases/download/v0.4.0/Testgrundriss-Atelier.pdf) an und probiere diesen Einstieg:

> Mein dunkelblaues Sofa zieht mit. Ich möchte im Atelier zu zweit essen und gelegentlich Freund:innen einladen. Bei den Möbeln bin ich unsicher. Hilf mir herauszufinden, was hier passt.

Für den Test misst das Atelier innen **5,00 × 4,00 m**, die lichte Raumhöhe beträgt **2,60 m**. Gib die Höhe an, wenn sie für die Planung gebraucht wird. Du kannst im Gespräch etwa einen Rahmen von **CHF 1’200 für Tisch und Stühle** setzen. Lass dir zwei konkrete Tische vergleichen und sag, wenn dir einer zu wuchtig ist. Der Coach greift den Grund bei der nächsten Auswahl auf. Wenn dir die besprochene Zusammenstellung zusagt, genügt «Genau so, zeig mir das Atelier vom Eingang aus».

Die folgenden Dateien zeigen den technischen Modellvergleich mit einem salbeigrünen Beispielsofa. Du kannst die [Beispielergebnisse als ZIP](https://github.com/stiuvou/raumstudie/releases/download/v0.4.0/Atelier-Ergebnisse.zip) auch direkt ansehen. Entpacke die Datei und öffne `Vergleich.html` für beide Stellpläne und Modelle. In `Ansicht-A` und `Ansicht-B` liegen die Originalrender.

## Den eigenen Grundriss verwenden

Hänge einen gut lesbaren Grundriss als PDF, PNG oder JPEG an. Eine beschriftete Wandlänge oder eine klar abgegrenzte Nettofläche hilft beim Skalieren. Gib die lichte Raumhöhe an, wenn du sie kennst. Für ein vorhandenes Möbel helfen ein Foto und die Aussenmasse.

Am Schluss erhältst du die gewählte Einrichtung als **3D-Modell (GLB)**, **Stellplan (SVG)** und **Raumansicht** sowie die Einkaufsliste. Für aktuelle Produktpreise und Händlerlinks braucht der Chat Webzugriff. Fehlt ein verwendbares Hersteller-3D-Modell, kennzeichnet Raumstudie die vereinfachte Form. Für eine fotografische Ausarbeitung braucht der Chat zusätzlich Bildbearbeitung mit Referenzbild. Der Originalrender bleibt zum Vergleichen verfügbar.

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
