#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🚌 TÜRKÇE ROTA ASISTANI v5.0 - HAVA DURUMU MODELI
==================================================
"""

import os
import re
from typing import Optional, Tuple
from datetime import datetime, timedelta
from dotenv import load_dotenv
from rota_bulucu_2 import RouteAssistant

load_dotenv()

# ==================== SABITLER ====================

NON_LOCATION_WORDS = {
    'nasıl', 'nasil', 'giderim', 'gider', 'gidebilir', 'gidersem', 'gitmek',
    'ne', 'nedir', 'nereden', 'nereye', 'neresi', 'nasıl', 'kaç', 'kadar',
    'mı', 'mi', 'mu', 'mü', 'var', 'yok', 'var mı', 'yok mu',
    'var mı', 'olacak', 'olur', 'oldu', 'oluyor', 'mi', 'mi', 'mu', 'mü',
    'saat', 'saat kaçta', 'hangi', 'saatte', 'şimdi', 'şu an', 'şuan',
    'bugün', 'bugun', 'yarın', 'yarin', 'dün', 'dun', 'haftaya', 'haftaya',
    'pazar', 'pazartesi', 'salı', 'çarşamba', 'perşembe', 'cuma', 'cumartesi',
    'sabah', 'aksam', 'akşam', 'gece', 'öğlen', 'ogle', 'öğleden', 'ogleden',
    'da', 'de', 'dan', 'den', 'tan', 'ten', 'ya', 'ye', 'na', 'ne',
    'a', 'e', 'ı', 'i', 'u', 'ü', 'ben', 'sen', 'o', 'beni',
    'gidilir', 'istiyorum', 'gidebilirim', 'ulaşırım', 'varırım'
}

LOCATION_KEYWORDS = {
    'sokak': True, 'cadde': True, 'bulvar': True, 'yol': True, 'yolu': True,
    'mahalle': True, 'mahallesi': True, 'bölge': True, 'semt': True,
    'ilçe': True, 'ilçesi': True, 'şehir': True, 'kent': True,
    'ülke': True, 'kıta': True, 'memleket': True,
    'meydan': True, 'meydanı': True, 'alan': True, 'alanı': True,
    'park': True, 'parkı': True, 'bahçe': True, 'bahçesi': True,
    'hastane': True, 'hastanesi': True, 'klinik': True, 'kliniği': True,
    'okul': True, 'okulu': True, 'üniversite': True, 'üniversitesi': True,
    'akademi': True, 'akademisi': True, 'enstitü': True, 'enstitüsü': True,
    'müze': True, 'müzesi': True, 'kütüphane': True, 'kütüphanesi': True,
    'sinema': True, 'sineması': True, 'tiyatro': True, 'tiyatrosu': True,
    'stadyum': True, 'stadyumu': True, 'arena': True, 'arenası': True,
    'cami': True, 'camii': True, 'kilise': True, 'kilisesi': True,
    'terminal': True, 'terminali': True, 'istasyon': True, 'istasyonu': True,
    'havalimanı': True, 'havalimanında': True, 'liman': True, 'limanı': True,
    'polis': True, 'karakol': True, 'itfaiye': True, 'itfaiyede': True,
    'pazarı': True, 'pazarında': True, 'çarşı': True, 'çarşıda': True,
    'mağaza': True, 'mağazası': True, 'dükkân': True, 'dükkânı': True,
    'restoran': True, 'restoranı': True, 'kafe': True, 'kafesi': True,
    'bar': True, 'barı': True, 'kahvehane': True, 'kahvesi': True,
    'otel': True, 'oteli': True, 'pansiyon': True, 'pansiyonu': True,
    'plaj': True, 'plajı': True, 'dağ': True, 'dağı': True,
    'tepe': True, 'tepesi': True, 'vadi': True, 'vadisi': True,
    'nehir': True, 'nehri': True, 'göl': True, 'gölü': True,
    'orman': True, 'ormanı': True, 'bina': True, 'binası': True,
    'köprü': True, 'köprüsü': True, 'tünel': True, 'tüneli': True,
    'otopark': True, 'durak': True, 'durakta': True
}

START_SUFFIXES = [
    'dan', 'den', 'tan', 'ten',
    "'dan", "'den", "'tan", "'ten", "'ndan", "'nden"
]

END_SUFFIXES = [
    'ya', 'ye',  # önce iki harfli yönelme ekleri
    'a', 'e',  # tek harfli yönelme
    'na', 'ne',  # kaynaşmalı
]

# Kesme işaretli yönelme ekleri: Kadıköy'e, Bostancı'ya, Eminönü'ne
APOSTROPHE_END_SUFFIXES = ["a", "e", "ya", "ye", "na", "ne"]


# ==================== YARDIMCI FONKSİYONLAR ====================

def turkish_lower(text: str) -> str:
    """Türkçe karakterlere uygun lowercase"""
    text = text.replace('İ', 'i')
    text = text.replace('I', 'ı')
    return text.lower()


def remove_punctuation(text: str) -> str:
    """Noktalama işaretlerini kaldır"""
    return re.sub(r"[.,?!;:'\"]", '', text)


def remove_unwanted(text: str) -> str:
    """Noktalama işaretlerini kaldır ve istenmeyen kelimeleri çıkar"""
    # Kesme işareti artık silinmiyor: "Kadıköy'e" -> "Kadıköye" -> "Kadıkö" hatası buradan geliyordu
    text = re.sub(r"[.,?!;:\"]", '', text).replace('’', "'")
    unwanted = NON_LOCATION_WORDS
    pattern = r"(?<![\w'])(" + '|'.join(unwanted) + r")(?![\w'])"
    text = re.sub(pattern, '', text, flags=re.IGNORECASE)
    return ' '.join(text.split())


def varis_eki_kes(word: str) -> str:
    """'kadıköye' -> 'kadıköy', 'bostancıya' -> 'bostancı', 'eminönüne' -> 'eminönü'"""
    if "'" in word:
        return word.split("'")[0]
    low = turkish_lower(word)
    vowels = 'aeıioöuü'
    if len(low) >= 4 and low.endswith(('na', 'ne')) and low[-3] in 'ıiuü':
        return word[:-2]
    if len(low) >= 4 and low.endswith(('ya', 'ye')) and low[-3] in vowels:
        if turkish_lower(word[:-1]).endswith(('öy', 'oy', 'üy')):
            return word[:-1]
        return word[:-2]
    if len(low) >= 4 and low.endswith(('a', 'e')) and low[-2] not in vowels:
        return word[:-1]
    return word


def onceki_kelimeler(words: list, idx: int, root: str) -> str:
    """'Sabiha Gökçen Havalimanı'na' -> önceki büyük harfli kelimeleri de ekle"""
    parts = [root]
    for prev in reversed(words[:idx]):
        if prev[:1].isupper() and "'" not in prev and not any(c.isdigit() for c in prev):
            parts.insert(0, prev)
        else:
            break
    return ' '.join(p[:1].upper() + p[1:] for p in parts)


def zaman_bul(query: str) -> Tuple[Optional[str], str]:
    """'yarın sabah' -> ('08:00', 'tomorrow'), 'akşam 7'de' -> ('19:00', 'today')"""
    q = turkish_lower(query)
    day = 'tomorrow' if re.search(r'\byar[ıi]n\b', q) else 'today'
    saat = None
    m = (re.search(r'saat\s*(\d{1,2})(?:[:.](\d{2}))?', q)
         or re.search(r'\b(\d{1,2})[:.](\d{2})\b', q)
         or re.search(r"\b(\d{1,2})'?(?:da|de|ta|te)\b", q))
    if m:
        groups = m.groups()
        hour = int(groups[0])
        minute = int(groups[1]) if len(groups) > 1 and groups[1] else 0
        if re.search(r'\b(akşam|aksam|gece|öğleden)\b', q) and hour < 12:
            hour += 12
        if hour <= 23:
            saat = f"{hour:02d}:{minute:02d}"
    else:
        for kelime, s in [('sabah', '08:00'), ('öğlen', '12:00'), ('akşam', '19:00'), ('aksam', '19:00'), ('gece', '22:00')]:
            if re.search(rf'\b{kelime}\b', q):
                saat = s
                break
    if saat is None and day == 'tomorrow':
        saat = datetime.now().strftime('%H:%M')
    return saat, day


def is_location_keyword(word: str) -> bool:
    """Kelimenin lokasyon keyword'ü olup olmadığını kontrol et"""
    word_lower = turkish_lower(word)
    return word_lower in LOCATION_KEYWORDS


def is_non_location_word(word: str) -> bool:
    """Kelimenin non-location word'ü olup olmadığını kontrol et"""
    word_lower = turkish_lower(word)
    return word_lower in NON_LOCATION_WORDS


# ==================== ÇÜMLE AYIKLAMA ====================

def extract_locations_sentence_parsing(query: str) -> Tuple[Optional[str], Optional[str]]:
    """✅ ÇÜMLE AYIKLAMA - v6.1 Hava Durumu Modelinden Uyarlanmış"""

    print(f"\n🔧 ÇÜMLE AYIKLAMA: '{query}'")

    start = None
    end = None

    real_query = remove_punctuation(query).strip()
    query = remove_unwanted(query).strip()
    words = query.split()

    if len(words) < 2:
        print(f"   ⚠️ Yeterli kelime yok ({len(words)})")
        return start, end

    print(f"   📝 Kelimeler: {words}")

    # ADIM 1: START SUFFIX'İ BUL
    for idx, word in enumerate(words):
        for suffix in sorted(START_SUFFIXES, key=len, reverse=True):
            if turkish_lower(word).endswith(suffix.lower()):
                print(f"   ✓ Suffix '{suffix}' bulundu: '{word}'")

                word_without_suffix = word[:-len(suffix)]
                # "eminönünden" -> "eminönün" değil "eminönü" (iyelikten gelen n)
                if "'" not in word and turkish_lower(word_without_suffix).endswith(('ın', 'in', 'un', 'ün')):
                    word_without_suffix = word_without_suffix[:-1]
                print(f"   ✓ Kelime - Suffix: '{word_without_suffix}'")

                # Önceki kelime sadece büyük harfliyse eklenir ("İTÜ Ayazağa"), "9'da Şişli" olmasın
                start = onceki_kelimeler(words, idx, word_without_suffix)

                print(f"   ✅ BAŞLANGIÇ: {start}")

                # Başlangıçtan önceki kelimeler de aranıyor: "Kadıköy'e Taksim'den" gibi ters sıra
                start_first_idx = idx - (len(start.split()) - 1)
                remaining_words = words[:start_first_idx] + words[idx + 1:]
                print(f"   📝 Kalan: {remaining_words}")

                if not remaining_words:
                    print(f"   ⚠️ Kalan kelime yok")
                    return start, end

                # Kesme işaretli varış: Kadıköy'e, Bostancı'ya, Galata Kulesi'ne
                for end_idx, end_word in enumerate(remaining_words):
                    if "'" in end_word and turkish_lower(end_word.split("'", 1)[1]) in APOSTROPHE_END_SUFFIXES:
                        end = onceki_kelimeler(remaining_words, end_idx, end_word.split("'")[0])
                        print(f"   ✅ VARMIŞ: {end}")
                        return start, end

                # End suffix'i ara
                for end_idx, end_word in enumerate(remaining_words):
                    for end_suffix in sorted(END_SUFFIXES, key=len, reverse=True):
                        if turkish_lower(end_word).endswith(end_suffix.lower()):
                            word_without_end_suffix = end_word[:-len(end_suffix)]
                            print(f"   ✓ End-suffix '{end_suffix}' bulundu: '{end_word}' → '{word_without_end_suffix}'")

                            if is_location_keyword(word_without_end_suffix):
                                print(f"   ✓ '{word_without_end_suffix}' KEYWORD")

                                if end_idx > 0:
                                    end_prev_word = remaining_words[end_idx - 1]
                                    end = f"{end_prev_word.capitalize()} {word_without_end_suffix.capitalize()}"
                                else:
                                    end = word_without_end_suffix.capitalize()

                                print(f"   ✅ VARMIŞ: {end}")
                                return start, end

                # Fallback: KEYWORD ara
                print(f"   🔍 KEYWORD ARA...")
                for kw_idx, kw_word in enumerate(remaining_words):
                    if is_location_keyword(kw_word):
                        print(f"   ✓ Keyword '{kw_word}' bulundu")

                        if kw_idx > 0:
                            kw_prev = remaining_words[kw_idx - 1]
                            end = f"{kw_prev.capitalize()} {kw_word.capitalize()}"
                        else:
                            end = kw_word.capitalize()

                        print(f"   ✅ VARMIŞ (keyword): {end}")
                        return start, end

                break

    print(f"   ❌ START SUFFIX bulunamadı")
    return start, end


# ==================== REGEX FALLBACK ====================

def extract_locations_regex_fallback(query: str, base_start, base_end) -> Tuple[Optional[str], Optional[str]]:
    """⚠️ REGEX FALLBACK - Çümle ayıklama başarısız olursa"""

    print(f"\n⚠️ REGEX FALLBACK: '{query}'")

    real_query = remove_punctuation(query).strip()
    query = remove_unwanted(query).strip()
    end = None  # tanımlı değildi, tek yer söylenince UnboundLocalError veriyordu

    start_pattern = r"(\b[A-ZÇĞİÖŞÜa-zçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜa-zçğıöşü]+)*)['\s]*(?:dan|den|tan|ten|ağadan|ığından|ından|adan|ıdan)"

    start_match = re.search(start_pattern, query, re.IGNORECASE)
    start = start_match.group(1).strip().title() if start_match else None

    if start:
        print(f"   ✅ BAŞLANGIÇ (regex): {start}")

    if start_match:
        remaining = query[start_match.end():].strip()
        print(f"   📝 Kalan (regex): {remaining}")

        end_pattern = r"([A-ZÇĞİÖŞÜ][a-zçğıöşü]*(?:\s+[A-ZÇĞİÖŞÜ][a-zçğıöşü]*)*)['\s]*(?:ya|ye|na|ne|a|e)(?:\b|$)"
        end_match = re.search(end_pattern, remaining, re.IGNORECASE)

        if end_match:
            matched_word = end_match.group(0).strip()
            end = varis_eki_kes(matched_word).capitalize()
        else:
            end = None

    else:
        words = query.split()
        location_words = [w for w in words if not is_non_location_word(w)]

        if len(location_words) >= 2:
            start = location_words[0].capitalize()
            end = location_words[1].capitalize()
            print(f"   ✅ BAŞLANGIÇ (fallback): {start}")
        elif location_words:
            # Tek kelime yönelme ekliyse ("Kadıköye") varış noktasıdır, başlangıç değil
            word = location_words[0]
            if varis_eki_kes(word) != word:
                end = varis_eki_kes(word).capitalize()
            else:
                start = word.capitalize()
                print(f"   ✅ BAŞLANGIÇ (fallback): {start}")

    if end:
        print(f"   ✅ VARMIŞ (regex): {end}")

    if base_start != None:
        start = base_start
    if base_end != None:
        end = base_end

    return start, end


# ==================== ANA EXTRACT FONKSİYONU ====================

def extract_locations(query: str) -> Tuple[Optional[str], Optional[str]]:
    """🎯 ANA EXTRACT - Cümle Ayıklama + Regex Fallback"""

    print("\n" + "=" * 70)
    print(f"📍 LOKASYON ÇIKARMA: '{query}'")
    print("=" * 70)

    start, end = extract_locations_sentence_parsing(query)

    if start and end:
        print(f"\n✅ BAŞARILI (Çümle Ayıklama)")
        return start, end

    if start or end:
        print(f"\n⚠️ KISMİ BAŞARILI (Çümle Ayıklama)")
        if not end:
            print(f"   ⚠️ VARMIŞ bulunamadı - Regex deneniyor...")

    start_regex, end_regex = extract_locations_regex_fallback(query, start, end)

    if start_regex or end_regex:
        print(f"\n✅ BAŞARILI (Regex Fallback)")
        return start_regex or start, end_regex or end

    print(f"\n❌ BAŞARISIZ - Her iki metod da başarısız")
    return start, end


# ==================== PROCESS_QUERY - ANA FONKSİYON ====================

def process_query(query: str) -> str:
    """
    🎯 ANA KOORDİNATÖR İÇİN PROCESS_QUERY

    Bu fonksiyon:
    1. Query'i analiz eder
    2. Lokasyonları çıkarır
    3. Rota bulur
    4. Sonucu string olarak döndürür
    """

    # Lokasyonları çıkar
    start, end = extract_locations(query)

    # Kontrol et
    if not start or not end:
        return f"""
❌ LOKASYON BULUNAMADI

Başlangıç: {start or 'Bulunamadı'}
Varış: {end or 'Bulunamadı'}

Örnek kullanım:
  ✓ "Taksim'den Kadıköy'e nasıl giderim?"
  ✓ "Maslak'tan Üsküdar'a"
  ✓ "İTÜ Ayazağa'dan Akı Sokak'a"
"""

    try:
        # Rota asistanı çalıştır
        API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")
        assistant = RouteAssistant(API_KEY)

        # "yarın sabah", "saat 9" gibi zamanlar artık rotaya aktarılıyor
        departure_time, day = zaman_bul(query)

        # Rota bilgisi al
        result = assistant.get_route(start, end, departure_time=departure_time, day=day, detailed=False)

        # Önceden hata olunca None dönüyordu ve "ROTA BULUNDU" yazılıyordu
        if result is None or result.startswith("❌"):
            return f"""
❌ ROTA ALINAMADI
📍 {start} → {end}

{result or 'Bilinmeyen hata'}
"""

        return f"""
✅ ROTA BULUNDU
📍 {start} → {end}

{result}
"""

    except Exception as e:
        return f"""
❌ ROTA ARARKEN HATA

Başlangıç: {start}
Varış: {end}

Hata: {str(e)}
"""


if __name__ == "__main__":
    # Eğer direkt bu dosya çalıştırılıyorsa
    while True:
        cumle = input('Sorunuzu giriniz (çıkmak için: q): ').strip()
        if cumle.lower() == 'q':
            print("👋 Hoşça kalın!")
            break
        if not cumle:
            print("⚠️ Lütfen bir soru sorunuz!")
            continue
        result = process_query(cumle)
        print(result)
