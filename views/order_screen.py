import os
from PyQt5.QtCore import Qt, pyqtSignal, QTimer
from PyQt5.QtGui import QColor, QPixmap
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea, QFrame,
    QLabel, QSplitter, QGridLayout, QSizePolicy, QApplication
)
from PyQt5.QtWidgets import QGraphicsDropShadowEffect
from qfluentwidgets import (
    TitleLabel, SubtitleLabel, StrongBodyLabel, BodyLabel, CaptionLabel,
    SearchLineEdit, PushButton, PrimaryPushButton, InfoBar, FlowLayout,
    IconWidget, FluentIcon
)
from constants import BG_COLOR, TEXT_MUTED, CARD_BG, para_formatla
from services.urun_service import UrunService
from services.pos_service import PosService
from core.events import event_bus
from qfluentwidgets import LineEdit


class PosUrunKarti(QFrame):
    """
    Hızlı satış ekranı için sade ürün kartı.
    Tıklandığında `on_click(urun_dict)` tetiklenir.
    """
    def __init__(self, urun: dict, on_click, parent=None):
        super().__init__(parent)
        self.urun = urun
        self._on_click = on_click
        self.setMinimumWidth(130)
        self.setMaximumWidth(170)
        self.setMinimumHeight(160)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_StyledBackground, True)
        
        self.setStyleSheet("""
            PosUrunKarti {
                min-width: 130px; max-width: 170px;
                background-color: #FFFFFF;
                border: 1px solid #E5E7EB;
                border-radius: 8px;
            }
            PosUrunKarti:hover {
                border: 1px solid #9CA3AF;
                background-color: #F9FAFB;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # Görsel
        img_lbl = QLabel()
        img_lbl.setAlignment(Qt.AlignCenter)
        resim_yolu = urun.get("resim_yolu")
        if resim_yolu and os.path.exists(resim_yolu):
            pix = QPixmap(resim_yolu).scaled(80, 60, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            img_lbl.setPixmap(pix)
        else:
            img_lbl.setText("📦")
            img_lbl.setStyleSheet("font-size: 32px; background: transparent;")
        layout.addWidget(img_lbl, 0, Qt.AlignCenter)

        # Ad & Fiyat
        ad = urun.get("ad", "")
        if len(ad) > 30:
            ad = ad[:27] + "..."
        ad_lbl = StrongBodyLabel(ad)
        ad_lbl.setWordWrap(True)
        ad_lbl.setAlignment(Qt.AlignCenter)
        ad_lbl.setStyleSheet("font-size: 12px; color: #1F2937; background: transparent;")
        layout.addWidget(ad_lbl, 1, Qt.AlignCenter)

        fiyat = urun.get("satis_fiyati", 0.0)
        fiyat_lbl = SubtitleLabel(para_formatla(fiyat))
        fiyat_lbl.setStyleSheet("font-size: 13px; color: #059669; font-weight: bold; background: transparent;")
        layout.addWidget(fiyat_lbl, 0, Qt.AlignCenter)

        # Stok durumu
        stok = urun.get("stok", 0)
        stok_lbl = CaptionLabel(f"Stok: {stok}")
        color = "#DC2626" if stok <= 0 else "#6B7280"
        stok_lbl.setStyleSheet(f"color: {color}; background: transparent;")
        layout.addWidget(stok_lbl, 0, Qt.AlignCenter)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._on_click(self.urun)
        super().mousePressEvent(event)


class CartItemWidget(QFrame):
    """Sepetteki bir kalemi temsil eder."""
    def __init__(self, urun: dict, miktar: int, on_miktar_degis, on_sil, parent=None):
        super().__init__(parent)
        self.urun = urun
        self.miktar = miktar
        self.urun_id = urun["id"]
        
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet("""
            CartItemWidget {
                background-color: #FFFFFF;
                border-bottom: 1px solid #E5E7EB;
            }
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # İsim ve Kod
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        
        ad = urun.get("ad", "")
        if len(ad) > 25:
            ad = ad[:22] + "..."
            
        ad_lbl = StrongBodyLabel(ad)
        ad_lbl.setStyleSheet("font-size: 13px; color: #1F2937; background: transparent;")
        info_layout.addWidget(ad_lbl)
        
        kod_lbl = CaptionLabel(urun.get("kod", ""))
        kod_lbl.setStyleSheet("color: #9CA3AF; background: transparent;")
        info_layout.addWidget(kod_lbl)
        layout.addLayout(info_layout, stretch=1)

        # Miktar Ayarı (Büyük ve Belirgin Butonlar)
        btn_style = """
            PushButton {
                background-color: #E0E0E0; border: 1px solid #BDBDBD; border-radius: 4px;
                color: #1F2937; font-size: 18px; font-weight: bold; padding: 0;
            }
            PushButton:hover { background-color: #D6D6D6; }
        """
        
        btn_minus = PushButton("-")
        btn_minus.setFixedSize(34, 34)
        btn_minus.setStyleSheet(btn_style)
        btn_minus.clicked.connect(lambda: on_miktar_degis(self.urun_id, -1))
        layout.addWidget(btn_minus)

        self.miktar_lbl = BodyLabel(str(self.miktar))
        self.miktar_lbl.setAlignment(Qt.AlignCenter)
        self.miktar_lbl.setFixedWidth(30)
        layout.addWidget(self.miktar_lbl)

        btn_plus = PushButton("+")
        btn_plus.setFixedSize(34, 34)
        btn_plus.setStyleSheet(btn_style)
        btn_plus.clicked.connect(lambda: on_miktar_degis(self.urun_id, 1))
        layout.addWidget(btn_plus)

        # Ara Toplam
        ara_toplam = self.miktar * urun.get("satis_fiyati", 0.0)
        self.fiyat_lbl = StrongBodyLabel(para_formatla(ara_toplam))
        self.fiyat_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.fiyat_lbl.setFixedWidth(100)
        layout.addWidget(self.fiyat_lbl)

        # Sil Butonu
        btn_sil = PushButton("🗑")
        btn_sil.setFixedSize(32, 32)
        btn_sil.setStyleSheet("color: #DC2626; border: none; background: transparent;")
        btn_sil.setCursor(Qt.PointingHandCursor)
        btn_sil.clicked.connect(lambda: on_sil(self.urun_id))
        layout.addWidget(btn_sil)

    def miktar_guncelle(self, yeni_miktar):
        self.miktar = yeni_miktar
        self.miktar_lbl.setText(str(self.miktar))
        ara_toplam = self.miktar * self.urun.get("satis_fiyati", 0.0)
        self.fiyat_lbl.setText(para_formatla(ara_toplam))


class OrderScreen(QWidget):
    """
    Yeni Sipariş Oluştur (Hızlı Satış / POS) Ekranı.
    Sol Kolon: Ürün arama ve vitrin
    Sağ Kolon: Sepet (Fiş), Toplam, Ödeme Butonları
    """

    def __init__(self, go_back, go_stock, go_finance, parent=None):
        super().__init__(parent)
        self.go_back = go_back
        self._service = UrunService()
        self._pos_service = PosService()
        
        # State
        self.tum_urunler = []
        self.cart = {}  # urun_id -> {'urun': dict, 'miktar': int}

        # EventBus abonelikleri
        event_bus.urun_degisti.connect(self._verileri_yukle)
        event_bus.stok_degisti.connect(self._verileri_yukle)
        if hasattr(event_bus, 'tekil_stok_guncellendi'):
            event_bus.tekil_stok_guncellendi.connect(self._verileri_yukle)

        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"background-color: {BG_COLOR};")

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
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)

        self.scroll_main.setWidget(container)
        main_layout.addWidget(self.scroll_main)

        # ── Header ──
        header = QHBoxLayout()
        btn_geri = PushButton("← Ana Menü")
        btn_geri.setFixedHeight(38)
        btn_geri.clicked.connect(self.go_back)
        header.addWidget(btn_geri)

        title = TitleLabel("Hızlı Satış (POS)")
        title.setStyleSheet("font-weight: bold; color: #111827; margin-left: 16px;")
        header.addWidget(title)
        header.addStretch()
        root.addLayout(header)

        # ── Main Content (Splitter) ──
        splitter = QSplitter(Qt.Horizontal)
        splitter.setStyleSheet("QSplitter::handle { background-color: #E5E7EB; width: 1px; }")

        # Sol Kolon (Ürünler)
        self.left_panel = QWidget()
        left_layout = QVBoxLayout(self.left_panel)
        left_layout.setContentsMargins(0, 0, 16, 0)

        self.search_input = SearchLineEdit()
        self.search_input.setPlaceholderText("Ürün Ara (İsim, Kod veya Barkod)...")
        self.search_input.setFixedHeight(44)
        self.search_input.setStyleSheet("""
            SearchLineEdit {
                border: 2px solid #D1D5DB;
                border-radius: 8px;
                background-color: #FFFFFF;
                font-size: 15px;
                padding-left: 12px;
                color: #111827;
            }
            SearchLineEdit:focus {
                border: 2px solid #3B82F6;
            }
        """)
        self.search_input.textChanged.connect(self._filtrele)
        left_layout.addWidget(self.search_input)

        self.scroll_left = QScrollArea()
        self.scroll_left.setWidgetResizable(True)
        self.scroll_left.setFrameShape(QFrame.NoFrame)
        self.scroll_left.setStyleSheet("background: transparent;")
        
        self.flow_container = QWidget()
        self.flow_container.setStyleSheet("background: transparent;")
        self.flow_layout = FlowLayout(self.flow_container, needAni=False)
        self.flow_layout.setContentsMargins(4, 16, 4, 16)
        self.flow_layout.setHorizontalSpacing(8)
        self.flow_layout.setVerticalSpacing(8)
        
        self.scroll_left.setWidget(self.flow_container)
        left_layout.addWidget(self.scroll_left)
        splitter.addWidget(self.left_panel)

        # Sağ Kolon (Tezgah / Fiş)
        self.right_panel = QFrame()
        self.right_panel.setAttribute(Qt.WA_StyledBackground, True)
        self.right_panel.setStyleSheet("""
            QFrame {
                background-color: #F3F4F6;
                border: 1px solid #D1D5DB;
                border-radius: 12px;
            }
        """)
        right_layout = QVBoxLayout(self.right_panel)
        right_layout.setContentsMargins(16, 16, 16, 16)
        right_layout.setSpacing(12)

        fis_baslik = SubtitleLabel("Sepetiniz")
        fis_baslik.setStyleSheet("font-weight: bold; color: #1F2937; background: transparent; border: none;")
        right_layout.addWidget(fis_baslik)

        # Cart Items
        self.cart_scroll = QScrollArea()
        self.cart_scroll.setWidgetResizable(True)
        self.cart_scroll.setFrameShape(QFrame.NoFrame)
        self.cart_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.cart_scroll.setStyleSheet("background: transparent; border: none;")
        
        self.cart_container = QWidget()
        self.cart_container.setStyleSheet("background: transparent;")
        self.cart_layout = QVBoxLayout(self.cart_container)
        self.cart_layout.setContentsMargins(0, 0, 0, 0)
        self.cart_layout.setSpacing(0)
        self.cart_layout.setAlignment(Qt.AlignTop)
        
        self.cart_scroll.setWidget(self.cart_container)
        right_layout.addWidget(self.cart_scroll, stretch=1)

        # Toplam Tutar
        bottom_frame = QFrame()
        bottom_frame.setStyleSheet("background: transparent; border-top: 2px dashed #D1D5DB;")
        bottom_layout = QVBoxLayout(bottom_frame)
        bottom_layout.setContentsMargins(0, 16, 0, 0)

        self.lbl_toplam = TitleLabel("Genel Toplam: 0,00 ₺")
        self.lbl_toplam.setAlignment(Qt.AlignRight)
        self.lbl_toplam.setStyleSheet("font-size: 32px; font-weight: bold; color: #111827; border: none;")
        bottom_layout.addWidget(self.lbl_toplam)
        
        self.input_musteri = LineEdit()
        self.input_musteri.setPlaceholderText("Müşteri Adı (Boş bırakılırsa Perakende Müşteri)")
        self.input_musteri.setFixedHeight(40)
        bottom_layout.addWidget(self.input_musteri)
        
        bottom_layout.addSpacing(8)

        # Ödeme Butonları
        btns_layout = QHBoxLayout()
        btns_layout.setSpacing(12)
        
        self.btn_nakit = PushButton("💵 Nakit")
        self.btn_nakit.setFixedHeight(60)
        self.btn_nakit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_nakit.setStyleSheet("""
            PushButton { background-color: #66BB6A; color: white; font-size: 18px; font-weight: bold; border-radius: 10px; border: none; }
            PushButton:hover { background-color: #57A65A; }
        """)
        self.btn_nakit.clicked.connect(lambda: self._odeme_yap("Nakit"))
        btns_layout.addWidget(self.btn_nakit)

        self.btn_kredi = PushButton("💳 Kredi Kartı")
        self.btn_kredi.setFixedHeight(60)
        self.btn_kredi.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_kredi.setStyleSheet("""
            PushButton { background-color: #6CA0DC; color: white; font-size: 18px; font-weight: bold; border-radius: 10px; border: none; }
            PushButton:hover { background-color: #5B8CBE; }
        """)
        self.btn_kredi.clicked.connect(lambda: self._odeme_yap("Kredi Kartı"))
        btns_layout.addWidget(self.btn_kredi)

        self.btn_veresiye = PushButton("📝 Veresiye / Cari")
        self.btn_veresiye.setFixedHeight(60)
        self.btn_veresiye.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_veresiye.setStyleSheet("""
            PushButton { background-color: #E28743; color: white; font-size: 18px; font-weight: bold; border-radius: 10px; border: none; }
            PushButton:hover { background-color: #C6763A; }
        """)
        self.btn_veresiye.clicked.connect(lambda: self._odeme_yap("Veresiye/Cari"))
        btns_layout.addWidget(self.btn_veresiye)

        bottom_layout.addLayout(btns_layout)
        right_layout.addWidget(bottom_frame, stretch=0)

        splitter.addWidget(self.right_panel)
        splitter.setSizes([650, 450])
        root.addWidget(splitter, stretch=1)

        self._verileri_yukle()

    def _verileri_yukle(self):
        try:
            self.tum_urunler = self._service.tum_urunleri_getir()
        except Exception as e:
            InfoBar.error(title="Veri Hatası", content=f"Ürünler yüklenirken hata: {str(e)}", parent=self, duration=4000)
            return
        self._filtrele(self.search_input.text())
        
        # Eğer sepetimizdeki bir ürün veritabanından silinmişse sepetten çıkar
        gecerli_id_listesi = {u["id"] for u in self.tum_urunler}
        silinecekler = []
        for urun_id in self.cart:
            if urun_id not in gecerli_id_listesi:
                silinecekler.append(urun_id)
        
        if silinecekler:
            for uid in silinecekler:
                del self.cart[uid]
            self._sepet_guncelle()

    def _filtrele(self, metin: str):
        # Akıcı olması için mevcut widget'ları temizle
        while self.flow_layout.count():
            item = self.flow_layout.takeAt(0)
            widget = item.widget() if hasattr(item, "widget") else item
            if widget:
                widget.deleteLater()

        metin = metin.lower()
        for u in self.tum_urunler:
            ad = (u.get("ad") or "").lower()
            kod = (u.get("kod") or "").lower()
            if not metin or metin in ad or metin in kod:
                kart = PosUrunKarti(u, on_click=self._sepete_ekle)
                self.flow_layout.addWidget(kart)
                
        # FlowLayout'un yüksekliğini güncellemesi için
        self.flow_layout.update()

    def _sepete_ekle(self, urun: dict):
        # Stok kontrolü: Sepete stok=0 ürün eklenemez
        if urun.get("stok", 0) <= 0:
            InfoBar.warning(
                title="Stok Yok",
                content=f"'{urun.get('ad', '')}' ürününün stoğu tükenmiş!",
                parent=self,
                duration=2000,
            )
            return
        urun_id = urun["id"]
        if urun_id in self.cart:
            # Sepetteki miktar stok adedini geçmesin
            mevcut_miktar = self.cart[urun_id]["miktar"]
            if mevcut_miktar >= urun.get("stok", 0):
                InfoBar.warning(
                    title="Yetersiz Stok",
                    content=f"'{urun.get('ad', '')}' için yeterli stok yok! (Mevcut: {urun.get('stok', 0)})",
                    parent=self,
                    duration=2000,
                )
                return
            self.cart[urun_id]["miktar"] += 1
            self._kismi_sepet_guncelle(urun_id, self.cart[urun_id]["miktar"])
        else:
            self.cart[urun_id] = {"urun": urun, "miktar": 1}
            self._sepet_guncelle()

    def _sepet_miktar_degistir(self, urun_id: int, degisim: int):
        if urun_id in self.cart:
            yeni = self.cart[urun_id]["miktar"] + degisim
            if yeni <= 0:
                del self.cart[urun_id]
                self._sepet_guncelle()
            else:
                self.cart[urun_id]["miktar"] = yeni
                self._kismi_sepet_guncelle(urun_id, yeni)

    def _sepetten_sil(self, urun_id: int):
        if urun_id in self.cart:
            del self.cart[urun_id]
            self._sepet_guncelle()

    def _kismi_sepet_guncelle(self, urun_id: int, yeni_miktar: int):
        # Arayüzdeki ilgili CartItemWidget'i bulup sadece onu güncelle
        for i in range(self.cart_layout.count()):
            item = self.cart_layout.itemAt(i)
            widget = item.widget() if hasattr(item, "widget") else item
            if isinstance(widget, CartItemWidget) and widget.urun_id == urun_id:
                widget.miktar_guncelle(yeni_miktar)
                break
        
        # Genel toplamı güncelle
        toplam = sum(data["miktar"] * data["urun"].get("satis_fiyati", 0.0) for data in self.cart.values())
        self.lbl_toplam.setText(f"Genel Toplam: {para_formatla(toplam)}")

    def _sepet_guncelle(self):
        # Arayüzü temizle
        while self.cart_layout.count():
            item = self.cart_layout.takeAt(0)
            widget = item.widget() if hasattr(item, "widget") else item
            if widget:
                widget.deleteLater()

        toplam = 0.0
        for uid, data in self.cart.items():
            urun = data["urun"]
            miktar = data["miktar"]
            ara_toplam = miktar * urun.get("satis_fiyati", 0.0)
            toplam += ara_toplam
            
            w = CartItemWidget(
                urun=urun,
                miktar=miktar,
                on_miktar_degis=self._sepet_miktar_degistir,
                on_sil=self._sepetten_sil
            )
            safe_idx = max(0, self.cart_layout.count() - 1)
            self.cart_layout.insertWidget(safe_idx, w)

        self.lbl_toplam.setText(f"Genel Toplam: {para_formatla(toplam)}")

    def _odeme_yap(self, odeme_tipi: str):
        if not self.cart:
            InfoBar.warning(title="Hata", content="Sepet boş!", parent=self, duration=2000)
            return

        # Sepet detaylarını hazırla
        sepet_items = []
        toplam_tutar = 0.0
        for uid, data in self.cart.items():
            urun = data["urun"]
            miktar = data["miktar"]
            fiyat = urun.get("satis_fiyati", 0.0)
            sepet_items.append({
                "urun_id": uid,
                "miktar": miktar,
                "birim_fiyat": fiyat
            })
            toplam_tutar += miktar * fiyat

        # Müşteri adını belirle
        musteri_adi = self.input_musteri.text().strip()
        if not musteri_adi:
            musteri_adi = "Perakende Müşteri"

        # Ödemeleri hazırla
        odemeler = []
        if odeme_tipi == "Nakit":
            kasalar = self._pos_service.kasalari_getir()
            kasa_id = kasalar[0]["id"] if kasalar else None
            odemeler.append({"odeme_tipi": "NAKIT", "tutar": toplam_tutar, "kasa_id": kasa_id, "banka_id": None})
            
        elif odeme_tipi == "Kredi Kartı":
            bankalar = self._pos_service.bankalari_getir()
            banka_id = bankalar[0]["id"] if bankalar else None
            odemeler.append({"odeme_tipi": "KREDI_KARTI", "tutar": toplam_tutar, "kasa_id": None, "banka_id": banka_id})
            
        elif odeme_tipi == "Veresiye/Cari":
            # Veresiye satışlarda tahsilat sıfır
            pass

        # Butonları kilitle (Spam koruması)
        self.btn_nakit.setEnabled(False)
        self.btn_kredi.setEnabled(False)
        self.btn_veresiye.setEnabled(False)
        QApplication.processEvents()
        
        try:
            # Satışı tamamla (Transaction + EventBus Trigger)
            self._pos_service.satis_yap(sepet_items, odemeler, indirim=0.0, musteri_adi=musteri_adi)
            
            mesaj = f"Satış ({odeme_tipi}) başarıyla tamamlandı!\nMüşteri: {musteri_adi}"
            InfoBar.success(title="Başarılı", content=mesaj, parent=self, duration=3000)
            
            # Formu temizle
            self.cart.clear()
            self._sepet_guncelle()
            self.input_musteri.clear()
            # _verileri_yukle EventBus sinyali ile zaten tetiklenecek

        except Exception as e:
            InfoBar.error(title="Hata", content=f"İşlem sırasında hata oluştu:\n{str(e)}", parent=self, duration=4000)
        finally:
            # İşlem bitince butonları geri aç
            self.btn_nakit.setEnabled(True)
            self.btn_kredi.setEnabled(True)
            self.btn_veresiye.setEnabled(True)

