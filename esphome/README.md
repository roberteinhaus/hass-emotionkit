# Nebelmaschine und LED-Ring am ESP32

Ein ESP32 mit [ESPHome](https://esphome.io) und einem 433-MHz-Sender steuert die Nebelmaschine und ihren LED-Ring. Wann Nebel kommt, entscheidet Home Assistant über die Auslöser der EmotionKit-Integration. Der ESP32 braucht nur Strom und WLAN und kann stehen, wo die Maschine steht.

Das ist der Weg über Home Assistant. Ohne Home Assistant geht es auch: Mit der Firmware **EmotionKit-Nebel** ([devices/smoker-firmware](../../../devices/smoker-firmware/README.md)) verbindet sich derselbe ESP32 direkt mit emotionkit.de und ist dort ein Gerät. Auf einem ESP32 läuft eine der beiden Firmwares, nicht beide.

**Stand:** Die Konfiguration ist mit ESPHome 2026.6 geprüft (`esphome config`), aber weder übersetzt noch an einer Maschine erprobt. Die Funkcodes sind die des bisherigen Controllers `pi-smoker`.

## Wann sich das lohnt

| | ESP32 mit ESPHome (dieser Weg) | ESP32 mit EmotionKit-Nebel | Raspberry Pi mit `pi-smoker` |
|---|---|---|---|
| Aufstellen | frei, nur Strom und WLAN | frei, nur Strom und WLAN | ein Pi samt Sender in Funkreichweite der Maschine |
| Braucht | Home Assistant mit der EmotionKit-Integration | nur emotionkit.de | nur emotionkit.de |
| Einstellen | in Home Assistant (Vorlage) | auf emotionkit.de unter „Geräte“ | auf emotionkit.de unter „Geräte“ |
| Sicherheitsgrenzen | im ESP32 | im ESP32 | im Dienst auf dem Pi |

Dieser Weg lohnt sich, wenn Home Assistant ohnehin läuft und der Nebel in eigene Automationen soll. Wer kein Home Assistant betreiben will, nimmt EmotionKit-Nebel oder bleibt beim `pi-smoker`.

## Was du brauchst

- ein ESP32-Entwicklerboard (die Konfiguration nimmt `esp32dev` an)
- einen 433-MHz-Sender, zum Beispiel FS1000A oder STX882, mit Antenne (ein Draht von 17 cm genügt)
- die Nebelmaschine mit 433-MHz-Funkempfänger, wie bisher
- ein USB-Netzteil

## Verdrahten

| Sender | ESP32 |
|--------|-------|
| VCC | 5 V (VIN) |
| GND | GND |
| DATA | GPIO4 |

Ein anderer Pin geht auch; er steht oben in `nebelmaschine.yaml` (`tx_pin`).

## Einrichten

1. ESPHome auf deinem Rechner installieren: `pip install esphome` (oder den ESPHome Device Builder in Home Assistant nehmen).
2. `nebelmaschine.yaml` und `secrets.yaml.example` in einen Ordner legen, die zweite Datei zu `secrets.yaml` kopieren und ausfüllen.
3. Den ESP32 per USB anschließen und flashen:

   ```bash
   esphome run nebelmaschine.yaml
   ```

   Spätere Updates gehen über das WLAN.
4. In Home Assistant erscheint unter Einstellungen → Geräte & Dienste das Gerät „Nebelmaschine“ (Integration ESPHome). Hinzufügen und den Schlüssel `nebelmaschine_api_key` aus `secrets.yaml` eingeben.
5. Ausprobieren, mit den Knöpfen des Geräts: „Licht rot“, dann „Nebelstoß“. Die Maschine muss aufgeheizt sein.
6. Die Vorlage **„EmotionKit: Nebelmaschine“** nehmen (Einstellungen → Automationen & Szenen → Vorlagen) und eine Automation daraus anlegen: das EmotionKit-Gerät wählen, den Namen des ESP32 stehen lassen (`nebelmaschine`), Dauer und Anlässe für den Nebel einstellen.

## Was dann passiert

| Ereignis | Licht | Nebel |
|----------|-------|-------|
| Bombe gelegt | rot | – |
| Bombe explodiert | Stroboskop, danach Farbverlauf | ja |
| Runde läuft | Farbwechsel, dann Farbverlauf | – |
| Terroristen gewinnen die Runde (ohne Explosion) | gelb | ja |
| Counter-Terrorists gewinnen die Runde | blau | ja |

Den Nebel je Anlass schaltest du in der Automation ab. Das Verhalten ist das des `pi-smoker`. Die Auslöser sind neutral: Sie gelten auch, wenn Spieler beider Seiten im Raum sitzen.

Wer selbst Automationen schreibt, ruft die beiden Aktionen des Geräts auf:

- `esphome.nebelmaschine_nebel` mit `sekunden` (1 bis 15)
- `esphome.nebelmaschine_licht` mit `modus`: `rot`, `gruen`, `blau`, `gelb`, `farbwechsel`, `farbverlauf`, `stroboskop`

## Sicherheit

Die Funkstrecke ist eine Einbahnstraße: Die Maschine bestätigt nie, dass „Stopp“ angekommen ist. Deshalb sichert der ESP32 selbst ab, unabhängig von Home Assistant und vom WLAN:

- Jeder Nebelstoß endet von selbst und dauert höchstens 15 Sekunden.
- Zwischen zwei Stößen liegen mindestens 15 Sekunden. Ein Stoß, der in die Pause fällt, wird verworfen, nicht nachgeholt.
- Der Stopp-Code geht nach jedem Stoß und beim Start des ESP32 zweimal hinaus, nach 3 und nach 10 Sekunden noch je einmal, falls eine Funkstörung die ersten beiden verschluckt hat. Beim Herunterfahren geht er einmal hinaus.
- Mit dem Schalter „Nebel erlaubt“ aus gibt es keinen Nebel. Das Licht bleibt.
- Ein Aufruf während eines laufenden Stoßes verlängert ihn nicht.

Die beiden Grenzen stehen oben in `nebelmaschine.yaml` (`max_burst_s`, `min_gap_s`) und lassen sich nur durch neues Flashen ändern.

Fällt der Strom des ESP32 mitten in einem Stoß aus, kann er nichts mehr senden. Die Maschine stoppt dann erst, wenn der ESP32 wieder startet. Hängt beides an derselben Steckdosenleiste, fällt auch die Maschine mit aus.

## Auf der LAN

- **WLAN:** Findet der ESP32 sein bekanntes WLAN nicht, öffnet er ein eigenes mit dem Namen „Nebelmaschine“. Mit dem Handy verbinden und das WLAN des Ortes eintragen.
- **Gleiches Netz:** Home Assistant findet den ESP32 über seinen Namen (`nebelmaschine.local`), auch mit neuer Adresse. Dafür müssen beide im selben Netz sein, und das WLAN darf seine Geräte nicht voneinander trennen (Gäste-WLAN).
- **Reichweite:** Der Sender schafft im Raum einige Meter. Stell den ESP32 in Sichtweite der Maschine.

## Andere Maschine, andere Codes

Die Codes in `nebelmaschine.yaml` gehören zu der Maschine, die bisher am `pi-smoker` hing. Für eine andere Fernbedienung liest du die Codes mit einem 433-MHz-Empfänger und der ESPHome-Komponente `remote_receiver` (`dump: rc_switch`) aus und trägst sie ein.

Hat die Maschine keinen Funkempfänger, sondern eine Kabelfernbedienung mit Taster, schaltet ein Relais am ESP32 diesen Taster. Dann ersetzt du in den Skripten `fog_burst`, `fog_send_stop` und `fog_stop_again` das Senden der Codes durch das Ein- und Ausschalten des Relais. Vorsicht: Manche Kabelfernbedienungen führen Netzspannung.

## Was `pi-smoker` und EmotionKit-Nebel können und dieser Weg nicht

- Nebel in festen Abständen ohne Spiel („Leerlauf-Nebel“). Das wäre eine eigene kleine Automation mit Zeitauslöser.
- Einstellungen auf emotionkit.de. Mit ESPHome ist der ESP32 kein EmotionKit-Gerät; für wen er reagiert, bestimmt das EmotionKit-Gerät in Home Assistant.
