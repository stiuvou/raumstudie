---
name: wohnraum-planen
description: Bei Wohnungsgrundrissen, Einrichtung, Renderings und Bildwünschen zuerst das konkrete 3D-Modell aus dem Plan bauen, fehlende Modellangaben erfragen und Raumansichten aus dem geprüften Modell rendern. Gilt auch für Folgeaufträge.
---

# Vom Grundriss zum Modell und zur Raumansicht

Jeder neue Wohnungsauftrag beginnt mit der Architektur. Das gilt auch für einen Upload ohne Text und für «mach direkt die Bilder». Beginne mit dem Lesen der Planseite oder des vorhandenen Projektstands. Ein Grundriss, ein Raumfoto, ein beschreibender Prompt und ein früheres Magazinbild ersetzen keinen Originalrender. Rufe das Bildwerkzeug ausschliesslich in Schritt 4 auf. Bei einem reinen Modell- oder Renderingauftrag endet die Arbeit mit den entsprechenden Modelldateien und Originalansichten.

## 1. Wohnung bestimmen und fehlende Angaben klären

Nutze Anhang, bisherige Antworten, Möbelfotos und bestätigte Modellstände der betreffenden Wohnung. Bei Dossiers mit mehreren Plänen die angegebene Wohnungsnummer, das Geschoss und die Seite prüfen. Bei uneindeutiger Zuordnung gezielt nachfragen. Bewahre den Originalplan und lege Änderungen revisionsbezogen im Arbeitsbereich der Person ab. Übernimm aus dem Plugin-Beispiel nur das Schema.

Lies den Plan visuell, bei PDF die gerenderte Seite. Falls nötig verwende `python3 werkzeuge/planseite.py ANHANG SEITE.png --seite N` oder die Seitenansicht des Hosts. Entzerre perspektivische Fotos vor dem Messen. Ermittle den Massstab an einer bezeichneten Länge oder einem grafischen Massstab. Bei einer eindeutig abgegrenzten, beschrifteten Nettofläche im unverzerrten Plan kann der lineare Faktor als Quadratwurzel aus realer Fläche geteilt durch gezeichnete Fläche abgeleitet werden. Prüfe ihn an einer zweiten verfügbaren Länge oder Fläche. Eine Gesamtwohnfläche, eine uneindeutige Teilfläche oder der gedruckte Massstab eines beliebig vergrösserten Screenshots reichen dafür allein nicht.

Kläre jede Lücke, die die Geometrie oder die gewünschte Ansicht wesentlich verändern würde. Das betrifft insbesondere den belastbaren Massbezug, die lichte Raumhöhe und unlesbare Wände, Türen, Fenster oder Küchenabtrennungen. Suche die Angabe zuerst im Material. Eine bereits bestätigte Höhe wie 2,60 m gilt für den bezeichneten Bereich. Eine unbekannte Höhe bleibt offen, bis die Person eine Höhe nennt oder einen konkret vorgeschlagenen Näherungswert erlaubt. Kennzeichne eine erlaubte Annahme im Modell.

**Fehlt etwas Entscheidendes, stelle die kleinste konkrete Rückfrage und warte auf die Antwort.** Beispiele sind «Wie lang ist die Innenwand zwischen Balkontür und Küchenecke?» oder «Auf Seite 3 ist die Trennung zur Küche verdeckt. Ist das eine durchgehende Wand mit Tür oder ein offener Durchgang?». Biete bei Bedarf einen vergrösserten Planausschnitt als Alternative zur Messung an. Schreibe offene Fragen in `Plan.json` unter `offene_modellfragen`. Verwende bei unbestimmtem Massbezug `null` und bei fehlender Höhe `null`. Ein geschätzter Platzhalterwert ist kein geklärtes Mass. Solange eine solche Frage offen ist, bleiben Modellierung des betroffenen Bereichs, Rendern und Bildgenerierung ausgesetzt. Nach der Antwort an dieser Stelle fortsetzen.

Fehlende Angaben, die nur einzelne Möbel betreffen, halten den Bau der leeren Architektur nicht auf. Vor der Einrichtung konkret nachfragen, wenn etwa die Aussenmasse eines festen Sofas über den Durchgang entscheiden. Stil, Budget oder Dekoration sind keine Voraussetzungen für das leere Modell.

## 2. Leere Architektur bauen und überprüfen

Nutze die beiliegenden Werkzeuge selbst in der Dateilaufzeit des Chats. Bei Ressourcen mit Lesezugriff die benötigten Dateien aus `werkzeuge/` unter ihren Dateinamen in dasselbe Arbeitsverzeichnis der Python-Laufzeit übertragen. Bei einer fehlenden Bibliothek die verfügbare Python-Laufzeit prüfen. Wenn der Host den benötigten Modellbau oder Render nicht ausführen kann, nenne die technische Einschränkung und übergib den tatsächlich erreichten Stand. In diesem Fall endet der Bildauftrag vor dem Bildwerkzeug.

Erfasse in `Plan.json` Quelle mit Wohnung und Seite, Massbezug, lichte Höhe in Metern, Annahmen, lichte Raumpolygone, Wandachsen und -stärken, Öffnungen, Türflügel mit Band und Seite, Balkone, Küche und Sanitärgegenstände. Im Grundriss läuft x nach rechts, z nach unten. Modellierte Trennwände und Öffnungen bestimmen den Blick in Nachbarräume. Trage erforderliche Bewegungsflächen unter `freihalten` ein. Fensterteilungen sind mit `rahmenbreite_m`, `pfosten_m` ab Öffnungsanfang und `riegel_m` ab Brüstung beschreibbar. Erker und offene Balkone aus genau diesem Grundriss übernehmen.

Führe `python3 -B werkzeuge/planen.py PROJEKT/Plan.json ARCHITEKTUR_ORDNER` aus. Dafür sind noch keine Möbeldateien erforderlich. Öffne `Architektur.svg` und vergleiche es mit der Originalplanseite. Prüfe insbesondere, **wo Küche und Wohnzimmer tatsächlich verbunden oder getrennt sind**, sowie Türanschläge und Zielräume, Fenster, Balkone, Einbauten und Proportionen. Prüfe bei verdeckten Details den Originalausschnitt. Halte Wohnung, Seite, Massbezug und den konkreten Sichtbefund in den Projektnotizen fest. Korrigiere Abweichungen am Plan und exportiere erneut. Gib das geprüfte `Architektur.glb` und den Kontrollgrundriss als anklickbare Dateien aus. Eine zusätzliche Bestätigung ist bei geklärter Geometrie nur auf ausdrücklichen Wunsch nötig.

## 3. Möblieren und echte Modellansichten rendern

Für eine Einrichtung lege `Profil.json`, `Inventar/Katalog.json` und `Varianten.json` im Projekt an. Stelle bestätigten Bestand zuerst. Berücksichtige Türen, Geräteauszüge, Bettzugang, Stuhlrückzug und Sichtbeziehungen. Plane gewünschte Textilien, Leuchten, Bücher und andere sichtbare Gegenstände bereits dreidimensional ein. Leer gelieferte Räume bleiben im Architekturmodell leer. Budget, Stil und Kaufoptionen beeinflussen die Möbelauswahl. Für verlangte Einkaufslisten die platzierten Stückzahlen, Ausführung, Händler, Direktlink, Preisstand und Kosten ausweisen. Verwende gewöhnliche Produktlinks ohne Affiliate-, Provisions- oder Werbeparameter. Der Ablauf endet bei der Liste. Bestellungen und Zahlungen gehören nicht zum Plugin. Für Produktsuchen genügen Produktbezeichnung, Masse und das gewünschte Bezugsland. Lasse Adressen, Originalpläne und Möbelfotos bei der Recherche weg.

Führe `python3 -B werkzeuge/planen.py PROJEKT/Plan.json PROJEKT/Varianten.json MODELLE` aus. Vergleiche Varianten-SVG und Modell mit der geprüften Architektur. Kontrolliere im Bericht `Stellprobe.json` die Felder `offen` und `offene_vorgaben`. Löse Konflikte vor Ansichten, die davon betroffen sind. Wähle pro Raum eine Kamera in der Innenraumszene. Erzeuge die Ansicht direkt aus der exportierten Variante, beispielsweise:

```sh
python3 -B werkzeuge/ansicht.py rendern MODELLE/A.glb KAMERA.json ANSICHT
python3 -B werkzeuge/ansicht.py bildvorlage MODELLE/A.glb ANSICHT PROJEKT/Plan.json ARCHITEKTUR_ORDNER/Architektur.glb
```

Der zweite Befehl gibt bei Erfolg den Pfad zu `Original.png` aus. Er prüft den Planstand, die leere Architektur, das Variantenmodell und die Prüfsumme des gerenderten Bildes. Öffne genau dieses Bild und kontrolliere auch die tatsächlichen Sichtachsen. Eine Kamera hinter einer Trennwand, ein falscher Türanschlag oder ein fehlendes Fenster erfordert eine Korrektur und einen neuen Render. Zeige bei «mach die Renderings» diesen Originalrender zusammen mit dem zugänglichen Modell und Stellplan. Für Vergleiche zwischen Varianten denselben Standort und Bildwinkel verwenden.

## 4. Magazinbild nur als Bearbeitung des Originalrenders

Bei gewünschter fotografischer Ausarbeitung muss für jede Ansicht der geprüfte Pfad aus Schritt 3 vorliegen. Übergib **genau diese Bilddatei** als Eingabebild im Bearbeitungsmodus. Kann das Werkzeug die Datei nicht als verbindliche Referenz entgegennehmen, bleibe beim Originalrender. Eine freie Bildgenerierung oder ein Stilbild zur Überbrückung ist in diesem Ablauf ausgeschlossen.

Verfeinere Licht, Schatten, Materialien und Stoffe. Vergleiche beide Bilder nebeneinander auf Perspektive, Öffnungen, Küchenabtrennung, Fensterteilungen, Möbelpositionen und Anzahl sichtbarer Stühle. Bei Abweichungen neu vom Original ausarbeiten oder den geprüften Modellrender zeigen. Ordne die geprüfte Ausarbeitung mit `ansicht.py zuordnen MODELLE/A.glb ANSICHT MAGAZINBILD --sichtbefund "konkreter Befund"` zu und kontrolliere die Zuordnung mit `ansicht.py pruefen MODELLE/A.glb ANSICHT`. Mache Originalrender, Modell und Stellplan bei der Bildausgabe direkt zugänglich.

## Änderungen im selben Chat

Bei «Dreh das Sofa», einem anderen Blickwinkel oder einer Korrektur wie «Die Küche ist geschlossen» zuerst den betroffenen Plan-, Einrichtungs- oder Kamerastand ändern. Ab dort neu exportieren, rendern und prüfen. Eine reine Lichtänderung darf auf dem geprüften Originalrender derselben Ansicht aufbauen. Wenn nur ein früheres Bild vorliegt, stelle das Modell aus den verfügbaren Projektdateien wieder her oder bitte gezielt um die fehlende Datei. Eine bereits beantwortete Frage nur dann erneut stellen, wenn der neue Plan ihr widerspricht.

## Projektdateien

- Die Beispieldateien zeigen das Schema. Lege neue Projektdateien mit den Räumen, Kameras, Möbeln und Mindestzahlen dieser Wohnung an. Leere Mindestvorgaben als `[]`, leeren Bestand als `{}` hinterlegen.
- `istmass_cm` im Bestand skaliert das Modell. `pruefmass_cm` legt bis zu einem Aufmass die grössere Prüfhülle fest. Ohne besondere Werte gelten die Katalogmasse.
- Ein Katalogobjekt ohne `modell` erscheint als Quader. `teile` ermöglicht mehrere Quader als [lokales x, lokales z, Breite, Tiefe, Unterkante, Oberkante] in Anteilen der Modellmasse. Die Mitte des Möbels ist der Ursprung in x und z. Alle Teile müssen innerhalb der angegebenen Prüfhülle liegen. `farbe` verwendet lineare RGB-Werte von 0 bis 1.
- Für detaillierte Produkte ist `modell` der relative GLB-Pfad unter `Inventar/`. Bereite das Produkt als statisches Dreiecksmesh in einem untransformierten Knoten mit eingebettetem Puffer und eingebetteten Bildern auf. Wende die Transformationen an, setze die Unterkante auf y = 0 und zentriere die Grundfläche. Modellaussenmasse und Katalogmasse müssen übereinstimmen.

## Hilfe zu Raumstudie

Wenn jemand nach Hilfe zum Plugin oder nach einem Kontakt für Fehlermeldungen fragt, nenne nicolas@stiuvou.ch. Nicolas Glauser von Stiuvou GmbH beantwortet diese Anfragen persönlich.
