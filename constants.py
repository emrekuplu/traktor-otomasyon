# =============================================================================
#  constants.py – Uygulama Geneli Sabitler
#  Tüm katmanlar (database, services, views) bu modülden import eder.
# =============================================================================

import os
import sys
from pathlib import Path

def get_resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath('.'), relative_path)

def get_data_path():
    home = Path.home()
    app_dir = home / ".traktor_mete"
    app_dir.mkdir(parents=True, exist_ok=True)
    return str(app_dir)

def para_formatla(deger: float) -> str:
    """
    Sayıyı Türk lirası formatında gösterir.
    Örnek: 1450.5  →  '1.450,50 ₺'
    """
    try:
        return f"{deger:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " ₺"
    except (ValueError, TypeError):
        return "0,00 ₺"

# ── Kimlik Doğrulama ─────────────────────────────────────────────────────────
DEMO_USERNAME = "anıloto"
DEMO_PASSWORD = "261135"

# ── Veritabanı ────────────────────────────────────────────────────────────────
DB_PATH = os.path.join(get_data_path(), "traktor_mete_v2.db")

# ── Renk Paleti ───────────────────────────────────────────────────────────────
BG_COLOR     = "#F5F5F7"
CARD_BG      = "#FFFFFF"
TEXT_PRIMARY = "#1A1A2E"
TEXT_MUTED   = "#6B6B80"

# ── QStackedWidget Ekran İndeksleri ──────────────────────────────────────────
IDX_LOGIN   = 0
IDX_DASH    = 1
IDX_STOCK   = 2
IDX_FINANCE = 3
IDX_ORDER   = 4
IDX_CRITICAL= 5

# ── Dosya Sistemi ─────────────────────────────────────────────────────────────
RESIM_KLASORU = os.path.join(get_data_path(), "urun_resimleri")
LOGOLAR_KLASORU = get_resource_path("resources/marka_logolari")
IKON_KLASORU = get_resource_path("resources/icons")

# ── Marka Sistemi ─────────────────────────────────────────────────────────────
TRAKTOR_MARKALARI = [
    "Massey Ferguson", "New Holland", "Ford", "John Deere", "Steyr", 
    "Başak", "Tümosan", "Hattat", "Valtra", "Solis", "Erkunt", 
    "Perkins", "Landini", "Zetor", "Case IH", "Same", "Deutz-Fahr", 
    "Fiat", "Kubota", "McCormick", "David Brown", "Claas", "Universal"
]

YEDEK_PARCA_KATEGORILERI = [
    "Motor Aksamı", "Filtre Aksamı", "Debriyaj Aksamı", "Şanzıman Aksamı",
    "Hidrolik Aksamı", "Kuyruk Mili ve PTO Aksamı", "Defransiyel ve 4x4 Aksamı",
    "Fren ve El Fren Aksamı", "Ön Düzen Aksamı", "Direksiyon Aksamı",
    "Rot Aksamı", "Jantlar ve Lastik Aksamı", "Mazot ve Yakıt Aksamı",
    "Soğutma Aksamı", "Egzoz Aksamı", "Elektrik ve Aydınlatma Aksamı",
    "Gösterge ve Kilometre Aksamı", "Kaporta Aksamı", "Kabin Aksamı",
    "Oturak ve Koltuk Aksamı", "Çeki ve Tertibatı Aksamı", 
    "Rulmanlar (Bilyalar)", "Keçeler ve Contalar", "Aksesuar ve Hırdavat",
    "Zirai Aletler", "Lamba Çeşitleri", "Filtre Çeşitleri", "Genel / Diğer"
]

# Vitrin ekranındaki ana markalar
ANA_MARKALAR = [
    "Fiat", "Ford", "Massey Ferguson", "Steyr",
    "New Holland", "Same", "Deutz Fahr", "Erkunt", "Başak", "Tümosan"
]
# Form dropdown'ında gösterilecek tam liste (TRAKTOR_MARKALARI baz alınarak)
MARKALAR_FORM = sorted(list(set(TRAKTOR_MARKALARI + ANA_MARKALAR))) + ["Diğer"]

# Her marka için vitrin rengi ve emoji ikonu
MARKA_TEMA: dict[str, tuple[str, str, str]] = {
    # marka_adi : (bg_rengi, metin_rengi, emoji)
    "Fiat":             ("#FEE2E2", "#991B1B", "🔴"),
    "Ford":             ("#DBEAFE", "#1E40AF", "🔵"),
    "Massey Ferguson":  ("#FCE7F3", "#9D174D", "🟣"),
    "Steyr":            ("#D1FAE5", "#065F46", "🟢"),
    "New Holland":      ("#FEF9C3", "#854D0E", "💛"),
    "Same":             ("#FFEDD5", "#9A3412", "🟠"),
    "Deutz Fahr":       ("#DCFCE7", "#166534", "🌿"),
    "Erkunt":           ("#E0E7FF", "#3730A3", "🔷"),
    "Başak":            ("#FFF7ED", "#C2410C", "🌾"),
    "Tümosan":          ("#CCFBF1", "#0F766E", "🚜"),
}
# Özel kutular
VITRIN_DIGER_RENK = ("#F3F4F6", "#374151", "📦")
VITRIN_TUM_RENK   = ("#F0F9FF", "#0369A1", "🌐")
