# =============================================================================
#  views/stock_screen.py
#  Sorumluluk : Ürün & Stok Yönetimi ekranı – İki kademeli yapı:
#               Sayfa 0 → Marka Vitrini
#               Sayfa 1 → Seçilen markaya göre filtrelenmiş ürün listesi
#  ÖNEMLİ     : sqlite3 veya doğrudan DB kodu BULUNMAZ.
# =============================================================================

from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea,
    QFrame, QDialog, QStackedWidget
)
from qfluentwidgets import (
    SubtitleLabel, PrimaryPushButton, PushButton,
    FlowLayout, SearchLineEdit, ComboBox, InfoBar, IconWidget, FluentIcon, StrongBodyLabel, IndeterminateProgressBar
)
from constants import BG_COLOR, TEXT_MUTED, YEDEK_PARCA_KATEGORILERI
from services.urun_service import UrunService
from views.urun_ekle_dialog import UrunEkleDialog
from views.urun_karti import UrunKarti
from views.marka_vitrini import MarkaVitrini
from views.filtre_vitrini import FiltreVitrini
from core.events import event_bus


def _opaque_widget(parent=None, color: str = BG_COLOR) -> QWidget:
    w = QWidget(parent)
    w.setAttribute(Qt.WA_StyledBackground, True)
    w.setStyleSheet(f"background-color: {color};")
    return w


# ── Sayfa indeksleri ──────────────────────────────────────────────────────────
SAYFA_VITRIN  = 0
SAYFA_URUNLER = 1
SAYFA_FILTRE_VITRINI = 2
SAYFA_LAMBA_VITRINI  = 3


# =============================================================================
#  Arka Plan Veri Çekme Thread'i
# =============================================================================

class UrunYuklemeThread(QThread):
    """
    Veritabanı okumasını GUI thread'inden bağımsız olarak arka planda çalıştırır.
    İşlem bittiğinde `veri_hazir` sinyali ile (urunler listesi, başlık metni)
    çiftini ana thread'e gönderir.
    """
    veri_hazir = pyqtSignal(list, str)   # (urunler: list[dict], baslik: str)
    hata_olustu = pyqtSignal(str)        # Hata mesajı

    def __init__(self, service: UrunService,
                 aktif_marka: str | None,
                 aktif_filtre_tipi: str | None,
                 aktif_vitrin_kategori: str | None = None,
                 parent=None):
        super().__init__(parent)
        self._service = service
        self._aktif_marka = aktif_marka
        self._aktif_filtre_tipi = aktif_filtre_tipi
        self._aktif_vitrin_kategori = aktif_vitrin_kategori

    def run(self):
        """Arka planda çalışır – GUI thread'ini BLOKLMAZ."""
        try:
            marka = self._aktif_marka
            filtre_tipi = self._aktif_filtre_tipi
            vitrin_kat = self._aktif_vitrin_kategori

            if vitrin_kat is not None:
                # Vitrin kategorisi: WHERE kategori = ? ("Lamba Çeşitleri" vb.)
                urunler = self._service.kategoriye_gore_getir(vitrin_kat)
                if "Lamba" in vitrin_kat:
                    baslik = f"💡  {vitrin_kat}"
                else:
                    baslik = f"⚙️  {vitrin_kat}"
            elif filtre_tipi is not None:
                # Filtre Vitrini: WHERE alt_kategori = ? ("Hava Filtresi" vb.)
                urunler = self._service.alt_kategoriye_gore_getir(filtre_tipi)
                baslik = f"⚙️  {filtre_tipi}"
            elif marka is None or marka == "Tüm Markalar":
                urunler = self._service.tum_urunleri_getir()
                baslik  = "📦  Tüm Ürünler"
            elif marka == "Diğer Markalar":
                urunler = self._service.diger_markalari_getir()
                baslik  = "📦  Diğer Markalar"
            else:
                urunler = self._service.markaya_gore_getir(marka)
                baslik  = f"📦  {marka}"

            self.veri_hazir.emit(urunler, baslik)
        except Exception as exc:
            self.hata_olustu.emit(str(exc))


# =============================================================================
#  Ana Ekran
# =============================================================================

class StockScreen(QWidget):
    """
    İki kademeli ürün & stok yönetimi ekranı.

    Sayfa 0 – MarkaVitrini: 9 ana marka + Diğer + Tüm Markalar kutularını gösterir.
    Sayfa 1 – Ürün Listesi: Seçilen markaya göre filtrelenmiş ürün kartları.

    Veri yükleme işlemi UrunYuklemeThread üzerinden arka planda yapılır;
    GUI thread'i hiçbir zaman bloklanmaz.
    """

    def __init__(self, go_back, parent=None):
        super().__init__(parent)
        self._go_back = go_back
        self._service = UrunService()
        self._aktif_marka: str | None = None           # "Tüm Markalar" / "Diğer" / "Fiat" vb.
        self._aktif_filtre_tipi: str | None = None     # Filtre Vitrini'nden gelen alt_kategori
        self._aktif_vitrin_kategori: str | None = None # Vitrin kategorisi ("Lamba Çeşitleri" vb.)
        self.kart_listesi: list[UrunKarti] = []
        self._yukleme_thread: UrunYuklemeThread | None = None  # Aktif thread referansı

        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"background-color: {BG_COLOR};")

        # EventBus abonelikleri
        event_bus.urun_degisti.connect(self._canli_guncelle)
        event_bus.stok_degisti.connect(self._canli_guncelle)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.scroll_main = QScrollArea()
        self.scroll_main.setWidgetResizable(True)
        self.scroll_main.setFrameShape(QFrame.NoFrame)
        self.scroll_main.setStyleSheet("background: transparent;")

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        container.setMinimumSize(950, 600)

        root = QVBoxLayout(container)
        root.setContentsMargins(0, 0, 0, 0)

        # ── Ana QStackedWidget ────────────────────────────────────────────────
        self.stack = QStackedWidget(container)
        self.stack.setAttribute(Qt.WA_StyledBackground, True)
        self.stack.setStyleSheet(f"background-color: {BG_COLOR};")

        root.addWidget(self.stack)

        self.scroll_main.setWidget(container)
        main_layout.addWidget(self.scroll_main)

        # ── Sayfa 0: Marka Vitrini ────────────────────────────────────────────
        self.vitrin = MarkaVitrini(
            go_back=go_back,
            on_marka_sec=self._marka_secildi,
            on_filtre_vitrini_sec=self._filtre_vitrini_secildi,
            on_lamba_vitrini_sec=self._lamba_vitrini_secildi,
        )
        self.stack.addWidget(self.vitrin)

        # ── Sayfa 1: Ürün Listesi ─────────────────────────────────────────────
        self.stack.addWidget(self._urunler_sayfasi_olustur())
        
        # ── Sayfa 2: Filtre Vitrini ───────────────────────────────────────────
        self.filtre_vitrin_ekrani = FiltreVitrini(
            go_back=self._vitrine_don_from_filtre,
            on_filtre_sec=self._filtre_secildi
        )
        self.stack.addWidget(self.filtre_vitrin_ekrani)

        # ── Sayfa 3: Lamba Vitrini (doğrudan filtre olarak) ────────────────────
        # Lamba seçimi doğrudan ürün listesine yönlendirir; ayrı bir vitrin sayfasına gerek yok.
        # SAYFA_LAMBA_VITRINI sabiti ileride vitrin ekranı eklenirse kullanılabilir.

        self.stack.setCurrentIndex(SAYFA_VITRIN)

    # ── Ürün Listesi Sayfası Kurulumu ──────────────────────────────────────────

    def _urunler_sayfasi_olustur(self) -> QWidget:
        """Sayfa 1'i (ürün kartları) oluşturup döndürür."""
        sayfa = QWidget()
        sayfa.setAttribute(Qt.WA_StyledBackground, True)
        sayfa.setStyleSheet(f"background-color: {BG_COLOR};")

        root = QVBoxLayout(sayfa)
        root.setContentsMargins(24, 20, 24, 0)
        root.setSpacing(14)

        # ── Üst Bar ──────────────────────────────────────────────────────────
        top_bar = QHBoxLayout()
        top_bar.setSpacing(10)

        self.btn_vitrine_don = PushButton("⬅  Markalara Dön")
        self.btn_vitrine_don.setFixedHeight(38)
        self.btn_vitrine_don.clicked.connect(self._vitrine_don)
        top_bar.addWidget(self.btn_vitrine_don)

        self.btn_yeni = PrimaryPushButton("+ Yeni Ürün")
        self.btn_yeni.setFixedHeight(38)
        self.btn_yeni.clicked.connect(self._pencere_ac_ve_ekle)
        top_bar.addWidget(self.btn_yeni)

        self.arama = SearchLineEdit()
        self.arama.setPlaceholderText("Ürün veya kod ara…")
        self.arama.setFixedHeight(38)
        self.arama.textChanged.connect(self._filtrele)
        top_bar.addWidget(self.arama, stretch=3)

        self.kat_filtresi = ComboBox()
        self.kat_filtresi.addItems(["Tüm Kategoriler"] + YEDEK_PARCA_KATEGORILERI)
        self.kat_filtresi.setFixedHeight(38)
        self.kat_filtresi.currentIndexChanged.connect(self._filtrele)
        top_bar.addWidget(self.kat_filtresi, stretch=2)

        self.stok_filtresi = ComboBox()
        self.stok_filtresi.addItems([
            "Tüm Ürünler", "Stokta ( > 10 )", "Kritik Stok ( <= 10 )", "Tükenenler ( 0 )"
        ])
        self.stok_filtresi.setFixedHeight(38)
        self.stok_filtresi.currentIndexChanged.connect(self._filtrele)
        top_bar.addWidget(self.stok_filtresi, stretch=2)

        root.addLayout(top_bar)

        # Başlık (marka adı dinamik güncellenir)
        self.baslik_lbl = SubtitleLabel("📦  Ürün Listesi")
        root.addWidget(self.baslik_lbl)

        # ── Yükleniyor Göstergesi ─────────────────────────────────────────────
        self.progress_bar = IndeterminateProgressBar()
        self.progress_bar.setFixedHeight(3)
        self.progress_bar.setVisible(False)
        root.addWidget(self.progress_bar)

        # ── Scroll + FlowLayout ───────────────────────────────────────────────
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setStyleSheet(
            f"QScrollArea, #qt_scrollarea_viewport {{ border: none; background-color: {BG_COLOR}; }}"
        )
        self.tasiyici = _opaque_widget(color=BG_COLOR)
        self.flow = FlowLayout(self.tasiyici, needAni=False)
        self.flow.setContentsMargins(6, 10, 6, 30)
        self.flow.setHorizontalSpacing(18)
        self.flow.setVerticalSpacing(18)

        self.scroll.setWidget(self.tasiyici)
        root.addWidget(self.scroll)

        # ── Boş Durum (Empty State) ──────────────────────────────────────────
        self.empty_widget = QWidget()
        empty_layout = QVBoxLayout(self.empty_widget)
        empty_layout.setAlignment(Qt.AlignCenter)
        
        self.empty_icon = IconWidget(FluentIcon.SEARCH)
        self.empty_icon.setFixedSize(64, 64)
        empty_layout.addWidget(self.empty_icon, 0, Qt.AlignCenter)
        
        self.empty_lbl = StrongBodyLabel("Aramanızla eşleşen parça bulunamadı.")
        self.empty_lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 14px; margin-top: 10px;")
        empty_layout.addWidget(self.empty_lbl, 0, Qt.AlignCenter)
        
        self.empty_widget.setVisible(False)
        root.addWidget(self.empty_widget)

        return sayfa

    # ── Geçiş Mantığı ─────────────────────────────────────────────────────────

    def _marka_secildi(self, marka: str):
        """Vitrin'de bir markaya tıklandığında çağrılır."""
        self._aktif_marka = marka
        self._aktif_filtre_tipi = None
        self.stack.setCurrentIndex(SAYFA_URUNLER)
        self.verileri_yukle()

    def _canli_guncelle(self):
        """Arka planda EventBus tetiklendiğinde veriyi yeniler.
        Not: Vitrin sayaçları MarkaVitrini'nin kendi EventBus bağlantısı
        tarafından otomatik güncellenir; burada sadece ürün listesi güncellenir.
        """
        if self.stack.currentIndex() == SAYFA_URUNLER:
            self.verileri_yukle()

    def _filtre_vitrini_secildi(self):
        self.stack.setCurrentIndex(SAYFA_FILTRE_VITRINI)

    def _lamba_vitrini_secildi(self):
        """Lamba Çeşitleri kutusu tıklandığında: kategori = 'Lamba Çeşitleri' filtrele."""
        self._aktif_marka = None
        self._aktif_filtre_tipi = None
        self._aktif_vitrin_kategori = "Lamba Çeşitleri"
        self.stack.setCurrentIndex(SAYFA_URUNLER)
        self.verileri_yukle()

    def _filtre_secildi(self, filtre_tipi: str):
        self._aktif_marka = None
        self._aktif_filtre_tipi = filtre_tipi
        self._aktif_vitrin_kategori = None
        self.stack.setCurrentIndex(SAYFA_URUNLER)
        self.verileri_yukle()

    def _vitrine_don_from_filtre(self):
        self.stack.setCurrentIndex(SAYFA_VITRIN)

    def _vitrine_don(self):
        """'Markalara Dön' veya 'Filtrelere Dön' butonuna basıldığında döner."""
        if self._aktif_vitrin_kategori is not None:
            # Vitrin kategorisinden (Lamba vb.) ger dönüş: doğrudan Marka Vitrinine
            self._aktif_vitrin_kategori = None
            self.vitrin.yenile()
            self.stack.setCurrentIndex(SAYFA_VITRIN)
        elif self._aktif_filtre_tipi is not None:
            self.stack.setCurrentIndex(SAYFA_FILTRE_VITRINI)
        else:
            self._aktif_marka = None
            self.vitrin.yenile()           # Sayıları güncelle
            self.stack.setCurrentIndex(SAYFA_VITRIN)

    # ── Veri İşlemleri ────────────────────────────────────────────────────────

    def _kartlari_temizle(self):
        """
        FlowLayout içindeki tüm ürün kartlarını güvenli şekilde siler.

        NOT: qfluentwidgets.FlowLayout.takeAt() standart Qt layout'ların
        aksine QLayoutItem değil, doğrudan widget nesnesini döndürür.
        Bu nedenle .widget() çağrısı yapılmaz; kart doğrudan kullanılır.
        """
        for kart in self.kart_listesi:
            self.flow.removeWidget(kart)  # Layout referansını serbest bırak
            kart.setParent(None)          # Qt parent ağacından kopar
            kart.deleteLater()            # Event loop boşaldığında belleği temizle
        self.kart_listesi.clear()


    def verileri_yukle(self):
        """
        Arka planda UrunYuklemeThread başlatarak veritabanından veri çeker.
        GUI thread'ini bloklamamak için tüm DB okuma işlemi QThread içinde yapılır.
        Veri hazır olduğunda _verileri_renderla slot'u tetiklenir.
        """
        # Eğer önceki thread hâlâ çalışıyorsa, sinyallerini koparıp durdur
        if self._yukleme_thread and self._yukleme_thread.isRunning():
            # Önce sinyalleri kopar – eski thread render slot'unu tetikleyemesin
            try:
                self._yukleme_thread.veri_hazir.disconnect()
                self._yukleme_thread.hata_olustu.disconnect()
                self._yukleme_thread.finished.disconnect()
            except RuntimeError:
                pass  # Sinyal zaten bağlı değilse güvenle geç
            self._yukleme_thread.quit()
            self._yukleme_thread.wait(2000)  # En fazla 2 sn bekle
        self._yukleme_thread = None

        # Yükleme göstergelerini etkinleştir
        self._yuklenme_basladi()

        # Thread'i oluştur ve bağla
        self._yukleme_thread = UrunYuklemeThread(
            self._service,
            self._aktif_marka,
            self._aktif_filtre_tipi,
            aktif_vitrin_kategori=self._aktif_vitrin_kategori,
            parent=self,
        )
        self._yukleme_thread.veri_hazir.connect(self._verileri_renderla)
        self._yukleme_thread.hata_olustu.connect(self._yuklenme_hatasi)
        self._yukleme_thread.finished.connect(self._yuklenme_bitti)
        self._yukleme_thread.start()

    def _yuklenme_basladi(self):
        """Thread başladığında UI'yi kilitlemeden yükleniyor göstergesi açar."""
        self.progress_bar.setVisible(True)
        self.progress_bar.start()
        self.btn_yeni.setEnabled(False)
        self.btn_vitrine_don.setEnabled(False)
        self.scroll.setVisible(False)
        self.empty_widget.setVisible(False)

    def _yuklenme_bitti(self):
        """Thread tamamlandığında (başarılı veya hatalı) göstergeyi kapatır."""
        self.progress_bar.stop()
        self.progress_bar.setVisible(False)
        self.btn_yeni.setEnabled(True)
        self.btn_vitrine_don.setEnabled(True)

    def _yuklenme_hatasi(self, mesaj: str):
        """Thread'den gelen hata sinyali."""
        InfoBar.error(
            "Veri Yükleme Hatası",
            f"Ürünler yüklenirken bir sorun oluştu: {mesaj}",
            parent=self.window(),
        )

    def _verileri_renderla(self, urunler: list, baslik: str):
        """
        Thread'den gelen ürün listesini GUI'ye yansıtır.
        Bu metod her zaman ana (GUI) thread'inde çalışır – pyqtSignal garantisi.
        """
        # ── 1. Eski kartları güvenli şekilde temizle ─────────────────────────
        self._kartlari_temizle()

        # ── 2. Başlığı güncelle ───────────────────────────────────────────────
        self.baslik_lbl.setText(baslik)

        # ── 3. Yeni kartları oluştur ve layout'a ekle ─────────────────────────
        for u in urunler:
            kart = UrunKarti(
                u["id"], u["ad"], u["kod"], u["kategori"], u["stok"],
                resim_yolu=u.get("resim_yolu", ""),
                marka=u.get("marka", "Diğer"),
                alis_fiyati=u.get("alis_fiyati", 0.0),
                satis_fiyati=u.get("satis_fiyati", 0.0),
                alt_kategori=u.get("alt_kategori", "Yok"),
                on_refresh=self.verileri_yukle,
            )
            self.flow.addWidget(kart)
            self.kart_listesi.append(kart)

        # ── 4. Qt layout boyutlarını ve filtreyi gecikmeli güncelle ──────────
        # FlowLayout, widget'ların gerçek boyutlarını event loop döndükten
        # sonra hesaplar; 50 ms'lik gecikme bu hesaplamaya alan tanır.
        QTimer.singleShot(50, self._gecikmeli_layout_guncelle)

    def _gecikmeli_layout_guncelle(self):
        """FlowLayout'un donmasını engellemek için gecikmeli tetiklenen güncelleme."""
        self._filtrele()
        if self.tasiyici.layout():
            self.tasiyici.layout().invalidate()
        self.tasiyici.adjustSize()

    def _pencere_ac_ve_ekle(self):
        """Yeni ürün ekleme diyalogunu açar.
        Kullanıcının o an bulunduğu reyon (kategori veya marka) forma otomatik yansır.
        """
        # Aktif vitrin kategorisi varsa (Lamba Çeşitleri, Filtre Çeşitleri vb.) onu kullan
        dialog = UrunEkleDialog(
            parent=self.window(),
            default_kategori=self._aktif_vitrin_kategori,
        )

        # Aktif marka varsa ve kategori bazlı bir ekranda değilsek markayı seç
        if (self._aktif_vitrin_kategori is None
                and self._aktif_marka
                and self._aktif_marka not in ("Tüm Markalar", "Diğer Markalar")):
            idx = dialog.input_marka.findText(self._aktif_marka)
            if idx >= 0:
                dialog.input_marka.setCurrentIndex(idx)

        if dialog.exec_() == QDialog.Accepted:
            ad, kod, kat, stok, secilen_resim, marka, alis, satis, alt_kategori = dialog.yeni_veri
            try:
                sonuc = self._service.urun_ekle(
                    ad, kod, kat, stok, secilen_resim, marka, alis, satis, alt_kategori
                )
                InfoBar.success(
                    "Başarılı",
                    f"{sonuc['ad']} eklendi. Kod: {sonuc['kod']}",
                    parent=self.window(),
                )
                self.verileri_yukle()
            except ValueError as exc:
                InfoBar.error("Hata", str(exc), parent=self.window())


    # ── Filtreleme ────────────────────────────────────────────────────────────

    def set_filter_critical(self):
        """Dışarıdan (örneğin Dashboard) tetiklenerek sadece kritik stokları filtreler."""
        self._aktif_marka = "Tüm Markalar"
        self.verileri_yukle()
        self.stok_filtresi.setCurrentIndex(2) # 2 = Kritik Stok (<=10)

    def _filtrele(self):
        """Arama, kategori ve stok filtrelerine göre kartları göster/gizle."""
        metin       = self.arama.text().lower().strip()
        stok_idx    = self.stok_filtresi.currentIndex()
        secilen_kat = self.kat_filtresi.currentText()

        gorunen_sayisi = 0

        for kart in self.kart_listesi:
            metin_ok = (metin in kart.urun_adi.lower()) or (metin in kart.urun_kodu.lower())

            if   stok_idx == 1: stok_ok = kart.stok_adedi > 10
            elif stok_idx == 2: stok_ok = 0 < kart.stok_adedi <= 10
            elif stok_idx == 3: stok_ok = kart.stok_adedi == 0
            else:               stok_ok = True

            kat_ok = (secilen_kat == "Tüm Kategoriler") or (kart.kategori == secilen_kat)
            
            is_visible = (metin_ok and stok_ok and kat_ok)
            kart.setVisible(is_visible)
            if is_visible:
                gorunen_sayisi += 1

        if gorunen_sayisi == 0:
            if not self.kart_listesi:
                self.empty_icon.setIcon(FluentIcon.FOLDER)
                self.empty_lbl.setText("Bu markada henüz ürün bulunmuyor.")
            else:
                self.empty_icon.setIcon(FluentIcon.SEARCH)
                self.empty_lbl.setText("Aramanızla eşleşen parça yok.")
            self.empty_widget.setVisible(True)
            self.scroll.setVisible(False)
        else:
            self.empty_widget.setVisible(False)
            self.scroll.setVisible(True)
