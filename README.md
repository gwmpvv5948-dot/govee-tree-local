<img src="custom_components/govee_tree_local/brand/icon.png" width="96" alt="Govee Tree Local">

# Govee Tree Local v0.1.1

Lokale Home-Assistant-Integration für die Govee Tree Floor Lamp H60B2. Die korrigierte Zuordnung muss nach Aktivierung am Gerät bestätigt werden. Das Projekt ist lokal für HACS vorbereitet. Die GitHub-Adressen im Manifest sind für eine mögliche spätere Veröffentlichung vorgesehen.

## Installation und Einrichtung

1. Den Ordner `custom_components/govee_tree_local` nach `/config/custom_components/` kopieren. Für die erstmalige Erkennung Home Assistant Core nach Freigabe neu starten.
2. LAN-Steuerung der Lampe einschalten und ihr eine feste private IPv4-Adresse zuweisen. Nur im vertrauenswürdigen lokalen Netz verwenden. Die angegebenen Ports nicht ins Internet freigeben.
3. Unter Einstellungen → Geräte & Dienste → Integration hinzufügen → Govee Tree Local die IPv4-Adresse der H60B2 angeben.
4. Bei laufendem Govee2MQTT die zugehörige Matter-Lampe als Statusquelle auswählen. Andernfalls benötigt die direkte Statusabfrage den freien UDP-Port 4002. Die Steuerbefehle gehen in beiden Fällen direkt über UDP-Port 4003 an die Lampe. Im Matter-Modus zeigt der Verbindungssensor die Verfügbarkeit der Matter-Entität an. Die Erreichbarkeit des UDP-Befehlskanals kann davon abweichen.

## Bedienung

- Die Gesamtlampe unterstützt RGB, 2.000 bis 9.000 K und globale Helligkeit. Die drei Köpfe Oben, Mitte und Unten verwenden Segmentmasken 4, 2 und 1. Ihre relative Helligkeit skaliert die RGB-Werte zusätzlich zur globalen Helligkeit.
- Die Effektauswahl enthält 88 gespeicherte Govee-Szenen und acht lokale Animationen. „Fire“ ist die Herstellerszene Feuer. „Kaminfeuer“ ist eine separate lokale Animation.
- Das Tempo steuert die lokalen Animationen. „Farbverlauf lokal“ verwendet das Farbpaar, zum Beispiel `#FF5800,#6722FF`. „Effekt stoppen“ stellt bei eingeschalteter Lampe 4.200 K ein. Die Auswahl „Kein Effekt“ kann die Lampe dafür einschalten.
- „Status aktualisieren“ liest die Gesamtwerte. Die Statusquelle wird auch automatisch alle 15 Sekunden abgefragt. Die Integration liest und schreibt keine MQTT-Topics.
- Die Geräteantwort liefert keine individuellen Farben und keinen Szenennamen. Einzelwerte werden aus Befehlen abgeleitet und lokal gespeichert. Das Attribut `status_source` beschreibt die Herkunft. Ohne Einzelwerte folgen die Köpfe dem globalen Ein-/Aus-Zustand als Annahme. Der letzte angeforderte Effekt ist keine bestätigte Rückmeldung. Änderungen anderer Apps können unbemerkt bleiben.
- Nach dem Laden werden keine Farben oder Effekte an die Lampe gesendet. Lokale Animationen müssen erneut gewählt werden. Mehrere gleichzeitig laufende Effektsteuerungen können sich gegenseitig überschreiben. Vor der Migration alte Animationen stoppen. Die vorhandenen MQTT-Entitäten werden weder übernommen noch gelöscht.

## Projektstand

Die Szenenparameter in `catalog.py` stammen aus dem vorhandenen lokalen H60B2-Katalog. Die Segmentsteuerung und Animationen basieren auf der vorhandenen AppDaemon-Steuerung. Die Kodierung der herstellerspezifischen Szenen orientiert sich am [Govee2MQTT-Protokoll](https://github.com/wez/govee2mqtt/blob/main/src/ble.rs). Vor Veröffentlichung die Verwendung der Herstellerdaten und die Projektmetadaten prüfen. Es wurde keine HACS-Validierung durchgeführt.
