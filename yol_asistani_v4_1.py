#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🚌 TÜRKÇE ROTA ASISTANI v5.0 - HAVA DURUMU MODELI
==================================================
"""

import re
from typing import Optional, Tuple
from datetime import datetime, timedelta
from rota_bulucu_2 import RouteAssistant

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
    'a', 'e', 'ı', 'i', 'u', 'ü', 'ben', 'sen', 'o', 'beni'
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
    "'dan", "'den", "'tan", "'ten"
]

END_SUFFIXES = [
    'ya', 'ye',  # önce iki harfli yönelme ekleri
    'a', 'e',  # tek harfli yönelme
    'na', 'ne',  # kaynaşmalı
]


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
    text = re.sub(r"[.,?!;:'\"]", '', text)
    unwanted = NON_LOCATION_WORDS
    pattern = r'\b(' + '|'.join(unwanted) + r')\b'
    text = re.sub(pattern, '', text, flags=re.IGNORECASE)
    return ' '.join(text.split())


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
                print(f"   ✓ Kelime - Suffix: '{word_without_suffix}'")

                if idx > 0:
                    prev_word = words[idx - 1]
                    start = f"{prev_word.capitalize()} {word_without_suffix.capitalize()}"
                else:
                    start = word_without_suffix.capitalize()

                print(f"   ✅ BAŞLANGIÇ: {start}")

                remaining_words = words[idx + 1:]
                print(f"   📝 Kalan: {remaining_words}")

                if not remaining_words:
                    print(f"   ⚠️ Kalan kelime yok")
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
            for suffix in sorted(END_SUFFIXES, key=len, reverse=True):
                if matched_word.lower().endswith(suffix):
                    end = matched_word[:-len(suffix)]
                    break
            else:
                end = matched_word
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
            start = location_words[0].capitalize()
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
        API_KEY = "YOUR_GOOGLE_MAPS_API_KEY"
        assistant = RouteAssistant(API_KEY)

        # Rota bilgisi al
        result = assistant.get_route(start, end, detailed=False)

        # Eğer result None ise
        if result is None:
            return f"""
✅ ROTA BULUNDU
📍 {start} → {end}

(Detaylar RouteAssistant tarafından print edildi)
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
