#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Türkçe Hava Durumu Asistanı - OPTİMİZE VERSİYON v6.1
====================================================

YENİ ÖZELLİKLER:
1. Normal sorular: Kısa ve öz cevaplar
2. Evet/Hayır soruları: Uzun ve insansı cevaplar
3. Detaylı bilgi şablonları (lokasyon ve teknik detaylar)

EKLENECEK ÖZELLIKLERŞ
1. Cümle bağlamında olabiliyorsa ne zaman yağmur yağacak gibi soru sormak(Bir cümleye bağlantılı olcak şekilde)
2. eğer zaman ve yer belirtilmemisse bir cümlede bir sonraki cümleler baz alınacak
şimdilik bunlar eklenicek.

"""

import re
import os
import json
import time
import random
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from dotenv import load_dotenv
from geopy.geocoders import Nominatim
from pymeteosource.api import Meteosource
from pymeteosource.types import tiers, sections, langs, units

# ==================== AYARLAR ====================
load_dotenv()
API_KEY = os.getenv("METEOSOURCE_API_KEY")
CACHE_FILE = "location_cache.json"

# ==================== VERİTABANLARI ====================
NON_LOCATION_WORDS = {
    'akşam', 'aksam', 'anadolu', 'aslında', 'aştı', 'az',
    'avrupa', 'belli', 'berrak', 'bekle', 'bekleniyor', 'bölge',
    'bugün', 'bugun', 'bu', 'bulutlu', 'burası', 'cuma', 'cumartesi',
    'çarşamba', 'çevre', 'çevresinde', 'çiftçileri', 'dağılacak',
    'daha', 'değil', 'devam', 'derece', 'dışarı', 'dönüşecek',
    'düşecek', 'edebilir', 'ediyor', 'en', 'esen', 'fırtına',
    'gece', 'gelen', 'gibi', 'gideceğim', 'gidersem', 'gitmek',
    'giden', 'görünüyor', 'güneşli', 'hakimiyet', 'hava',
    'havanın', 'hafta', 'hiç', 'icin', 'için', 'ihtimali', 'iyi', 'ilçe',
    'istiyorum', 'kaç', 'kar', 'kadar', 'koşullar', 'kuvvetli',
    'mi', 'mı', 'mu', 'mü', 'muhtemel', 'nasıl', 'nasılki', 'nasil', 'neden',
    'ne', 'nem', 'nerede', 'oglen', 'olacak', 'oldu', 'oluyor',
    'olur', 'orada', 'orası', 'pazartesi', 'peki', 'perşembe',
    'rüzgar', 'sağanak', 'salı', 'saat', 'sabah', 'sıcak',
    'sıcaklık', 'sisli', 'soğuk', 'sonu', 'sürecek', 'sürüyor',
    'şimdi', 'şuan', 'şehır', 'tatile', 'uygun', 'ulaştı',
    'var', 'veya', 'yağacak', 'yağdı', 'yağıyor', 'yağma',
    'yağmur', 'yakası', 'yakasında', 'yaklaşan', 'yarin', 'yarın',
    'yok', 'yoksa', 'zaman', 'çevre', 'çevresinde', 'çiftçileri',
    'şurası', 'yağacak', 'yağıcak', 'yağdı', 'yağıyor', 'yağma', 'yağmur',
    'devam', 'değişecek', 'sürecek', 'bekleniyor', 'belli',
    'görünüyor', 'muhtemel', 'kuvvetli', 'hakimiyet', 'öğlen', 'oglen',
    'sabah', 'akşam', 'aksam', 'gece',
    'güzel', 'çok', 'durumu', 'soğuk', 'sıcak', 'güneşli', 'karlı', 'yağmurlu',
    'rüzgarlı', 'bulutlu', 'nasıldı', 'merhaba', 'acaba', 'şemsiye', 'mont', 'dün', 'dun'
}

WEATHER_KEYWORDS = {
    'hava', 'durumu', 'yağmur', 'yağmurlu', 'kar', 'karlı', 'güneş', 'güneşli',
    'bulutlu', 'sis', 'sisli', 'rüzgar', 'rüzgarlı', 'fırtına', 'fırtınalı',
    'sağanak', 'sıcak', 'sıcaklığı', 'soğuk', 'soğukluğu', 'sıcaklık', 'derece',
    'nem', 'nemli', 'meteoroloji', 'tahmin', 'tahminince', 'yağış', 'yağışlı',
    'dolu', 'dolulu', 'yağacak', 'yağıyor', 'yağar', 'şemsiye', 'mont'
}

TIME_KEYWORDS = {
    'şimdi': 'now', 'şu an': 'now', 'şuan': 'now', 'bugun': 'today',
    'bugün': 'today', 'yarın': 'tomorrow', 'yarin': 'tomorrow', 'dün': 'yesterday',
    'dun': 'yesterday', 'sabah': 'morning', 'öğle': 'noon', 'ogle': 'noon',
    'akşam': 'evening', 'aksam': 'evening', 'gece': 'night', 'bu hafta': 'this_week',
    'hafta sonu': 'weekend', 'haftaya': 'next_week', 'pazartesi': 'monday',
    'salı': 'tuesday', 'çarşamba': 'wednesday', 'perşembe': 'thursday',
    'cuma': 'friday', 'cumartesi': 'saturday', 'pazar': 'sunday'
}

WEATHER_CONDITIONS = {
    'yağmur': 'rain', 'yağ': 'rain', 'yağıyor': 'rain', 'yağacak': 'rain',
    'kar': 'snow', 'güneşli': 'sunny', 'bulutlu': 'cloudy',
    'sisli': 'foggy', 'rüzgar': 'windy', 'fırtına': 'storm',
    'sağanak': 'shower', 'sıcak': 'hot', 'soğuk': 'cold',
    'sıcaklık': 'temperature', 'derece': 'degree', 'nem': 'humidity',
    'hava durumu': 'weather', 'hava': 'weather'
}


# ==================== YARDIMCI FONKSİYONLAR ====================
def has_word(text, words):
    for word in words:  # HER KELİMEYİ KONTROL ET
        pattern = r'\b' + re.escape(word) + r'\b'
        if bool(re.search(pattern, text)):
            return True
    return False

def turkish_lower(text: str) -> str:
    """Türkçe karakterlere uygun lowercase dönüşümü"""
    text = text.replace('İ', 'i')
    text = text.replace('I', 'ı')
    return text.lower()


def turkish_title(text: str) -> str:
    """'izmir' -> 'İzmir' (normal title() 'Izmir' yapıyor)"""
    text = turkish_lower(text)
    if not text:
        return text
    first = {'i': 'İ', 'ı': 'I'}.get(text[0], text[0].upper())
    return first + text[1:]


def soru_kelimeleri(text: str) -> List[str]:
    """Cümleyi kelimelere ayır, 'yağmurlumu' gibi bitişik soruları da ekle"""
    words = [w.strip('.,?!;:') for w in turkish_lower(text).split()]
    glued = [w[:-2] for w in words if w[-2:] in ('mı', 'mi', 'mu', 'mü') and len(w) > 4]
    return words + glued


def is_weather_related(text: str) -> bool:
    """Cümlenin hava durumu ile ilgili olup olmadığını kontrol et"""
    return any(word in WEATHER_KEYWORDS for word in soru_kelimeleri(text))


def is_yes_no_question(text: str) -> bool:
    """Cümlenin evet/hayır sorusu olup olmadığını kontrol et"""
    text_lower = turkish_lower(text)
    if re.search(r'\b(mı|mi|mu|mü)\b', text_lower):
        return True
    words = [w.strip('.,?!;:') for w in text_lower.split()]
    return any(w[-2:] in ('mı', 'mi', 'mu', 'mü') and w[:-2] in WEATHER_KEYWORDS for w in words)


def yer_eki(location: str) -> str:
    """Büyük ünlü uyumuna göre 'Kadıköy'de', 'Ankara'da', 'Beşiktaş'ta'"""
    low = turkish_lower(location)
    son_unlu = next((c for c in reversed(low) if c in 'aeıioöuü'), 'e')
    unlu = 'a' if son_unlu in 'aıou' else 'e'
    unsuz = 't' if low[-1] in 'fstkçşhp' else 'd'
    n = 'n' if ' ' in low and low[-1] in 'ıiuü' else ''  # Galata Kulesi'nde
    return f"{location}'{n}{unsuz}{unlu}"


def cevabi_duzelt(response: str, location: str) -> str:
    """'Kadıköy'da' -> 'Kadıköy'de', çift boşlukları sil, ilk harfi büyüt"""
    response = response.replace(f"{location}'da", yer_eki(location))
    response = re.sub(r' +', ' ', response).strip()
    response = re.sub(r'([!.] )(\w)', lambda m: m.group(1) + turkish_title(m.group(2)), response)
    return turkish_title(response[:1]) + response[1:]


# ==================== OPTİMİZE CEVAP MOTORU ====================

class OptimizedResponseEngine:
    """
    🎯 OPTİMİZE CEVAP MOTORU v6.2
    =============================
    Normal sorular: Lokasyon + Emoji + Kısa cevap
    Evet/Hayır: Lokasyon + Uzun cevap
    """

    # ============ HAVA DURUMU TÜRKÇELEŞTİRME ============
    WEATHER_TR = {
        'clear': 'açık',
        'sunny': 'güneşli',
        'partly cloudy': 'parçalı bulutlu',
        'cloudy': 'bulutlu',
        'overcast': 'kapalı',
        'rain': 'yağmurlu',
        'rainy': 'yağmurlu',
        'drizzle': 'çiseleme',
        'shower': 'sağanak',
        'thunderstorm': 'gökgürültülü',
        'snow': 'karlı',
        'sleet': 'karla karışık yağmur',
        'fog': 'sisli',
        'mist': 'puslu',
        'windy': 'rüzgarlı',
    }

    # ============ HAVA DURUMUNA GÖRE EMOJİ ============
    @staticmethod
    def get_weather_emoji(summary, temp):
        """Hava durumuna göre emoji seç"""
        summary_lower = summary.lower()

        # Yağmur/Kar/Fırtına
        if 'rain' in summary_lower or 'shower' in summary_lower:
            return '🌧️'
        elif 'snow' in summary_lower:
            return '❄️'
        elif 'thunderstorm' in summary_lower or 'storm' in summary_lower:
            return '⛈️'
        elif 'fog' in summary_lower or 'mist' in summary_lower:
            return '🌫️'

        # Güneş/Bulut
        elif 'sunny' in summary_lower or 'clear' in summary_lower:
            if temp > 30:
                return '🔥'  # Çok sıcak
            elif temp > 25:
                return '☀️'  # Sıcak
            else:
                return '🌤️'  # Normal güneş
        elif 'partly' in summary_lower:
            return '⛅'
        elif 'cloud' in summary_lower or 'overcast' in summary_lower:
            return '☁️'

        # Soğuk hava
        elif temp < 0:
            return '🥶'
        elif temp < 10:
            return '🧥'

        # Varsayılan
        else:
            return '🌤️'

    # ============ EVET/HAYIR CEVAPLARI (YAĞMUR) ============
    RAIN_YES = [
        "Evet, {time_phrase} {location}'da yağmur yağacak. Şemsiye almayı unutma! ☔",
        "Maalesef evet, {time_phrase} {location}'da yağmur var. Hazırlıklı çık! 🌧️",
        "Evet, {time_phrase} {location}'da yağış bekleniyor. Şemsiyeni yanına al! ☔",
        "Evet, {time_phrase} {location}'da yağmurlu olacak. Islak kaldırımlara dikkat! 💧",
        "Kesinlikle {time_phrase} {location}'da yağmur var! Yağmurluk giymeyi düşün. 🌂",
        "Evet, {time_phrase} {location}'da sırılsıklam olma ihtimalin yüksek. Dikkatli ol! ☔",
    ]

    RAIN_NO = [
        "Hayır, {time_phrase} {location}'da yağmur yağmayacak. Sıkıntı yok! 😊",
        "Yok yok, {time_phrase} {location}'da kuru bir hava var. Rahat ol! 👍",
        "Hayır, {time_phrase} {location}'da şemsiyeye gerek yok. Güvenle çıkabilirsin! ☀️",
        "Kesinlikle hayır! {time_phrase} {location}'da yağmur endişesi yok. 🌤️",
        "Hayır canım, {time_phrase} {location}'da yağmur yok. Merak etme! 😌",
        "{time_phrase} {location}'da yağmur yok, rahatça çıkabilirsin! 🎉",
    ]

    # ============ EVET/HAYIR CEVAPLARI (KAR) ============
    SNOW_YES = [
        "Evet, {time_phrase} {location}'da kar yağacak! Sıcak giyinin! ❄️",
        "Maalesef evet, {time_phrase} {location}'da kar bekleniyor. Kalın mont gerek! ⛄",
        "Evet, {time_phrase} {location}'da kar yağışı var. Kaygan yerlere dikkat! 🌨️",
        "Kesinlikle {time_phrase} {location}'da kar yağacak! Hazırlıklı ol! ❄️",
        "Evet, {time_phrase} {location}'da beyaz bir gün olacak! Sıcak tut kendini! ⛄",
    ]

    SNOW_NO = [
        "Hayır, {time_phrase} {location}'da kar yağmayacak. Sıkıntı yok! 😊",
        "Yok, {time_phrase} {location}'da kar beklentisi yok. Rahat ol! 👍",
        "Hayır, {time_phrase} {location}'da kar yok. Keşke olsaydı! 😅",
        "Kesinlikle hayır! {time_phrase} {location}'da kar endişesi yok. ☀️",
        "Hayır canım, {time_phrase} {location}'da kar yok. Merak etme! 🌤️",
    ]

    # ============ EVET/HAYIR CEVAPLARI (GÜNEŞ) ============
    SUN_YES = [
        "Evet, {time_phrase} {location}'da güneşli olacak! Harika bir gün! ☀️",
        "Kesinlikle {time_phrase} {location}'da güneş açık! Güneş gözlüğünü al! 😎",
        "Evet, {time_phrase} {location}'da pırıl pırıl hava var! Tadını çıkar! 🌞",
        "Evet, {time_phrase} {location}'da tertemiz hava! Dışarıda olmak için ideal! ☀️",
        "Kesinlikle {time_phrase} {location}'da güneşli! Güneş kremi sürmeyi unutma! 🧴",
    ]

    SUN_NO = [
        "Hayır, {time_phrase} {location}'da bulutlar var. Güneşli değil. ☁️",
        "Maalesef hayır, {time_phrase} {location}'da kapalı bir hava var. 🌥️",
        "Hayır, {time_phrase} {location}'da güneş yok. Bulutlu bir gün. ☁️",
        "Kesinlikle hayır! {time_phrase} {location}'da bulutlar kaplamış her yeri. 🌫️",
        "Hayır canım, {time_phrase} {location}'da güneş görünmüyor bugün. 😔",
    ]

    # ============ EVET/HAYIR CEVAPLARI (SOĞUK) ============
    COLD_YES = [
        "Evet, {time_phrase} {location}'da soğuk! Kalın giy! 🧥",
        "Kesinlikle {time_phrase} {location}'da soğuk! Mont çıkarma! ❄️",
        "Evet, {time_phrase} {location}'da üşütücü bir hava var. Dikkat et! 🥶",
        "Maalesef evet, {time_phrase} {location}'da soğuklar bastırmış. Sıcak tut! ☕",
        "Evet, {time_phrase} {location}'da buz gibi! Atkı-bere şart! 🧣",
    ]

    COLD_NO = [
        "Hayır, {time_phrase} {location}'da soğuk değil. İdeal sıcaklık! 😊",
        "Yok, {time_phrase} {location}'da rahat bir hava var. Endişelenme! 👍",
        "Hayır, {time_phrase} {location}'da soğuktan korkmana gerek yok! 🌤️",
        "Kesinlikle hayır! {time_phrase} {location}'da konforlu bir sıcaklık. ☀️",
        "Hayır canım, {time_phrase} {location}'da gayet ılık. Rahat ol! 😌",
    ]

    # ============ EVET/HAYIR CEVAPLARI (SICAK) ============
    HOT_YES = [
        "Evet, {time_phrase} {location}'da sıcak! Bol su iç! 💧",
        "Kesinlikle {time_phrase} {location}'da sıcak! Serinle! ☀️",
        "Evet, {time_phrase} {location}'da kavurucu! Klimayı aç! 🥵",
        "Maalesef evet, {time_phrase} {location}'da fırın gibi! Dikkat et! 🔥",
        "Evet, {time_phrase} {location}'da terletici bir sıcak var! Su tüket! 💦",
    ]

    HOT_NO = [
        "Hayır, {time_phrase} {location}'da sıcak değil. Rahat bir hava! 😊",
        "Yok, {time_phrase} {location}'da ılık bir sıcaklık var. İyi hava! 👍",
        "Hayır, {time_phrase} {location}'da sıcaktan korkmana gerek yok! 🌤️",
        "Kesinlikle hayır! {time_phrase} {location}'da konforlu bir sıcaklık. ☀️",
        "Hayır canım, {time_phrase} {location}'da normal seviyede. Rahat ol! 😌",
    ]

    # ============ EVET/HAYIR CEVAPLARI (RÜZGAR) ============
    WIND_YES = [
        "Evet, {time_phrase} {location}'da rüzgarlı! Şapkan uçabilir! 💨",
        "Kesinlikle {time_phrase} {location}'da rüzgar var! Dikkatli ol! 🌬️",
        "Evet, {time_phrase} {location}'da esintili! Saçların dağılabilir! 💨",
        "Maalesef evet, {time_phrase} {location}'da fırtınamsı! Hazırlıklı ol! 🌪️",
        "Evet, {time_phrase} {location}'da rüzgar kuvvetli! Hafif eşyaları sabitle! 💨",
    ]

    WIND_NO = [
        "Hayır, {time_phrase} {location}'da rüzgar yok. Sakin bir hava! 😊",
        "Yok, {time_phrase} {location}'da durgun bir hava var. Rahat ol! 👍",
        "Hayır, {time_phrase} {location}'da meltem bile yok! 🍃",
        "Kesinlikle hayır! {time_phrase} {location}'da rüzgar endişesi yok. 🌤️",
        "Hayır canım, {time_phrase} {location}'da rüzgar yok. Sakin ol! 😌",
    ]

    @staticmethod
    def get_simple_weather_tr(summary):
        """İngilizce hava durumunu Türkçeye çevir"""
        summary_lower = summary.lower()
        for eng, tr in OptimizedResponseEngine.WEATHER_TR.items():
            if eng in summary_lower:
                return tr
        return summary.lower()

    @staticmethod
    def get_time_phrase(time_str, hour):
        """Zaman ifadesini Türkçeye çevir"""
        if hour is not None:
            return f"saat {hour}:00"

        mapping = {
            "now": "",
            "today": "bugün",
            "tomorrow": "yarın",
            "yesterday": "dün",
            "morning": "sabah",
            "noon": "öğlen",
            "evening": "akşam",
            "night": "gece",
            "this_week": "bu hafta",
            "next_week": "gelecek hafta",
            "weekend": "hafta sonu",
            "monday": "pazartesi",
            "tuesday": "salı",
            "wednesday": "çarşamba",
            "thursday": "perşembe",
            "friday": "cuma",
            "saturday": "cumartesi",
            "sunday": "pazar"
        }

        return mapping.get(time_str, "")

    @staticmethod
    def generate_simple_response(location, time_str, temp, summary, time_phrase = ""):
        """
        ✨ KISA VE ÖZ CEVAP (Normal Sorular İçin)
        =========================================
        Format: "İstanbul'da hava 32°C ve güneşli. ☀️"
        ✅ HER ZAMAN LOKASYON ADI + EMOJİ
        """
        # Hava durumunu Türkçeye çevir
        weather_tr = OptimizedResponseEngine.get_simple_weather_tr(summary)

        # Emoji seç
        emoji = OptimizedResponseEngine.get_weather_emoji(summary, temp)

        # ✅ LOKASYON HER ZAMAN EKLENİYOR
        loc_str = f"{location}'da" if location else ""

        # Zaman formatı
        time_prefix = ""
        if time_str and time_str != 'şu anda':
            time_prefix = f"{time_str} "

        # Final cümle (LOKASYON + ZAMAN + SICAKLIK + HAVA + EMOJİ)
        response = f"{time_phrase} {loc_str} {time_prefix}hava {round(temp)}°C ve {weather_tr}. {emoji}".strip()

        # İlk harfi büyük yap
        if response:
            response = response[0].upper() + response[1:]

        return response

    @staticmethod
    def generate_yes_no_response(query_lower, temp, summary, weather_obj, location, time_phrase):
        """
        🎭 UZUN VE İNSANSI CEVAP (Evet/Hayır Soruları)
        ==============================================
        ✅ LOKASYON ADI EKLENEREK
        """
        # YAĞMUR SORUSU
        if has_word(query_lower,['yağmur', 'yağmurlu','yağmurlumu','yağış', 'yağışlı','yağışlımı']):
            precip = getattr(weather_obj, 'precipitation', None)
            precip_val = precip.total if precip and hasattr(precip, 'total') else 0

            if precip_val > 0 or 'rain' in summary.lower():
                return random.choice(OptimizedResponseEngine.RAIN_YES).format(time_phrase=time_phrase, location=location)
            else:
                return random.choice(OptimizedResponseEngine.RAIN_NO).format(time_phrase=time_phrase, location=location)

        # KAR SORUSU
        elif has_word(query_lower,['kar', 'karmı', 'karlı', 'karlımı']):
            if 'snow' in summary.lower():
                return random.choice(OptimizedResponseEngine.SNOW_YES).format(time_phrase=time_phrase, location=location)
            else:
                return random.choice(OptimizedResponseEngine.SNOW_NO).format(time_phrase=time_phrase, location=location)

        # GÜNEŞ SORUSU
        elif has_word(query_lower,['güneşli','güneşlimi','güneş','güneşmi']):
            if 'sunny' in summary.lower() or 'clear' in summary.lower():
                return random.choice(OptimizedResponseEngine.SUN_YES).format(time_phrase=time_phrase, location=location)
            else:
                return random.choice(OptimizedResponseEngine.SUN_NO).format(time_phrase=time_phrase, location=location)

        # SOĞUK SORUSU
        elif has_word(query_lower,['soğuk','soğukmu']):
            if temp < 10:
                return random.choice(OptimizedResponseEngine.COLD_YES).format(time_phrase=time_phrase, location=location)
            else:
                return random.choice(OptimizedResponseEngine.COLD_NO).format(time_phrase=time_phrase, location=location)

        # SICAK SORUSU
        elif has_word(query_lower,['sıcak','sıcakmı']):
            if temp > 28:
                return random.choice(OptimizedResponseEngine.HOT_YES).format(time_phrase=time_phrase, location=location)
            else:
                return random.choice(OptimizedResponseEngine.HOT_NO).format(time_phrase=time_phrase, location=location)

        # RÜZGAR SORUSU
        elif has_word(query_lower,['rüzgar', 'rüzgarmı','rüzgarlı', 'rüzgarlımı', 'esiyor','esiyormu', 'esecek', 'esecekmi']):
            wind_speed = getattr(getattr(weather_obj, 'wind', None), 'speed', 0)
            if wind_speed > 7:
                return random.choice(OptimizedResponseEngine.WIND_YES).format(time_phrase=time_phrase, location=location)
            else:
                return random.choice(OptimizedResponseEngine.WIND_NO).format(time_phrase=time_phrase, location=location)

        # GENEL DURUM
        else:
            weather_tr = OptimizedResponseEngine.get_simple_weather_tr(summary)
            emoji = OptimizedResponseEngine.get_weather_emoji(summary, temp)
            return f"{time_phrase} {location}'da hava {round(temp)}°C ve {weather_tr}. {emoji}"

    @staticmethod
    def generate_technical_details(temp, summary, weather_obj):
        """📊 TEKNİK DETAYLAR ŞABLONU"""
        # Hissedilen sıcaklık ve nem ücretsiz pakette gelmiyor (hep N/A yazıyordu), yerine yağış eklendi
        wind = getattr(weather_obj, 'wind', None)
        wind_speed = getattr(wind, 'speed', 'N/A') if wind else 'N/A'
        precip = getattr(weather_obj, 'precipitation', None)
        precip_val = getattr(precip, 'total', 0) if precip else 0

        return (
            f"\n📊 Teknik Detaylar:\n"
            f"   🌡️  Sıcaklık: {round(temp, 1)}°C\n"
            f"   💧 Yağış: {precip_val} mm\n"
            f"   💨 Rüzgar: {wind_speed} m/s\n"
            f"   ☁️  Durum: {summary}"
        )


# ==================== ANA SINIF ====================

class WeatherAssistant:
    """Türkçe Hava Durumu Asistanı - Optimize Versiyon v6.2"""

    def __init__(self):
        self.cache_file = CACHE_FILE
        self.location_cache = self._load_cache()
        self.last_location = None
        self.geolocator = Nominatim(user_agent="weather_app_turkey_v6.2")
        self.weather_api = Meteosource(API_KEY, tiers.FREE)
        # Kesme işaretsiz yazılan kelimeler için sadece bulunma ekleri ("kadıköyde").
        # "a", "e", "ın" gibi ekler "Ankara" -> "Ankar" hatasına sebep oluyordu.
        self.city_suffixes = [
            "daki", "deki", "taki", "teki", "nda", "nde", "da", "de", "ta", "te"
        ]

    def _load_cache(self):
        if os.path.exists(self.cache_file):
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}

    def _save_cache(self):
        with open(self.cache_file, 'w', encoding='utf-8') as f:
            json.dump(self.location_cache, f, ensure_ascii=False, indent=2)

    def extract_location(self, text: str) -> Optional[str]:
        text_lower = turkish_lower(text)
        words = text.split()
        potential_locations = []

        # Kesme işareti olan kelime kesin yer adıdır: İzmir'de, Galata Kulesi'nde
        for idx, word in enumerate(words):
            word_clean = word.strip('.,?!;:').replace('’', "'")
            if "'" in word_clean:
                root = word_clean.split("'")[0]
                if len(root) >= 3 and turkish_lower(root) not in NON_LOCATION_WORDS:
                    if idx > 0 and words[idx - 1][:1].isupper() and turkish_lower(words[idx - 1]) not in NON_LOCATION_WORDS:
                        return f"{words[idx - 1]} {root}"
                    return turkish_title(root) if root.islower() else root

        for word in words:
            word_clean = word.strip('.,?!;:')
            word_lower = turkish_lower(word_clean)

            if word_lower in NON_LOCATION_WORDS:
                continue
            if any(char.isdigit() for char in word_lower):
                continue
            if word_lower in TIME_KEYWORDS:
                continue
            if word_lower in WEATHER_CONDITIONS:
                continue

            for suffix in self.city_suffixes:
                if word_lower.endswith(suffix):
                    root = word_lower[:-len(suffix)]
                    if len(root) >= 3:
                        potential_locations.append(turkish_title(root))
                        break
            else:
                if len(word_clean) >= 3 and word_lower not in WEATHER_KEYWORDS:
                    potential_locations.append(turkish_title(word_clean))

        return potential_locations[0] if potential_locations else None

    def extract_time_reference(self, text: str) -> Tuple[str, Optional[int]]:
        text_lower = turkish_lower(text)
        current = datetime.now()
        current_hour = current.hour

        hour_pattern = r'saat\s*(\d{1,2})'
        hour_match = re.search(hour_pattern, text_lower)
        if hour_match:
            hour = int(hour_match.group(1))
            if hour < int(current_hour) and hour < 12:
                hour += 12

            if 0 <= hour <= 23:
                if 'yarın' in text_lower or 'yarin' in text_lower:
                    return ('tomorrow', hour)
                return ('today', hour)

        sorted_keywords = sorted(TIME_KEYWORDS.items(), key=lambda x: len(x[0]), reverse=True)
        for keyword, time_type in sorted_keywords:
            if keyword in text_lower:
                return (time_type, None)

        return ('now', None)

    def extract_weather_condition(self, text: str) -> List[str]:
        text_lower = turkish_lower(text)
        conditions = []

        sorted_conditions = sorted(WEATHER_CONDITIONS.items(), key=lambda x: len(x[0]), reverse=True)
        for keyword, condition_type in sorted_conditions:
            if keyword in text_lower and condition_type not in conditions:
                conditions.append(condition_type)

        return conditions if conditions else ['general']

    def get_coordinates(self, location_name: str) -> tuple:
        """📍 LOKASYON KOORDİNATI BUL"""
        if location_name in self.location_cache:
            cached = self.location_cache[location_name]
            print(f"✓ Önbellekten alındı: {cached['address']}")
            print(f"✓ Koordinat: {cached['lat']}, {cached['lon']}")
            return cached['lat'], cached['lon']

        print("⏳ Koordinat aranıyor...")
        time.sleep(1)

        try:
            # Önce Türkiye'de ara (yoksa "Kartal" Macaristan'a gidiyordu), bulamazsa dünyada ara
            location = self.geolocator.geocode(location_name, language='tr', country_codes='tr')
            if not location:
                location = self.geolocator.geocode(location_name, language='tr')

            if not location:
                print("✗ Konum bulunamadı")
                return None, None

            print(f"✓ Konum bulundu: {location.address}")
            print(f"✓ Koordinat: {location.latitude}, {location.longitude}")

            self.location_cache[location_name] = {
                'address': location.address,
                'lat': location.latitude,
                'lon': location.longitude
            }
            self._save_cache()
            print("💾 Koordinat önbelleğe kaydedildi")

            return location.latitude, location.longitude

        except Exception as e:
            print(f"✗ Koordinat hatası: {e}")
            return None, None

    def get_hour_range_for_time(self, time_type: str) -> Tuple[int, int]:
        ranges = {
            'morning': (6, 12),
            'noon': (12, 15),
            'evening': (15, 20),
            'night': (20, 6)
        }
        return ranges.get(time_type, (None, None))

    def get_weather(self, lat: float, lon: float, time_ref: str, hour: Optional[int],
                    conditions: List[str], is_yes_no: bool, original_query: str, location: str):
        """🎯 OPTİMİZE HAVA DURUMU CEVAP SİSTEMİ"""
        try:
            forecast = self.weather_api.get_point_forecast(
                lat=lat,
                lon=lon,
                sections=[sections.CURRENT, sections.HOURLY, sections.DAILY],
                tz='Europe/Istanbul',
                lang=langs.ENGLISH,
                units=units.METRIC
            )

            current = forecast.current
            hourly = forecast.hourly
            daily = forecast.daily

            print("\n" + "=" * 70)

            if hour is not None:
                self._show_hourly_forecast_optimized(
                    hourly, time_ref, hour, is_yes_no, original_query, location
                )
            elif time_ref in ['morning', 'noon', 'evening', 'night']:
                self._show_time_range_forecast_optimized(
                    hourly, time_ref, is_yes_no, original_query, location
                )
            else:
                self._show_current_or_daily_optimized(
                    current, daily, time_ref, is_yes_no, original_query, location
                )

            print("=" * 70 + "\n")

        except Exception as e:
            print(f"✗ Hava durumu hatası: {e}")

    def _show_hourly_forecast_optimized(self, hourly, time_ref: str, hour: int,
                                        is_yes_no: bool, query: str, location: str):
        """🎯 Saatlik tahmin"""
        target_hour = None
        now = datetime.now()

        for h in hourly:
            if isinstance(h.date, str):
                h_time = datetime.fromisoformat(h.date)
            else:
                h_time = h.date

            if time_ref == 'today' and h_time.day == now.day and h_time.hour == hour:
                target_hour = h
                break
            elif time_ref == 'tomorrow':
                tomorrow = now + timedelta(days=1)
                if h_time.day == tomorrow.day and h_time.hour == hour:
                    target_hour = h
                    break

        if not target_hour:
            print(f"⚠️ Maalesef saat {hour}:00 için tahmin bulunamadı!")
            return

        temp = getattr(target_hour, 'temperature', 20)
        summary = getattr(target_hour, 'summary', 'Cloudy')

        time_str = f"{'yarın' if time_ref == 'tomorrow' else 'bugün'} saat {hour}:00'de"

        # --- BURAYA EKLE: ZAMANı HAZIRLA ---
        time_phrase = OptimizedResponseEngine.get_time_phrase(time_ref, hour)

        if is_yes_no:
            # time_phrase PARAMETRESI EKLE
            response = OptimizedResponseEngine.generate_yes_no_response(
                turkish_lower(query), temp, summary, target_hour, location, time_phrase)
        else:
            # time_phrase PARAMETRESI EKLE
            response = OptimizedResponseEngine.generate_simple_response(
                location, "", temp, summary, time_phrase)

        print(cevabi_duzelt(response, location))

        tech_details = OptimizedResponseEngine.generate_technical_details(
            temp, summary, target_hour
        )
        print(tech_details)

    def _show_time_range_forecast_optimized(self, hourly, time_ref: str, is_yes_no: bool, query: str, location: str, hour=None):

        start_h, end_h = self.get_hour_range_for_time(time_ref)
        relevant_hours = []
        for idx, h in enumerate(hourly):
            if idx >= 24: break
            h_time = datetime.fromisoformat(h.date) if isinstance(h.date, str) else h.date

            if time_ref == 'night' and start_h > end_h:
                if h_time.hour >= start_h or h_time.hour < end_h: relevant_hours.append(h)
            else:
                if start_h <= h_time.hour < end_h: relevant_hours.append(h)

        if not relevant_hours:
            print(f"⚠️ {time_ref.title()} için tahmin bulunamadı")
            return

        avg_temp = round(sum(getattr(h, 'temperature', 0) for h in relevant_hours) / len(relevant_hours), 1)
        first_summary = getattr(relevant_hours[0], 'summary', 'Cloudy')
        # --- BURADA ZAMAN DİLİMİ METNİNİ HAZIRLA: ---
        time_phrase = OptimizedResponseEngine.get_time_phrase(time_ref, hour)

        if is_yes_no:
            response = OptimizedResponseEngine.generate_yes_no_response(
                turkish_lower(query), avg_temp, first_summary, relevant_hours[0], location, time_phrase)
        else:
            response = OptimizedResponseEngine.generate_simple_response(
            location, "", avg_temp, first_summary, time_phrase)

        print(cevabi_duzelt(response, location))

        tech_details = OptimizedResponseEngine.generate_technical_details(
            avg_temp, first_summary, relevant_hours[0]
        )
        print(tech_details)

    def _show_current_or_daily_optimized(self, current, daily, time_ref: str,
                                         is_yes_no: bool, query: str, location: str):
        """🎯 Şu anki/günlük hava"""
        if time_ref in ['now', 'today']:
            temp = getattr(current, 'temperature', 20)
            summary = getattr(current, 'summary', 'Cloudy')

            time_str = 'şu anda' if time_ref == 'now' else 'bugün'

            # --- BURAYA EKLE: ZAMANı HAZIRLA ---
            time_phrase = OptimizedResponseEngine.get_time_phrase(time_ref, None)

            if is_yes_no:
                # time_phrase PARAMETRESI EKLE
                response = OptimizedResponseEngine.generate_yes_no_response(
                    turkish_lower(query), temp, summary, current, location, time_phrase)
            else:
                # time_phrase PARAMETRESI EKLE
                response = OptimizedResponseEngine.generate_simple_response(
                    location, "", temp, summary, time_phrase)

            print(cevabi_duzelt(response, location))

            tech_details = OptimizedResponseEngine.generate_technical_details(
                temp, summary, current
            )
            print(tech_details)

        else:
            # Önceden sadece "yarın" vardı, hafta sonu ve gün isimleri cevapsız kalıyordu
            gun = self.get_day_index(time_ref)
            if gun is None or gun >= len(daily) or not hasattr(daily[gun], "all_day"):
                print("⚠️ Bu zaman için tahmin yok (sadece bugünden itibaren 7 gün görülebiliyor)")
                return

            min_temp = getattr(daily[gun].all_day, 'temperature_min', 15)
            max_temp = getattr(daily[gun].all_day, 'temperature_max', 25)
            weather = getattr(daily[gun].all_day, 'weather', 'Cloudy')

            avg_temp = round((min_temp + max_temp) / 2, 1)

            # --- BURAYA EKLE: ZAMANı HAZIRLA ---
            time_phrase = OptimizedResponseEngine.get_time_phrase(time_ref, None)

            if is_yes_no:
                # time_phrase PARAMETRESI EKLE
                response = OptimizedResponseEngine.generate_yes_no_response(
                    turkish_lower(query), avg_temp, weather, daily[gun].all_day, location, time_phrase)
            else:
                # time_phrase PARAMETRESI EKLE
                response = OptimizedResponseEngine.generate_simple_response(
                    location, '', avg_temp, weather, time_phrase)

            print(cevabi_duzelt(response, location))

            tech_details = OptimizedResponseEngine.generate_technical_details(
                avg_temp, weather, daily[gun].all_day
            )
            print(tech_details)

    def get_day_index(self, time_ref: str) -> Optional[int]:
        """Günlük tahmin listesinde kaçıncı gün: 0 = bugün, 1 = yarın ..."""
        days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
        today = datetime.now().weekday()
        if time_ref == 'tomorrow':
            return 1
        if time_ref == 'weekend':
            return 0 if today == 6 else (5 - today) % 7
        if time_ref in days:
            return (days.index(time_ref) - today) % 7
        return None

    def process_query(self, user_input: str):
        """Ana işlem"""
        print("\n" + "=" * 70)
        print(f"🔍 Sorgu: {user_input}")
        print("=" * 70)

        if not is_weather_related(user_input):
            print("\n❌ Bu soru hava durumu ile alakalı değil.")
            return

        print("✓ Hava durumu sorusu tespit edildi")

        location = self.extract_location(user_input)

        if not location:
            if self.last_location:
                location = self.last_location
                print(f"✓ Son kullanılan lokasyon: {location}")
            else:
                location = input("\n📍 Hangi lokasyon için?: ").strip()
                if not location:
                    print("❌ Lokasyon belirtilmedi.")
                    return
                self.last_location = location
                print(f"✓ Lokasyon kaydedildi: {location}")
        else:
            print(f"✓ Lokasyon: {location}")
            self.last_location = location

        time_ref, hour = self.extract_time_reference(user_input)
        conditions = self.extract_weather_condition(user_input)
        is_yes_no = is_yes_no_question(user_input)

        lat, lon = self.get_coordinates(location)
        if not lat or not lon:
            print(f"\n❌ {location} için koordinat bulunamadı.")
            return

        self.get_weather(lat, lon, time_ref, hour, conditions, is_yes_no, user_input, location)


# ==================== MAIN ====================

def main():
    """Ana program"""
    print("=" * 70)
    print("🤖 TÜRKÇE HAVA DURUMU ASİSTANI v6.2 - OPTİMİZE VERSİYON")
    print("=" * 70)
    print("YENİ ÖZELLİKLER:")
    print("  • ⚡ Normal sorular: Lokasyon + Emoji + Kısa cevap")
    print("  • 🎭 Evet/Hayır soruları: Lokasyon + Uzun cevap")
    print("  • 📊 Hava durumuna göre emoji desteği")
    print("=" * 70)
    print("\nÖrnekler:")
    print("  Normal: 'İstanbul'da hava nasıl?' → İstanbul'da hava 25°C ve güneşli. ☀️")
    print("  Evet/Hayır: 'Ankara'da yağmur var mı?' → Hayır, Ankara'da yağmur yok. 😊")
    print("=" * 70)

    # Asistan bir kere oluşturuluyor, böylece son sorulan şehir hatırlanıyor
    assistant = WeatherAssistant()

    while True:
        soru = input("\n💬 Sorunuzu girin (çıkmak için 'q'): ").strip()
        if soru.lower() in ['q', 'quit', 'exit', 'çık']:
            print("\n👋 Görüşmek üzere! İyi günler! 🌤️")
            break
        if not soru:
            continue
        assistant.process_query(soru)


if __name__ == "__main__":
    main()
