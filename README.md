# pixel-webui

Web-Oberfläche (Docker) für iDotMatrix-Pixeldisplays. Das Display wird nicht direkt per Bluetooth angesprochen,
sondern über die ESP32-Brücke [esp32-ble-bridge](../esp32-ble-bridge):

```
Browser ──HTTP──> pixel-webui (Docker) ──WebSocket/WLAN──> ESP32 ──BLE──> Display
```

Das Display-Protokoll kommt aus [idotmatrix-api-client](https://github.com/markusressel/idotmatrix-api-client);
diese App hängt dort nur einen eigenen `Transport` ein ([app/esp_transport.py](app/esp_transport.py)).

## Funktionen

- Bilder und GIFs hochladen, in einer Bibliothek ablegen und per Klick anzeigen (Einpassen/Füllen/Strecken, Pixel-Art)
- Uhr (8 Stile, Farbe, Datum, 12/24 h) – die Uhrzeit wird beim Verbinden automatisch gestellt
- Lauftext (Animationen, Farbmodi, Tempo)
- Vollfarbe und Effekte
- Ein/Aus, Helligkeit
- Status von ESP32 und Display

## Starten

```bash
docker compose up -d --build
```

Dann `http://<host>:8080` öffnen, die IP des ESP32 eintragen und **Speichern**.

Konfiguration per Umgebungsvariablen (Startwerte, die Web-UI überschreibt sie in `/data/config.json`):

| Variable | Standard | Bedeutung |
|----------|----------|-----------|
| `ESP_HOST` | – | IP/Hostname der ESP32-Brücke |
| `ESP_PORT` | `81` | WebSocket-Port der Brücke |
| `DISPLAY_ADDRESS` | – | Bluetooth-Adresse des Displays, leer = automatisch (`IDM-*` mit bestem Signal) |
| `SCREEN_SIZE` | `64` | 16, 32 oder 64 |
| `TZ` | `Europe/Berlin` | Zeitzone für die Uhr |

Daten (Konfiguration, hochgeladene Bilder) liegen im Volume `/data`.

## API

Die Oberfläche nutzt eine kleine REST-API, die man auch direkt verwenden kann (Doku unter `/docs`):

```bash
curl -X POST localhost:8080/api/clock -H 'Content-Type: application/json' -d '{"style":3,"color":"#00c8ff"}'
curl -X POST localhost:8080/api/text  -H 'Content-Type: application/json' -d '{"text":"Hallo"}'
curl -F file=@bild.gif localhost:8080/api/media
```

## Entwicklung

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
DATA_DIR=./data ESP_HOST=10.0.0.151 .venv/bin/uvicorn app.main:app --reload --port 8080
```

## Lizenz

GPL-3.0, wie die verwendete Bibliothek idotmatrix-api-client (siehe [LICENSE](LICENSE)).
