# =============================================================================
#  views/finance_screen.py
#  Sorumluluk : Cari (Müşteri & Tedarikçi) Hesap Takip Modülü.
# =============================================================================

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QHeaderView, QTableWidgetItem, QFrame, QSplitter, QTableWidget, QMenu, QMessageBox, QSizePolicy, QLabel
from qfluentwidgets import (
    TitleLabel, SubtitleLabel, BodyLabel, PushButton, PrimaryPushButton, 
    TableWidget, SearchLineEdit, StrongBodyLabel, IconWidget, FluentIcon, InfoBar
)
from constants import BG_COLOR, TEXT_MUTED, CARD_BG, para_formatla
from services.cari_service import CariService
from core.events import event_bus
from views.finance_dialogs import YeniCariDialog, CariIslemDialog, CariNotDialog, HareketDuzenleDialog

class FinanceScreen(QWidget):
    def __init__(self, go_back, go_stock, go_order, parent=None):
        super().__init__(parent)
        self.go_back = go_back
        self.go_stock = go_stock
        self.go_order = go_order
        self._service = CariService()
        self.secili_cari_id = None
        self.secili_cari_adi = ""

        # EventBus abonelikleri
        if hasattr(event_bus, 'cari_eklendi'):
            event_bus.cari_eklendi.connect(self._carileri_yukle)
        if hasattr(event_bus, 'cari_islem_yapildi'):
            event_bus.cari_islem_yapildi.connect(self._carileri_yukle)
            event_bus.cari_islem_yapildi.connect(self._cari_detay_yukle)

        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"background-color: {BG_COLOR};")

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 20, 30, 30)
        main_layout.setSpacing(16)

        # ── Navigasyon Bar ────────────────────────────────────────────────────
        nav = QHBoxLayout()
        btn_geri = PushButton("← Ana Menü")
        btn_geri.setFixedHeight(38)
        btn_geri.clicked.connect(self.go_back)
        nav.addWidget(btn_geri)
        nav.addStretch()

        btn_stok = PushButton("📦 Stok")
        btn_stok.setFixedHeight(38)
        btn_stok.clicked.connect(self.go_stock)
        nav.addWidget(btn_stok)

        btn_siparis = PushButton("Sipariş ›")
        btn_siparis.setFixedHeight(38)
        btn_siparis.clicked.connect(self.go_order)
        nav.addWidget(btn_siparis)
        main_layout.addLayout(nav)

        title = TitleLabel("Müşteri ve Tedarikçi Yönetimi")
        title.setStyleSheet("font-weight: bold; color: #111827;")
        main_layout.addWidget(title)

        # ── Splitter ──────────────────────────────────────────────────────────
        self.splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(self.splitter, stretch=1)

        # ── Sol Panel (Cari Listesi) ──────────────────────────────────────────
        self.left_panel = QFrame()
        self.left_panel.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        self.left_panel.setMinimumWidth(450)
        self.left_panel.setStyleSheet(f"background-color: {CARD_BG}; border-radius: 8px;")
        left_layout = QVBoxLayout(self.left_panel)
        left_layout.setContentsMargins(16, 16, 16, 16)

        left_header = QHBoxLayout()
        self.arama_kutusu = SearchLineEdit()
        self.arama_kutusu.setPlaceholderText("Kişi veya firma ara...")
        self.arama_kutusu.textChanged.connect(self._carileri_yukle)
        left_header.addWidget(self.arama_kutusu, stretch=1)

        btn_yeni = PrimaryPushButton("+ Yeni")
        btn_yeni.clicked.connect(self._yeni_cari_ekle)
        left_header.addWidget(btn_yeni)
        
        self.btn_cari_duzenle = PushButton("Düzenle")
        self.btn_cari_duzenle.clicked.connect(self._cari_duzenle)
        left_header.addWidget(self.btn_cari_duzenle)
        
        self.btn_cari_sil = PushButton("Sil")
        self.btn_cari_sil.setStyleSheet("color: #DC2626;")
        self.btn_cari_sil.clicked.connect(self._cari_sil)
        left_header.addWidget(self.btn_cari_sil)
        
        left_layout.addLayout(left_header)

        # Tedarikçiler Tablosu
        ted_header_row = QHBoxLayout()
        lbl_tedarikciler = QLabel("🏢 Tedarikçiler")
        lbl_tedarikciler.setStyleSheet("font-size: 18px; font-weight: bold; margin-top: 8px; margin-bottom: 4px; color: #111827;")
        ted_header_row.addWidget(lbl_tedarikciler)
        ted_header_row.addStretch()
        self.lbl_tedarikci_toplam = QLabel("")
        self.lbl_tedarikci_toplam.setStyleSheet("font-size: 12px; margin-top: 8px; margin-bottom: 4px;")
        self.lbl_tedarikci_toplam.setTextFormat(Qt.RichText)
        ted_header_row.addWidget(self.lbl_tedarikci_toplam)
        left_layout.addLayout(ted_header_row)

        self.table_tedarikciler = TableWidget()
        self.table_tedarikciler.setColumnCount(3)
        self.table_tedarikciler.setHorizontalHeaderLabels(["İsim/Ünvan", "Telefon", "Bakiye"])
        self.table_tedarikciler.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table_tedarikciler.setSelectionBehavior(QTableWidget.SelectRows)
        self.table_tedarikciler.setSelectionMode(QTableWidget.SingleSelection)
        self.table_tedarikciler.itemSelectionChanged.connect(lambda: self._cari_secildi(self.table_tedarikciler))
        left_layout.addWidget(self.table_tedarikciler)
        
        # Müşteriler Tablosu
        mus_header_row = QHBoxLayout()
        lbl_musteriler = QLabel("👥 Müşteriler")
        lbl_musteriler.setStyleSheet("font-size: 18px; font-weight: bold; margin-top: 16px; margin-bottom: 4px; color: #111827;")
        mus_header_row.addWidget(lbl_musteriler)
        mus_header_row.addStretch()
        self.lbl_musteri_toplam = QLabel("")
        self.lbl_musteri_toplam.setStyleSheet("font-size: 12px; margin-top: 16px; margin-bottom: 4px;")
        self.lbl_musteri_toplam.setTextFormat(Qt.RichText)
        mus_header_row.addWidget(self.lbl_musteri_toplam)
        left_layout.addLayout(mus_header_row)

        self.table_musteriler = TableWidget()
        self.table_musteriler.setColumnCount(3)
        self.table_musteriler.setHorizontalHeaderLabels(["İsim/Ünvan", "Telefon", "Bakiye"])
        self.table_musteriler.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table_musteriler.setSelectionBehavior(QTableWidget.SelectRows)
        self.table_musteriler.setSelectionMode(QTableWidget.SingleSelection)
        self.table_musteriler.itemSelectionChanged.connect(lambda: self._cari_secildi(self.table_musteriler))
        left_layout.addWidget(self.table_musteriler)
        
        self.splitter.addWidget(self.left_panel)

        # ── Sağ Panel (Detay ve Ekstre) ───────────────────────────────────────
        self.right_panel = QFrame()
        self.right_panel.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        self.right_panel.setStyleSheet(f"background-color: {CARD_BG}; border-radius: 8px;")
        self.right_layout = QVBoxLayout(self.right_panel)
        self.right_layout.setContentsMargins(20, 20, 20, 20)
        self.right_layout.setSpacing(16)

        # Placeholder
        self.placeholder_widget = QWidget()
        ph_layout = QVBoxLayout(self.placeholder_widget)
        ph_layout.setAlignment(Qt.AlignCenter)
        icon = IconWidget(FluentIcon.PEOPLE)
        icon.setFixedSize(64, 64)
        ph_layout.addWidget(icon, 0, Qt.AlignCenter)
        lbl = BodyLabel("Lütfen detaylarını görmek için bir kişi veya firma seçin.")
        lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 14px;")
        ph_layout.addWidget(lbl, 0, Qt.AlignCenter)
        self.right_layout.addWidget(self.placeholder_widget)

        # Detay İçeriği (Gizli Başlar)
        self.detay_widget = QWidget()
        detay_layout = QVBoxLayout(self.detay_widget)
        detay_layout.setContentsMargins(0, 0, 0, 0)

        # Üst Kısım: İsim, Bakiye ve Butonlar
        detay_top = QHBoxLayout()
        
        isim_bakiye_layout = QVBoxLayout()
        self.lbl_detay_isim = TitleLabel("-")
        self.lbl_detay_isim.setStyleSheet("font-size: 20px; font-weight: bold;")
        isim_bakiye_layout.addWidget(self.lbl_detay_isim)
        
        self.lbl_detay_bakiye = StrongBodyLabel("0,00 ₺")
        self.lbl_detay_bakiye.setStyleSheet("font-size: 16px;")
        isim_bakiye_layout.addWidget(self.lbl_detay_bakiye)
        
        self.lbl_detay_not = BodyLabel("")
        self.lbl_detay_not.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 13px; font-style: italic; margin-top: 4px;")
        self.lbl_detay_not.setWordWrap(True)
        isim_bakiye_layout.addWidget(self.lbl_detay_not)
        
        detay_top.addLayout(isim_bakiye_layout)
        
        detay_top.addStretch()
        
        self.btn_notlar = PushButton("📝 Notlar")
        self.btn_notlar.clicked.connect(self._not_defteri_ac)
        detay_top.addWidget(self.btn_notlar)
        
        # 1. 📤 Veresiye Mal Verdik (Mavi/Nötr)
        self.btn_mal_verdik = PushButton("📤 Mal Verdik")
        self.btn_mal_verdik.setStyleSheet("color: #2563EB;") # Mavi
        self.btn_mal_verdik.clicked.connect(lambda: self._islem_ac('MAL_VERDIK'))
        detay_top.addWidget(self.btn_mal_verdik)
        
        # 1.5. 🛠️ İşçilik Ücreti (Mor)
        self.btn_iscilik = PushButton("🛠️ İşçilik Ücreti")
        self.btn_iscilik.setStyleSheet("color: #7C3AED;") # Mor
        self.btn_iscilik.clicked.connect(lambda: self._islem_ac('ISCILIK'))
        detay_top.addWidget(self.btn_iscilik)
        
        # 2. 📥 Veresiye Mal Aldık (Turuncu/Uyarı)
        self.btn_mal_aldik = PushButton("📥 Mal Aldık")
        self.btn_mal_aldik.setStyleSheet("color: #D97706;") # Turuncu
        self.btn_mal_aldik.clicked.connect(lambda: self._islem_ac('MAL_ALDIK'))
        detay_top.addWidget(self.btn_mal_aldik)
        
        # 3. 💵 Para Aldık (Yeşil)
        self.btn_para_aldik = PrimaryPushButton("💵 Para Aldık")
        self.btn_para_aldik.setStyleSheet("background-color: #059669;") # Yeşil
        self.btn_para_aldik.clicked.connect(lambda: self._islem_ac('TAHSILAT'))
        detay_top.addWidget(self.btn_para_aldik)
        
        # 4. 💸 Para Verdik (Kırmızı)
        self.btn_para_verdik = PushButton("💸 Para Verdik")
        self.btn_para_verdik.setStyleSheet("color: #DC2626;") # Kırmızı
        self.btn_para_verdik.clicked.connect(lambda: self._islem_ac('ODEME'))
        detay_top.addWidget(self.btn_para_verdik)
        
        detay_layout.addLayout(detay_top)
        
        # Ekstre Tablosu
        lbl_ekstre = SubtitleLabel("Hesap Ekstresi (Geçmiş İşlemler)")
        lbl_ekstre.setStyleSheet("margin-top: 20px;")
        detay_layout.addWidget(lbl_ekstre)
        
        self.table_ekstre = TableWidget()
        self.table_ekstre.setColumnCount(4)
        self.table_ekstre.setHorizontalHeaderLabels(["Tarih", "İşlem Tipi", "Açıklama", "Tutar"])
        ekstre_header = self.table_ekstre.horizontalHeader()
        ekstre_header.setSectionResizeMode(0, QHeaderView.ResizeToContents) # Tarih tamamen sığsın
        ekstre_header.setSectionResizeMode(1, QHeaderView.ResizeToContents) # İşlem Tipi sığsın
        ekstre_header.setSectionResizeMode(2, QHeaderView.Stretch)          # Açıklama boşluğu doldursun
        ekstre_header.setSectionResizeMode(3, QHeaderView.Interactive)
        
        self.table_ekstre.setColumnWidth(3, 130)  # Tutar için başlangıç genişliği
        self.table_ekstre.setSelectionBehavior(QTableWidget.SelectRows)
        self.table_ekstre.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table_ekstre.customContextMenuRequested.connect(self._ekstre_menu_goster)
        detay_layout.addWidget(self.table_ekstre)
        
        self.right_layout.addWidget(self.detay_widget)
        self.detay_widget.setVisible(False)
        
        self.splitter.addWidget(self.right_panel)
        
        # Splitter oranlarını ayarla (Sol 4, Sağ 6)
        self.splitter.setStretchFactor(0, 4)
        self.splitter.setStretchFactor(1, 6)

        self._carileri_yukle()

    def _yeni_cari_ekle(self):
        dialog = YeniCariDialog(parent=self.window())
        if dialog.exec_():
            self._carileri_yukle()

    def _cari_duzenle(self):
        if not self.secili_cari_id:
            return
            
        cariler = self._service.carileri_getir()
        secili_cari = next((c for c in cariler if c["id"] == self.secili_cari_id), None)
        
        if secili_cari:
            dialog = YeniCariDialog(cari_id=self.secili_cari_id, cari_data=secili_cari, parent=self.window())
            if dialog.exec_():
                self._carileri_yukle()

    def _cari_sil(self):
        if not self.secili_cari_id:
            return
            
        cevap = QMessageBox.warning(
            self,
            "Kişiyi Sil",
            "Bu kişiyi ve tüm hesap geçmişini silmek istediğinize emin misiniz?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if cevap == QMessageBox.Yes:
            try:
                self._service.cari_sil(self.secili_cari_id)
                InfoBar.success("Başarılı", "Kişi ve geçmişi silindi.", parent=self.window())
                self._carileri_yukle()
            except Exception as e:
                InfoBar.error("Hata", str(e), parent=self.window())

    def _islem_ac(self, islem_tipi: str):
        if not self.secili_cari_id:
            return
            
        dialog = CariIslemDialog(self.secili_cari_id, self.secili_cari_adi, islem_tipi, self.window())
        dialog.exec_()
        
    def _not_defteri_ac(self):
        if not self.secili_cari_id:
            return
        # Sadece ilgili carinin verisini çek (tüm liste yerine)
        cari = self._service.cari_getir(self.secili_cari_id)
        mevcut_not = cari.get("ozel_not", "") if cari else ""

        dialog = CariNotDialog(self.secili_cari_id, self.secili_cari_adi, mevcut_not, self.window())
        dialog.exec_()

    def verileri_yukle(self):
        """Geriye dönük uyumluluk ve main.py geçişleri için veri yükleme tetikleyicisi"""
        self._carileri_yukle()
        if self.secili_cari_id:
            self._cari_detay_yukle()

    def _carileri_yukle(self):
        eski_secili_id = self.secili_cari_id
        
        arama = self.arama_kutusu.text().strip()
        cariler = self._service.carileri_getir(arama)
        
        tedarikciler = [c for c in cariler if c.get("tip") == "Tedarikçi"]
        musteriler = [c for c in cariler if c.get("tip") != "Tedarikçi"]
        
        # ── Toplam bakiye hesaplaması ──────────────────────────────────────────
        ted_borcumuz = 0.0
        ted_alacagimiz = 0.0
        for c in tedarikciler:
            b = c.get("bakiye", 0.0) or 0.0
            if b < 0:
                ted_borcumuz += abs(b)
            elif b > 0:
                ted_alacagimiz += b

        mus_borcumuz = 0.0
        mus_alacagimiz = 0.0
        for c in musteriler:
            b = c.get("bakiye", 0.0) or 0.0
            if b < 0:
                mus_borcumuz += abs(b)
            elif b > 0:
                mus_alacagimiz += b
        
        self.table_tedarikciler.blockSignals(True)
        self.table_musteriler.blockSignals(True)
        
        self._tabloyu_doldur(self.table_tedarikciler, tedarikciler)
        self._tabloyu_doldur(self.table_musteriler, musteriler)
        
        # --- Tedarikçiler Tablosu Sütun Ayarları ---
        header_ted = self.table_tedarikciler.horizontalHeader()
        header_ted.setSectionResizeMode(0, QHeaderView.Stretch)          # İsim kalan boşluğu alsın
        header_ted.setSectionResizeMode(1, QHeaderView.ResizeToContents) # Telefon içeriğe göre sığsın
        header_ted.setSectionResizeMode(2, QHeaderView.ResizeToContents) # Bakiye içeriğe göre sığsın

        # --- Müşteriler Tablosu Sütun Ayarları ---
        header_mus = self.table_musteriler.horizontalHeader()
        header_mus.setSectionResizeMode(0, QHeaderView.Stretch)          # İsim kalan boşluğu alsın
        header_mus.setSectionResizeMode(1, QHeaderView.ResizeToContents) # Telefon içeriğe göre sığsın
        header_mus.setSectionResizeMode(2, QHeaderView.ResizeToContents) # Bakiye içeriğe göre sığsın
        
        secim_bulundu = False
        if eski_secili_id:
            for tablo, veriler in [(self.table_tedarikciler, tedarikciler), (self.table_musteriler, musteriler)]:
                for i, c in enumerate(veriler):
                    if c["id"] == eski_secili_id:
                        tablo.selectRow(i)
                        secim_bulundu = True
                        break
                if secim_bulundu:
                    break
                    
        self.table_tedarikciler.blockSignals(False)
        self.table_musteriler.blockSignals(False)
        
        if not secim_bulundu:
            self.secili_cari_id = None
            self.secili_cari_adi = ""
            self.placeholder_widget.setVisible(True)
            self.detay_widget.setVisible(False)
            self.table_tedarikciler.clearSelection()
            self.table_musteriler.clearSelection()
        else:
            self._cari_detay_yukle()

        # ── Özet etiketlerini güncelle ────────────────────────────────────────
        self.lbl_tedarikci_toplam.setText(
            f"<span style='color:#DC2626;'>Borcumuz: {ted_borcumuz:,.2f} ₺</span>"
            f" &nbsp;|&nbsp; "
            f"<span style='color:#059669;'>Alacağımız: {ted_alacagimiz:,.2f} ₺</span>"
        )
        self.lbl_musteri_toplam.setText(
            f"<span style='color:#DC2626;'>Borcumuz: {mus_borcumuz:,.2f} ₺</span>"
            f" &nbsp;|&nbsp; "
            f"<span style='color:#059669;'>Alacağımız: {mus_alacagimiz:,.2f} ₺</span>"
        )

    def _tabloyu_doldur(self, tablo, veriler):
        tablo.setRowCount(len(veriler))

        for i, c in enumerate(veriler):
            ad_item = QTableWidgetItem(c["ad_soyad"])
            ad_item.setData(Qt.UserRole, c["id"])
            tablo.setItem(i, 0, ad_item)
            
            telefon_str = c.get("telefon") or "Belirtilmedi"
            tablo.setItem(i, 1, QTableWidgetItem(telefon_str))
            
            bakiye = c["bakiye"]
            bakiye_item = QTableWidgetItem(para_formatla(abs(bakiye)))
            bakiye_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            
            if bakiye > 0:
                bakiye_item.setForeground(Qt.darkGreen)
            elif bakiye < 0:
                bakiye_item.setForeground(Qt.red)
            else:
                bakiye_item.setForeground(Qt.gray)
                
            tablo.setItem(i, 2, bakiye_item)

        # Sütun ayarları _carileri_yukle içinde yapılıyor.

    def _cari_secildi(self, tablo):
        diger_tablo = self.table_musteriler if tablo == self.table_tedarikciler else self.table_tedarikciler
        
        # Diğer tablodaki seçimi temizle
        if diger_tablo.selectedItems():
            diger_tablo.blockSignals(True)
            diger_tablo.clearSelection()
            diger_tablo.blockSignals(False)

        secili_satirlar = tablo.selectedItems()
        if not secili_satirlar:
            self.secili_cari_id = None
            self.secili_cari_adi = ""
            self.placeholder_widget.setVisible(True)
            self.detay_widget.setVisible(False)
            return
            
        row = secili_satirlar[0].row()
        item = tablo.item(row, 0)
        self.secili_cari_id = item.data(Qt.UserRole)
        self.secili_cari_adi = item.text()
        
        self.placeholder_widget.setVisible(False)
        self.detay_widget.setVisible(True)
        
        self._cari_detay_yukle()

    def _cari_detay_yukle(self):
        if not self.secili_cari_id:
            return

        # Sadece ilgili carinin verisini çek (tüm listeyi baştan çekmek yerine)
        cari = self._service.cari_getir(self.secili_cari_id)
        if cari is None:
            # Cari silinmiş olabilir – detay panelini kapat
            self.secili_cari_id = None
            self.secili_cari_adi = ""
            self.placeholder_widget.setVisible(True)
            self.detay_widget.setVisible(False)
            return

        guncel_bakiye = cari.get("bakiye", 0.0) or 0.0
        ozel_not      = cari.get("ozel_not", "") or ""
        tip           = cari.get("tip", "Müşteri")
        telefon       = cari.get("telefon") or "Belirtilmedi"
                
        self.lbl_detay_isim.setText(f"{tip}: {self.secili_cari_adi} - Tel: {telefon}")
        
        if ozel_not:
            self.lbl_detay_not.setText(f"Not: {ozel_not}")
            self.lbl_detay_not.show()
        else:
            self.lbl_detay_not.hide()
        
        bakiye_str = para_formatla(abs(guncel_bakiye))
        if guncel_bakiye > 0:
            self.lbl_detay_bakiye.setText(f"Bakiye: {bakiye_str}")
            self.lbl_detay_bakiye.setStyleSheet("color: #059669; font-size: 16px;")
        elif guncel_bakiye < 0:
            self.lbl_detay_bakiye.setText(f"Bakiye: {bakiye_str}")
            self.lbl_detay_bakiye.setStyleSheet("color: #DC2626; font-size: 16px;")
        else:
            self.lbl_detay_bakiye.setText(f"Bakiye: {bakiye_str}")
            self.lbl_detay_bakiye.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 16px;")

        # Hareketleri yükle
        hareketler = self._service.cari_hareketleri_getir(self.secili_cari_id)
        self.table_ekstre.setRowCount(len(hareketler))
        
        for i, h in enumerate(hareketler):
            # Tarih
            tarih_db = h.get("tarih") or ""
            if len(tarih_db) >= 16:
                yil, ay, gun = tarih_db[0:4], tarih_db[5:7], tarih_db[8:10]
                saat = tarih_db[11:16]
                tarih_str = f"{gun}.{ay}.{yil} {saat}"
            else:
                tarih_str = tarih_db
            self.table_ekstre.setItem(i, 0, QTableWidgetItem(tarih_str))
            
            # İşlem Tipi
            tip = h["islem_tipi"]
            color = Qt.black
            
            if tip == 'TAHSILAT':
                tip_str = "💵 Para Alındı"
                color = Qt.darkGreen
            elif tip == 'ODEME':
                tip_str = "💸 Para Verildi"
                color = Qt.red
            elif tip == 'MAL_VERDIK':
                tip_str = "📤 Mal Verdik"
                color = Qt.blue
            elif tip == 'MAL_ALDIK':
                tip_str = "📥 Mal Aldık"
                color = Qt.darkYellow
            elif tip == 'ISCILIK':
                tip_str = "🛠️ İşçilik Ücreti"
                color = Qt.darkMagenta
            else:
                tip_str = tip
                
            tip_item = QTableWidgetItem(tip_str)
            tip_item.setForeground(color)
            self.table_ekstre.setItem(i, 1, tip_item)
            
            # Açıklama
            self.table_ekstre.setItem(i, 2, QTableWidgetItem(h.get("aciklama", "")))
            
            # Tutar
            tutar_item = QTableWidgetItem(para_formatla(h["tutar"]))
            tutar_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            tutar_item.setForeground(color)
            self.table_ekstre.setItem(i, 3, tutar_item)

    def _ekstre_menu_goster(self, pos):
        if not self.secili_cari_id:
            return
            
        satir = self.table_ekstre.rowAt(pos.y())
        if satir < 0:
            return
            
        hareketler = self._service.cari_hareketleri_getir(self.secili_cari_id)
        if satir >= len(hareketler):
            return
            
        secili_hareket = hareketler[satir]
        
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #ffffff;
                color: #333333;
                border: 1px solid #cccccc;
                border-radius: 5px;
                padding: 5px;
            }
            QMenu::item {
                padding: 8px 25px;
                background-color: transparent;
            }
            QMenu::item:selected {
                background-color: #0078D7; /* Seçili olduğunda mavi */
                color: white;
                border-radius: 3px;
            }
        """)
        
        # Sadece tutar düzenleme ve silme olduğu için
        btn_duzenle = menu.addAction("İşlemi Düzenle")
        btn_sil = menu.addAction("İşlemi Sil")
        
        secim = menu.exec_(self.table_ekstre.viewport().mapToGlobal(pos))
        
        if secim == btn_duzenle:
            self._hareket_duzenle(secili_hareket)
        elif secim == btn_sil:
            self._hareket_sil(secili_hareket)

    def _hareket_duzenle(self, hareket: dict):
        dialog = HareketDuzenleDialog(hareket["id"], float(hareket["tutar"]), hareket.get("aciklama", ""), self.window())
        if dialog.exec_():
            self._carileri_yukle()
            
    def _hareket_sil(self, hareket: dict):
        cevap = QMessageBox.warning(
            self,
            "İşlemi Sil",
            "Bu işlemi silmek, kasaya ve cari bakiyeye olan etkisini geri alacaktır. Emin misiniz?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if cevap == QMessageBox.Yes:
            try:
                self._service.cari_hareket_sil(hareket["id"])
                InfoBar.success("Başarılı", "İşlem silindi ve hesaplar güncellendi.", parent=self.window())
                self._carileri_yukle()
            except Exception as e:
                InfoBar.error("Hata", str(e), parent=self.window())
