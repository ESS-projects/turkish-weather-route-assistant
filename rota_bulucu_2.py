#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🚌 TÜRKÇE ROTA ASISTANI - ROTA BULUNAMADIYSA ALTERNATIF ÖNERİ
==============================================================

✅ YENİ ÖZELLIK:
1. ✅ Rota bulunamadığında alternatif lokasyonlar bul
2. ✅ Hangi lokasyondan sorun olduğunu tespit et
3. ✅ Kullanıcıya seçenekleri göster (1. 2. 3. ...)
4. ✅ Seçilen alternatif ile yeniden rota çek

KULLANIM:
    assistant = RouteAssistant(api_key)
    result = assistant.get_route_with_alternatives("Xyz Sokak", "Kadıköy")
"""

import re
import googlemaps
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum

API_KEY = "YOUR_GOOGLE_MAPS_API_KEY"


class TransportMode(Enum):
    """Ulaşım modları"""
    BUS = "🚌"
    METRO = "🚇"
    TRAM = "🚊"
    TRAIN = "🚂"
    FERRY = "⛴️"
    WALKING = "🚶"
    CABLE = "🚡"


class LocationFinder:
    """Lokasyon alternatiflerini bulan sınıf"""

    def __init__(self, api_key: str):
        self.gmaps = googlemaps.Client(key=api_key)

    def find_alternatives(self, location: str, max_results: int = 5) -> List[Dict]:
        """
        Bir lokasyon için alternatif seçenekleri bul

        Args:
            location: Araştırılacak lokasyon
            max_results: Maksimum sonuç sayısı

        Returns:
            Alternatif lokasyonlar listesi
        """
        try:
            results = self.gmaps.geocode(address=location)

            alternatives = []
            for i, result in enumerate(results[:max_results]):
                alternatives.append({
                    'number': i + 1,
                    'formatted_address': result['formatted_address'],
                    'location_type': result['geometry']['location_type'],
                    'lat': result['geometry']['location']['lat'],
                    'lng': result['geometry']['location']['lng'],
                })

            return alternatives

        except Exception as e:
            print(f"   ❌ Lokasyon arama hatası: {e}")
            return []

    def get_location_type(self, location: str) -> str:
        """Lokasyonun türünü belirle"""
        try:
            results = self.gmaps.geocode(address=location)
            if results:
                location_type = results[0]['geometry']['location_type']

                type_map = {
                    'ROOFTOP': 'Kesin Adres (Bina)',
                    'RANGE_INTERPOLATED': 'Enterpolasyonlu (Sokak Aralığı)',
                    'GEOMETRIC_CENTER': 'Geometrik Merkez (Bölge)',
                    'APPROXIMATE': 'Yaklaşık (Geniş Alan)'
                }

                return type_map.get(location_type, location_type)
            return "Bilinmiyor"
        except:
            return "Bilinmiyor"


class RouteProvider:
    """Google Maps'ten rota bilgisi çeken sınıf"""

    def __init__(self, api_key: str):
        self.gmaps = googlemaps.Client(key=api_key)
        self.location_finder = LocationFinder(api_key)
        self.vehicle_map = {
            'BUS': ('🚌', 'Otobüs'),
            'SUBWAY': ('🚇', 'Metro'),
            'TRAM': ('🚊', 'Tramvay'),
            'TRAIN': ('🚂', 'Tren'),
            'FERRY': ('⛴️', 'Vapur'),
            'CABLE_CAR': ('🚡', 'Teleferik'),
            'HEAVY_RAIL': ('🚄', 'Hızlı Tren'),
            'COMMUTER_RAIL': ('🚆', 'Şehirlerarası Tren'),
            'MONORAIL': ('🚝', 'Monoray'),
        }

    def get_route(self, start: str, end: str,
                  departure_time: Optional[str] = None,
                  day: str = 'today') -> Dict:
        """
        Rota al

        Args:
            start: Başlangıç lokasyonu
            end: Bitiş lokasyonu
            departure_time: Çıkış saati (ör: "14:30") - Optional
            day: 'today' veya 'tomorrow' - Default: 'today'

        Returns:
            Rota bilgisi (dict)
        """

        if departure_time:
            hours, minutes = map(int, departure_time.split(':'))
            departure_dt = datetime.now().replace(hour=hours, minute=minutes, second=0)

            if day == 'tomorrow':
                departure_dt += timedelta(days=1)

            if departure_dt < datetime.now():
                departure_dt += timedelta(days=1)
        else:
            departure_dt = datetime.now()

        print(f"\n⏳ Rota aranıyor: {start} → {end}")
        print(f"⏰ Çıkış: {departure_dt.strftime('%d.%m.%Y %H:%M')}")

        try:
            directions = self.gmaps.directions(
                start,
                end,
                mode='transit',
                departure_time=departure_dt,
                language='tr',
                alternatives=True
            )

            if not directions:
                return {
                    'status': 'not_found',
                    'message': '❌ Rota bulunamadı',
                    'start': start,
                    'end': end
                }

            best_route = directions[0]
            route_details = self._parse_route(best_route, start, end)
            return route_details

        except Exception as e:
            error_msg = str(e)

            # Hata türünü tespit et
            if 'NOT_FOUND' in error_msg or 'Zero results' in error_msg:
                return {
                    'status': 'not_found',
                    'message': '❌ Rota bulunamadı',
                    'start': start,
                    'end': end
                }
            else:
                return {
                    'status': 'error',
                    'message': f'❌ Hata: {error_msg}'
                }

    def _parse_route(self, route: Dict, start: str, end: str) -> Dict:
        """Rota verilerini parse et"""

        leg = route['legs'][0]

        total_duration_sec = leg['duration']['value']
        total_duration_min = total_duration_sec // 60
        total_distance_m = leg['distance']['value']
        total_distance_km = round(total_distance_m / 1000, 1)

        start_time_str = leg['departure_time']['text']
        end_time_str = leg['arrival_time']['text']

        steps = self._parse_steps(leg['steps'])

        return {
            'status': 'success',
            'start_location': leg['start_address'],
            'end_location': leg['end_address'],
            'departure_time': start_time_str,
            'arrival_time': end_time_str,
            'total_duration': total_duration_min,
            'total_distance': total_distance_km,
            'steps': steps,
            'summary': self._generate_summary(steps)
        }

    def _parse_steps(self, steps: List) -> List[Dict]:
        """Adımları parse et"""

        parsed_steps = []
        step_number = 1

        for step in steps:
            if 'transit_details' in step:
                transit = step['transit_details']
                line = transit['line']
                vehicle = line['vehicle']

                vehicle_type = vehicle['type']
                emoji, vehicle_name_tr = self.vehicle_map.get(
                    vehicle_type,
                    ('🚌', 'Toplu Taşıma')
                )

                line_name = line.get('short_name', line.get('name', 'Bilinmiyor'))
                start_stop = transit['departure_stop']['name']
                end_stop = transit['arrival_stop']['name']
                departure_time = transit['departure_time']['text']
                arrival_time = transit['arrival_time']['text']

                duration_sec = step['duration']['value']
                duration_min = duration_sec // 60
                num_stops = transit.get('num_stops', 0)

                parsed_steps.append({
                    'type': 'transit',
                    'number': step_number,
                    'transport': f'{emoji} {vehicle_name_tr}',
                    'line': line_name,
                    'agency': line.get('agencies', [{}])[0].get('name', ''),
                    'start_stop': start_stop,
                    'end_stop': end_stop,
                    'departure_time': departure_time,
                    'arrival_time': arrival_time,
                    'duration_minutes': duration_min,
                    'num_stops': num_stops,
                    'instruction': step.get('html_instructions', '')
                })
                step_number += 1

            else:
                if step['duration']['value'] >= 60:
                    duration_sec = step['duration']['value']
                    duration_min = duration_sec // 60
                    distance_m = step['distance']['value']
                    instruction = re.sub('<[^<]+?>', '', step['html_instructions'])

                    parsed_steps.append({
                        'type': 'walking',
                        'number': step_number,
                        'transport': '🚶 Yürüyüş',
                        'instruction': instruction,
                        'duration_minutes': duration_min,
                        'distance_meters': distance_m,
                    })
                    step_number += 1

        return parsed_steps

    def _generate_summary(self, steps: List[Dict]) -> str:
        """Adımlardan özet oluştur"""
        summary = []

        for step in steps:
            if step['type'] == 'transit':
                summary.append(
                    f"{step['transport']} {step['line']} "
                    f"({step['start_stop']} → {step['end_stop']})"
                )
            elif step['type'] == 'walking':
                summary.append(f"🚶 {step['distance_meters']}m yürüyüş")

        return " → ".join(summary)


class ResponseFormatter:
    """Rota bilgisini güzel formatta sunan sınıf"""

    @staticmethod
    def format_detailed(route_data: Dict) -> str:
        """Detaylı format"""

        if route_data['status'] == 'error':
            return f"❌ {route_data['message']}"

        output = []

        output.append("=" * 70)
        output.append("🗺️  DETAYLI ROTA PLANI")
        output.append("=" * 70)

        output.append("\n📍 TEMEL BİLGİLER:")
        output.append(f"   Başlangıç: {route_data['start_location']}")
        output.append(f"   Varış: {route_data['end_location']}")
        output.append(f"   Çıkış: {route_data['departure_time']}")
        output.append(f"   Varış: {route_data['arrival_time']}")
        output.append(f"   Toplam Süre: {route_data['total_duration']} dakika")
        output.append(f"   Mesafe: {route_data['total_distance']} km")

        output.append("\n📋 ADIM ADIM TALİMATLAR:")
        output.append("-" * 70)

        for i, step in enumerate(route_data['steps'], 1):
            if step['type'] == 'transit':
                output.append(f"\n{i}. {step['transport']} - {step['line']}")
                output.append(f"   📍 Başla: {step['start_stop']} ({step['departure_time']})")
                output.append(f"   🛑 Duraklar: {step['num_stops']} durak")
                output.append(f"   🎯 Bin: {step['end_stop']} ({step['arrival_time']})")
                output.append(f"   ⏱️  Süre: {step['duration_minutes']} dakika")

                if step['agency']:
                    output.append(f"   🏢 {step['agency']}")

            elif step['type'] == 'walking':
                output.append(f"\n{i}. {step['transport']}")
                output.append(f"   📍 {step['instruction']}")
                output.append(f"   📏 Mesafe: {step['distance_meters']}m")
                output.append(f"   ⏱️  Süre: {step['duration_minutes']} dakika")

        output.append("\n\n💡 ÖNERİLER:")
        output.append("-" * 70)
        output.append("✓ 15 dakika öncesinden başlangıç noktasına git")
        output.append("✓ Aktarmalı rotada 10 dakika tolerans bırak")
        output.append("✓ Telefonunda bu rotanın ekran görüntüsünü al")
        output.append("✓ Trafik durumunu canlı kontrol et")

        output.append("\n" + "=" * 70)

        return "\n".join(output)

    @staticmethod
    def format_quick(route_data: Dict) -> str:
        """Hızlı özet format"""

        if route_data['status'] == 'error':
            return f"❌ {route_data['message']}"

        output = []
        output.append(f"✅ Rota Hazır!")
        output.append(f"⏰ {route_data['departure_time']} kalk → {route_data['arrival_time']} var")
        output.append(f"⏱️  Toplam: {route_data['total_duration']} dakika")
        output.append(f"📊 Özet: {route_data['summary']}")

        return "\n".join(output)

    @staticmethod
    def format_alternatives(location: str, alternatives: List[Dict], problematic_location: str) -> str:
        """Alternatif lokasyonları güzel formatta göster"""

        output = []
        output.append("=" * 70)
        output.append("❌ ROTA BULUNAMADI - ALTERNATİF ÖNERİLER")
        output.append("=" * 70)

        output.append(f"\n⚠️  SORUN OLAN LOKASYON: '{problematic_location}'")
        output.append(f"📍 Türü: {location}")

        output.append(f"\n✅ ÖNERILEN SEÇENEKLER ({len(alternatives)} sonuç):")
        output.append("-" * 70)

        for alt in alternatives:
            output.append(f"\n{alt['number']}. {alt['formatted_address']}")
            output.append(f"   └─ {alt['location_type']}")

        output.append("\n" + "-" * 70)
        output.append("🔢 Lütfen yukarıdaki seçeneklerden birini seçin (1-5)")
        output.append("=" * 70)

        return "\n".join(output)


class RouteAssistant:
    """Rota asistanı - ALTERNATIF ÖNERÜ İLE"""

    def __init__(self, api_key: str):
        self.provider = RouteProvider(api_key)
        self.location_finder = LocationFinder(api_key)
        self.formatter = ResponseFormatter()

    def get_route(self, start: str, end: str,
                  departure_time: Optional[str] = None,
                  day: str = 'today',
                  detailed: bool = True) -> str:
        """Basit rota al (alternatif olmadan)"""
        return self.get_route_with_alternatives(start, end, departure_time, day, detailed)
    def get_route_with_alternatives(self, start: str, end: str,
                                    departure_time: Optional[str] = None,
                                    day: str = 'today',
                                    detailed: bool = True) -> str:
        """
        Rota al, bulunamazsa alternatif göster

        Args:
            start: Başlangıç lokasyonu
            end: Bitiş lokasyonu
            departure_time: Çıkış saati (ör: "14:30") - Optional
            day: 'today' veya 'tomorrow' - Default: 'today'
            detailed: Detaylı mi? - Default: True

        Returns:
            Rota veya alternatif seçenekler
        """

        print(f"\n{'=' * 70}")
        print("🚌 ROTA ASISTANI")
        print(f"{'=' * 70}")

        route_data = self.provider.get_route(
            start=start,
            end=end,
            departure_time=departure_time,
            day=day
        )

        # Rota başarılı
        if route_data['status'] == 'success':
            if detailed:
                formatted = self.formatter.format_detailed(route_data)
            else:
                formatted = self.formatter.format_quick(route_data)

            print(f"\n{formatted}")
            return formatted

            # Rota bulunamadı - alternatif bul
        if route_data['status'] == 'not_found':
                print("\n⚠️  Rota bulunamadı - alternatifler aranıyor...\n")

                # Başlangıç ve bitiş için alternatifler
                start_alts = self.location_finder.find_alternatives(start)
                end_alts = self.location_finder.find_alternatives(end)

                # DURUM 0: Hiçbir alternatif yok → direkt mesaj
                if not start_alts and not end_alts:
                    print("❌ Başlangıç ve varış için uygun alternatif bulunamadı.")
                    return route_data['message']

                # DURUM 1: Sadece başlangıç bulunamadı
                if not start_alts and end_alts:
                    print(self.formatter.format_alternatives(
                        self.location_finder.get_location_type(end),
                        end_alts,
                        end
                    ))
                    selected_idx = self._get_user_choice(len(end_alts))
                    if selected_idx:
                        new_end = end_alts[selected_idx - 1]['formatted_address']
                        print(f"\n✓ Seçilen varış: {new_end}")
                        return self.get_route_with_alternatives(start, new_end, departure_time, day, detailed)
                    return route_data['message']

                # DURUM 2: Sadece varış bulunamadı
                if not end_alts and start_alts:
                    print(self.formatter.format_alternatives(
                        self.location_finder.get_location_type(start),
                        start_alts,
                        start
                    ))
                    selected_idx = self._get_user_choice(len(start_alts))
                    if selected_idx:
                        new_start = start_alts[selected_idx - 1]['formatted_address']
                        print(f"\n✓ Seçilen başlangıç: {new_start}")
                        return self.get_route_with_alternatives(new_start, end, departure_time, day, detailed)
                    return route_data['message']

                # DURUM 3: İkisi de bulundu ama aralarında rota yok
                print("⚠️  Başlangıç ve bitiş bulundu ancak aralarında rota yok.")
                print("Önce varış lokasyonunu düzeltmeyi deneyelim:\n")

                # ÖNCE VARIŞ ALTERNATİFİ
                print(self.formatter.format_alternatives(
                    self.location_finder.get_location_type(end),
                    end_alts,
                    end
                ))
                selected_idx = self._get_user_choice(len(end_alts))
                if selected_idx:
                    new_end = end_alts[selected_idx - 1]['formatted_address']
                    print(f"\n✓ Seçilen varış: {new_end}")
                    return self.get_route_with_alternatives(start, new_end, departure_time, day, detailed)

                # Eğer varış seçilmediyse, BAŞLANGIÇ ALTERNATİFİNİ SOR
                print("\nVarış seçilmedi, başlangıç lokasyonunu düzeltmeyi deneyelim:\n")
                print(self.formatter.format_alternatives(
                    self.location_finder.get_location_type(start),
                    start_alts,
                    start
                ))
                selected_idx = self._get_user_choice(len(start_alts))
                if selected_idx:
                    new_start = start_alts[selected_idx - 1]['formatted_address']
                    print(f"\n✓ Seçilen başlangıç: {new_start}")
                    return self.get_route_with_alternatives(new_start, end, departure_time, day, detailed)

                # Hiçbir seçim yapılmazsa
                return route_data['message']

    def _get_user_choice(self, max_options: int) -> Optional[int]:
        """Kullanıcıdan seçim al"""

        while True:
            try:
                choice = input(f"\n🔢 Seçim (1-{max_options}) veya 'q' (iptal): ").strip().lower()

                if choice == 'q':
                    print("❌ İptal edildi")
                    return None

                choice_num = int(choice)

                if 1 <= choice_num <= max_options:
                    return choice_num
                else:
                    print(f"⚠️  1 ile {max_options} arasında bir sayı girin")

            except ValueError:
                print("⚠️  Geçerli bir sayı girin")


def test_with_alternatives():
    """Alternatif önerişi ile test et"""

    print("\n" + "=" * 70)
    print("🧪 ROTA ASISTANI - ALTERNATİF TEST")
    print("=" * 70)

    assistant = RouteAssistant(API_KEY)

    # Test case 1: Var olmayan lokasyon
    print("\n\n--- TEST 1: Var olmayan lokasyon ---")
    assistant.get_route_with_alternatives("Xyz Sokak Istanbul", "Kadıköy")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        if sys.argv[1] == '--test':
            test_with_alternatives()
        else:
            print("Kullanım:")
            print("  python script.py --test    # Test")
    else:
        assistant = RouteAssistant(API_KEY)

        # İnteraktif örnek
        result = assistant.get_route_with_alternatives(
            "Taksim",
            "Kadıköy",
            detailed=True
        )