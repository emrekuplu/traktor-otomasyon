import sqlite3
import os
from constants import DB_PATH

def migrate():
    if not os.path.exists(DB_PATH):
        print(f"Veritabanı bulunamadı: {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    mapping = {
        'Filtre Grubu': 'Filtre Aksamı',
        'Filtreler': 'Filtre Aksamı',
        'Motor & Yakıt Sistemi': 'Motor Aksamı',
        'Motor': 'Motor Aksamı',
        'Debriyaj & Şanzıman': 'Debriyaj Aksamı',
        'Hidrolik & Kaporta': 'Hidrolik Aksamı',
        'Hidrolik': 'Hidrolik Aksamı',
        'Ön Düzen & Fren': 'Ön Düzen Aksamı',
        'Elektrik & Aydınlatma': 'Elektrik ve Aydınlatma Aksamı',
        'Elektrik': 'Elektrik ve Aydınlatma Aksamı',
        'Aydınlatma': 'Elektrik ve Aydınlatma Aksamı',
        'Aktarma': 'Şanzıman Aksamı'
    }

    print("Mevcut kategoriler güncelleniyor...")
    
    updated_count = 0
    for old_cat, new_cat in mapping.items():
        cursor.execute("UPDATE urunler SET kategori = ? WHERE kategori = ?", (new_cat, old_cat))
        updated_count += cursor.rowcount

    # Eşleşmeyenleri Genel / Diğer yapalım
    placeholders = ', '.join(['?'] * len(mapping.values()))
    # But wait, there might be other valid ones or just messy ones. Let's just update all unknown ones to 'Genel / Diğer'
    from constants import YEDEK_PARCA_KATEGORILERI
    
    valid_categories_placeholders = ', '.join(['?'] * len(YEDEK_PARCA_KATEGORILERI))
    query = f"UPDATE urunler SET kategori = 'Genel / Diğer' WHERE kategori NOT IN ({valid_categories_placeholders})"
    cursor.execute(query, YEDEK_PARCA_KATEGORILERI)
    updated_count += cursor.rowcount

    conn.commit()
    conn.close()
    
    print(f"Toplam {updated_count} ürünün kategorisi güncellendi.")

if __name__ == '__main__':
    migrate()
