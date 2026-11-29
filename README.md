# Turkish Weather & Route Assistant

Two command-line assistants that understand everyday **Turkish** questions.

- **Weather:** *"Yarın İzmir'de yağmur var mı?"* → *"Evet, yarın İzmir'de yağmur yağacak. Şemsiye almayı unutma! ☔"*
- **Route:** *"Taksim'den Kadıköy'e nasıl giderim?"* → public transport route with lines, stops and times

> Türkçe sorulan hava durumu ve toplu taşıma rota sorularını anlayan iki komut satırı asistanı.

## Example

```
🔍 Sorgu: Kadıköy'de akşam soğuk mu?
✓ Lokasyon: Kadıköy
✓ Konum bulundu: Kadıköy, İstanbul, Marmara Bölgesi, Türkiye
Evet, akşam Kadıköy'de buz gibi! Atkı-bere şart! 🧣

📊 Teknik Detaylar:
   🌡️  Sıcaklık: 6.0°C
   💧 Yağış: 0.5 mm
   💨 Rüzgar: 8.5 m/s
   ☁️  Durum: Light rain
```

## How it works

No AI model is used: the questions are parsed with rules written for Turkish.

**Weather (`hava_asistani_v3_3.py`)**
1. Finds the place: a word with an apostrophe (`İzmir'de`) first, otherwise a word that is not in the filler word list.
2. Finds the time: `şimdi`, `bugün`, `yarın`, weekdays, `hafta sonu`, `sabah/akşam/gece`, `saat 15`.
3. Gets coordinates from Nominatim (Turkey first) and the forecast from Meteosource.
4. Yes/no questions (`... var mı?`) get one of many human-like answers, other questions get a short summary with an emoji.

**Route (`yol_asistani_v4_1.py` + `rota_bulucu_2.py`)**
1. The word with an ablative suffix (`-den/-dan`) is the start, the word with a dative suffix (`-e/-a/-ye/-ya`) is the destination. Works in any word order and without apostrophes (`taksimden kadıköye`).
2. Times like `yarın sabah`, `saat 9` or `akşam 7'de` are used as the departure time.
3. Google Maps Directions returns the transit route. If a place is not found, alternatives are offered.

## Setup

```bash
git clone https://github.com/ESS-projects/turkish-weather-route-assistant.git
cd turkish-weather-route-assistant
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # then add your API keys
```

| Key | Where to get it | Note |
|---|---|---|
| `METEOSOURCE_API_KEY` | [meteosource.com](https://www.meteosource.com) | The free plan is enough |
| `GOOGLE_MAPS_API_KEY` | [Google Cloud Console](https://console.cloud.google.com) | Enable the Directions and Geocoding APIs. Billing must be enabled on the project |

## Usage

```bash
python hava_asistani_v3_3.py
python yol_asistani_v4_1.py
pytest
```

## Limitations

- On the free Meteosource plan, hourly forecasts are only available for today. Other days use the daily forecast.
- Forecasts cover the next 7 days, so past days are not supported.
- Place names written without an apostrophe are guessed from their suffix, so unusual names can be cut wrong.

## License

[MIT](LICENSE)
