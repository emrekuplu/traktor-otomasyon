import sqlite3
from typing import List, Dict, Any
from database.db_manager import DbManager
from contextlib import closing
from core.events import event_bus

class CariService:
    """
    Cari (Müşteri/Tedarikçi) hesaplarının yönetimi,
    tahsilat/ödeme işlemleri ve bakiye takibini yapan servis katmanı.
    """
    
    def carileri_getir(self, arama_metni: str = "") -> List[Dict[str, Any]]:
        """Arama kriterine uyan tüm carileri getirir."""
        query = "SELECT id, ad_soyad, tip, telefon, bakiye, ozel_not, eklenme_tarihi FROM cariler"
        params = []
        if arama_metni:
            query += " WHERE ad_soyad LIKE ? OR telefon LIKE ?"
            params.extend([f"%{arama_metni}%", f"%{arama_metni}%"])
        
        query += " ORDER BY ad_soyad ASC"
        
        sonuclar = []
        with closing(DbManager.baglanti_al()) as conn, conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            
            for satir in cursor.fetchall():
                sonuclar.append({
                    "id": satir[0],
                    "ad_soyad": satir[1],
                    "tip": satir[2],
                    "telefon": satir[3],
                    "bakiye": satir[4],
                    "ozel_not": satir[5],
                    "eklenme_tarihi": satir[6]
                })
        return sonuclar

    def cari_getir(self, cari_id: int) -> Dict[str, Any] | None:
        """Belirtilen ID'ye sahip tek bir cariyi döndürür; bulunamazsa None."""
        query = (
            "SELECT id, ad_soyad, tip, telefon, bakiye, ozel_not, eklenme_tarihi "
            "FROM cariler WHERE id = ?"
        )
        with closing(DbManager.baglanti_al()) as conn, conn:
            cursor = conn.cursor()
            cursor.execute(query, (cari_id,))
            satir = cursor.fetchone()
            if satir is None:
                return None
            return {
                "id": satir[0],
                "ad_soyad": satir[1],
                "tip": satir[2],
                "telefon": satir[3],
                "bakiye": satir[4],
                "ozel_not": satir[5],
                "eklenme_tarihi": satir[6],
            }

    def cari_ekle(self, ad_soyad: str, tip: str, telefon: str, ozel_not: str = "") -> Dict[str, Any]:
        """Yeni bir cari (Müşteri/Tedarikçi) ekler."""
        with closing(DbManager.baglanti_al()) as conn, conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT INTO cariler (ad_soyad, tip, telefon, ozel_not) VALUES (?, ?, ?, ?)",
                    (ad_soyad, tip, telefon, ozel_not)
                )
                conn.commit()
                cari_id = cursor.lastrowid
                
                # Sinyal gönder
                if hasattr(event_bus, 'cari_eklendi'):
                    event_bus.cari_eklendi.emit()
                    
                return {"id": cari_id, "ad_soyad": ad_soyad, "tip": tip}
            except sqlite3.IntegrityError:
                raise ValueError("Bu isimde bir cari zaten mevcut.")

    def cari_hareketleri_getir(self, cari_id: int) -> List[Dict[str, Any]]:
        """Belirtilen cariye ait işlem geçmişini döndürür."""
        query = """
            SELECT id, islem_tipi, tutar, aciklama, tarih
            FROM cari_hareketleri
            WHERE cari_id = ?
            ORDER BY tarih DESC
        """
        sonuclar = []
        with closing(DbManager.baglanti_al()) as conn, conn:
            cursor = conn.cursor()
            cursor.execute(query, (cari_id,))
            
            for satir in cursor.fetchall():
                sonuclar.append({
                    "id": satir[0],
                    "islem_tipi": satir[1],
                    "tutar": satir[2],
                    "aciklama": satir[3],
                    "tarih": satir[4]
                })
        return sonuclar

    def cari_islem_yap(self, cari_id: int, islem_tipi: str, tutar: float, aciklama: str, kasa_id: int = 1):
        """
        Cariye tahsilat (para girişi) veya ödeme (para çıkışı) kaydeder.
        islem_tipi: 'TAHSILAT' veya 'ODEME'
        Müşteri bakiyesi (borcu) tahsilatla düşer, ödemeyle artar.
        Kasa bakiyesi tahsilatla artar, ödemeyle düşer.
        """
        if tutar <= 0:
            raise ValueError("Tutar 0'dan büyük olmalıdır.")
            
        with closing(DbManager.baglanti_al()) as conn, conn:
            cursor = conn.cursor()
            
            # 1. Hareketi kaydet
            cursor.execute(
                "INSERT INTO cari_hareketleri (cari_id, islem_tipi, tutar, aciklama) VALUES (?, ?, ?, ?)",
                (cari_id, islem_tipi, tutar, aciklama)
            )
            
            # 'MAL_VERDIK' (Müşteriye veresiye mal verdik) -> Bakiye artar (+), Kasa değişmez
            # 'MAL_ALDIK' (Toptancıdan veresiye mal aldık) -> Bakiye azalır (-), Kasa değişmez
            # 'TAHSILAT' (Müşteri borcunu getirdi, para aldık) -> Bakiye azalır (-), Kasa artar (+)
            # 'ODEME' (Toptancıya borcumuzu ödedik, para verdik) -> Bakiye artar (+), Kasa azalır (-)
            
            if islem_tipi in ('MAL_VERDIK', 'ISCILIK'):
                bakiye_farki = tutar
                kasa_farki = 0
            elif islem_tipi == 'MAL_ALDIK':
                bakiye_farki = -tutar
                kasa_farki = 0
            elif islem_tipi == 'TAHSILAT':
                bakiye_farki = -tutar
                kasa_farki = tutar
            elif islem_tipi == 'ODEME':
                bakiye_farki = tutar
                kasa_farki = -tutar
            else:
                bakiye_farki = 0
                kasa_farki = 0
                
            cursor.execute(
                "UPDATE cariler SET bakiye = bakiye + ? WHERE id = ?",
                (bakiye_farki, cari_id)
            )
            
            # 3. Kasa bakiyesini güncelle
            if kasa_id:
                cursor.execute(
                    "UPDATE kasalar SET bakiye = bakiye + ? WHERE id = ?",
                    (kasa_farki, kasa_id)
                )
                
            conn.commit()
            
            if hasattr(event_bus, 'cari_islem_yapildi'):
                event_bus.cari_islem_yapildi.emit()
            if hasattr(event_bus, 'satis_yapildi'):
                event_bus.satis_yapildi.emit() # Kasayı güncellediğimiz için genel tetikleyici

    def kasalari_getir(self) -> List[Dict[str, Any]]:
        """İşlem yaparken seçilecek kasaları getirir."""
        query = "SELECT id, ad FROM kasalar ORDER BY id ASC"
        sonuclar = []
        with closing(DbManager.baglanti_al()) as conn, conn:
            cursor = conn.cursor()
            cursor.execute(query)
            for row in cursor.fetchall():
                sonuclar.append({"id": row[0], "ad": row[1]})
        return sonuclar

    def cari_not_guncelle(self, cari_id: int, yeni_not: str):
        """Belirtilen carinin özel notunu günceller."""
        with closing(DbManager.baglanti_al()) as conn, conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE cariler SET ozel_not = ? WHERE id = ?",
                (yeni_not, cari_id)
            )
            conn.commit()
            
            # Not güncellendiğinde ekranın yenilenmesi için sinyal fırlat
            if hasattr(event_bus, 'cari_islem_yapildi'):
                event_bus.cari_islem_yapildi.emit()

    def cari_guncelle(self, cari_id: int, ad_soyad: str, tip: str, telefon: str, ozel_not: str = ""):
        with closing(DbManager.baglanti_al()) as conn, conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE cariler SET ad_soyad = ?, tip = ?, telefon = ?, ozel_not = ? WHERE id = ?",
                (ad_soyad, tip, telefon, ozel_not, cari_id)
            )
            conn.commit()
            if hasattr(event_bus, 'cari_islem_yapildi'):
                event_bus.cari_islem_yapildi.emit()

    def cari_sil(self, cari_id: int):
        with closing(DbManager.baglanti_al()) as conn, conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM cari_hareketleri WHERE cari_id = ?", (cari_id,))
            cursor.execute("DELETE FROM cariler WHERE id = ?", (cari_id,))
            conn.commit()
            if hasattr(event_bus, 'cari_islem_yapildi'):
                event_bus.cari_islem_yapildi.emit()

    def cari_hareket_sil(self, hareket_id: int, kasa_id: int = 1):
        with closing(DbManager.baglanti_al()) as conn, conn:
            cursor = conn.cursor()
            
            # Hareketi bul
            cursor.execute("SELECT cari_id, islem_tipi, tutar FROM cari_hareketleri WHERE id = ?", (hareket_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("İşlem bulunamadı.")
            
            cari_id, islem_tipi, tutar = row
            
            # Ters etkiyi hesapla
            if islem_tipi in ('MAL_VERDIK', 'ISCILIK'):
                bakiye_farki = -tutar
                kasa_farki = 0
            elif islem_tipi == 'MAL_ALDIK':
                bakiye_farki = tutar
                kasa_farki = 0
            elif islem_tipi == 'TAHSILAT':
                bakiye_farki = tutar
                kasa_farki = -tutar
            elif islem_tipi == 'ODEME':
                bakiye_farki = -tutar
                kasa_farki = tutar
            else:
                bakiye_farki = 0
                kasa_farki = 0
                
            # Ters etkiyi uygula
            cursor.execute(
                "UPDATE cariler SET bakiye = bakiye + ? WHERE id = ?",
                (bakiye_farki, cari_id)
            )
            if kasa_id:
                cursor.execute(
                    "UPDATE kasalar SET bakiye = bakiye + ? WHERE id = ?",
                    (kasa_farki, kasa_id)
                )
                
            # Hareketi sil
            cursor.execute("DELETE FROM cari_hareketleri WHERE id = ?", (hareket_id,))
            conn.commit()
            
            if hasattr(event_bus, 'cari_islem_yapildi'):
                event_bus.cari_islem_yapildi.emit()
            if hasattr(event_bus, 'satis_yapildi'):
                event_bus.satis_yapildi.emit()

    def cari_hareket_guncelle(self, hareket_id: int, yeni_tutar: float, yeni_aciklama: str, kasa_id: int = 1):
        if yeni_tutar <= 0:
            raise ValueError("Tutar 0'dan büyük olmalıdır.")
            
        with closing(DbManager.baglanti_al()) as conn, conn:
            cursor = conn.cursor()
            
            cursor.execute("SELECT cari_id, islem_tipi, tutar FROM cari_hareketleri WHERE id = ?", (hareket_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("İşlem bulunamadı.")
                
            cari_id, islem_tipi, eski_tutar = row
            
            # Önce eski tutarın etkisini geri al (ters çevir)
            if islem_tipi in ('MAL_VERDIK', 'ISCILIK'):
                eski_bakiye_farki = -eski_tutar
                eski_kasa_farki = 0
            elif islem_tipi == 'MAL_ALDIK':
                eski_bakiye_farki = eski_tutar
                eski_kasa_farki = 0
            elif islem_tipi == 'TAHSILAT':
                eski_bakiye_farki = eski_tutar
                eski_kasa_farki = -eski_tutar
            elif islem_tipi == 'ODEME':
                eski_bakiye_farki = -eski_tutar
                eski_kasa_farki = eski_tutar
            else:
                eski_bakiye_farki = 0
                eski_kasa_farki = 0
                
            # Sonra yeni tutarın etkisini ekle
            if islem_tipi in ('MAL_VERDIK', 'ISCILIK'):
                yeni_bakiye_farki = yeni_tutar
                yeni_kasa_farki = 0
            elif islem_tipi == 'MAL_ALDIK':
                yeni_bakiye_farki = -yeni_tutar
                yeni_kasa_farki = 0
            elif islem_tipi == 'TAHSILAT':
                yeni_bakiye_farki = -yeni_tutar
                yeni_kasa_farki = yeni_tutar
            elif islem_tipi == 'ODEME':
                yeni_bakiye_farki = yeni_tutar
                yeni_kasa_farki = -yeni_tutar
            else:
                yeni_bakiye_farki = 0
                yeni_kasa_farki = 0
                
            net_bakiye_farki = eski_bakiye_farki + yeni_bakiye_farki
            net_kasa_farki = eski_kasa_farki + yeni_kasa_farki
            
            cursor.execute(
                "UPDATE cariler SET bakiye = bakiye + ? WHERE id = ?",
                (net_bakiye_farki, cari_id)
            )
            if kasa_id:
                cursor.execute(
                    "UPDATE kasalar SET bakiye = bakiye + ? WHERE id = ?",
                    (net_kasa_farki, kasa_id)
                )
                
            cursor.execute(
                "UPDATE cari_hareketleri SET tutar = ?, aciklama = ? WHERE id = ?",
                (yeni_tutar, yeni_aciklama, hareket_id)
            )
            
            conn.commit()
            
            if hasattr(event_bus, 'cari_islem_yapildi'):
                event_bus.cari_islem_yapildi.emit()
            if hasattr(event_bus, 'satis_yapildi'):
                event_bus.satis_yapildi.emit()
