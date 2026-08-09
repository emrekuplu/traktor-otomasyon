from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QFormLayout
from qfluentwidgets import (
    StrongBodyLabel, BodyLabel, LineEdit, ComboBox, DoubleSpinBox,
    PrimaryPushButton, PushButton, InfoBar, TextEdit
)
from constants import CARD_BG
from services.cari_service import CariService

class YeniCariDialog(QDialog):
    def __init__(self, cari_id=None, cari_data=None, parent=None):
        super().__init__(parent)
        self.cari_id = cari_id
        self.is_edit = bool(cari_id)
        
        baslik = "Kişi/Firma Düzenle" if self.is_edit else "Yeni Kişi/Firma Ekle"
        self.setWindowTitle(baslik)
        self.setFixedSize(400, 400)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"QDialog {{ background-color: {CARD_BG}; }}")
        
        self.service = CariService()
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        title = StrongBodyLabel(baslik)
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title)
        
        form = QFormLayout()
        form.setSpacing(12)
        
        self.input_ad = LineEdit()
        self.input_ad.setPlaceholderText("İsim Soyisim veya Firma Adı")
        form.addRow(BodyLabel("Ad Soyad/Ünvan:"), self.input_ad)
        
        self.input_tel = LineEdit()
        self.input_tel.setPlaceholderText("05XX XXX XX XX")
        form.addRow(BodyLabel("Telefon:"), self.input_tel)
        
        self.input_tip = ComboBox()
        self.input_tip.addItems(["Müşteri", "Tedarikçi"])
        form.addRow(BodyLabel("Kişi/Firma Tipi:"), self.input_tip)
        
        self.input_not = TextEdit()
        self.input_not.setPlaceholderText("Özel Not (İsteğe Bağlı)")
        self.input_not.setFixedHeight(60)
        form.addRow(BodyLabel("Özel Not:"), self.input_not)
        
        layout.addLayout(form)
        layout.addStretch()
        
        if self.is_edit and cari_data:
            self.input_ad.setText(cari_data.get("ad_soyad", ""))
            self.input_tel.setText(cari_data.get("telefon", ""))
            self.input_tip.setCurrentText(cari_data.get("tip", "Müşteri"))
            self.input_not.setText(cari_data.get("ozel_not", ""))
        
        btn_layout = QHBoxLayout()
        btn_iptal = PushButton("İptal")
        btn_iptal.clicked.connect(self.reject)
        
        btn_kaydet = PrimaryPushButton("Kaydet")
        btn_kaydet.clicked.connect(self._kaydet)
        
        btn_layout.addStretch()
        btn_layout.addWidget(btn_iptal)
        btn_layout.addWidget(btn_kaydet)
        layout.addLayout(btn_layout)

    def _kaydet(self):
        ad = self.input_ad.text().strip()
        tel = self.input_tel.text().strip()
        tip = self.input_tip.currentText()
        ozel_not = self.input_not.toPlainText().strip()
        
        if not ad:
            InfoBar.error("Hata", "Lütfen isim veya firma adı giriniz.", parent=self)
            return
            
        try:
            if self.is_edit:
                self.service.cari_guncelle(self.cari_id, ad, tip, tel, ozel_not)
                InfoBar.success("Başarılı", f"{ad} güncellendi.", parent=self.window())
            else:
                self.service.cari_ekle(ad, tip, tel, ozel_not)
                InfoBar.success("Başarılı", f"{ad} eklendi.", parent=self.window())
            self.accept()
        except ValueError as ve:
            InfoBar.error("Hata", str(ve), parent=self)
        except Exception as e:
            InfoBar.error("Hata", str(e), parent=self)


class CariIslemDialog(QDialog):
    def __init__(self, cari_id: int, cari_adi: str, islem_tipi: str, parent=None):
        super().__init__(parent)
        self.cari_id = cari_id
        self.islem_tipi = islem_tipi # 'TAHSILAT', 'ODEME', 'MAL_VERDIK', 'MAL_ALDIK', 'ISCILIK'
        self.service = CariService()
        
        if islem_tipi == 'TAHSILAT':
            baslik = "Tahsilat Al - " + cari_adi
        elif islem_tipi == 'ODEME':
            baslik = "Ödeme Yap - " + cari_adi
        elif islem_tipi == 'MAL_VERDIK':
            baslik = "Mal / Ürün Ver - " + cari_adi
        elif islem_tipi == 'ISCILIK':
            baslik = "İşçilik Ücreti Ekle - " + cari_adi
        elif islem_tipi == 'MAL_ALDIK':
            baslik = "Mal / Ürün Al - " + cari_adi
        else:
            baslik = "İşlem"
            
        self.setWindowTitle(baslik)
        self.setFixedSize(400, 320)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"QDialog {{ background-color: {CARD_BG}; }}")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        title = StrongBodyLabel(f"{baslik} - {cari_adi}")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title)
        
        form = QFormLayout()
        form.setSpacing(12)
        
        self.input_tutar = DoubleSpinBox()
        self.input_tutar.setRange(0.00, 9999999.99)
        self.input_tutar.setDecimals(2)
        self.input_tutar.setSuffix(" ₺")
        form.addRow(BodyLabel("Tutar:"), self.input_tutar)
        
        self.input_aciklama = LineEdit()
        self.input_aciklama.setPlaceholderText("Örn: Elden ödeme, havale vb.")
        form.addRow(BodyLabel("Açıklama:"), self.input_aciklama)
        
        layout.addLayout(form)
        layout.addStretch()
        
        btn_layout = QHBoxLayout()
        btn_iptal = PushButton("İptal")
        btn_iptal.clicked.connect(self.reject)
        
        btn_kaydet = PrimaryPushButton("İşlemi Tamamla")
        btn_kaydet.clicked.connect(self._kaydet)
        
        btn_layout.addStretch()
        btn_layout.addWidget(btn_iptal)
        btn_layout.addWidget(btn_kaydet)
        layout.addLayout(btn_layout)

    def _kaydet(self):
        tutar = self.input_tutar.value()
        aciklama = self.input_aciklama.text().strip()
        kasa_id = 1 # Varsayılan olarak Ana Kasa (ID: 1) kullanılıyor.
        
        if tutar <= 0:
            InfoBar.error("Hata", "Geçerli bir tutar giriniz.", parent=self)
            return
            
        try:
            self.service.cari_islem_yap(self.cari_id, self.islem_tipi, tutar, aciklama, kasa_id)
            InfoBar.success("Başarılı", "İşlem kaydedildi.", parent=self.window())
            self.accept()
        except Exception as e:
            InfoBar.error("Hata", str(e), parent=self)


class CariNotDialog(QDialog):
    def __init__(self, cari_id: int, cari_adi: str, mevcut_not: str, parent=None):
        super().__init__(parent)
        self.cari_id = cari_id
        self.service = CariService()
        
        self.setWindowTitle(f"Notlar - {cari_adi}")
        self.setFixedSize(500, 400)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"QDialog {{ background-color: {CARD_BG}; }}")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        title = StrongBodyLabel(f"📝 {cari_adi} - Özel Not Defteri")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title)
        
        self.input_not = TextEdit()
        self.input_not.setPlaceholderText("Bu kişi veya firma hakkında özel notlarınızı buraya yazabilirsiniz...")
        self.input_not.setText(mevcut_not)
        layout.addWidget(self.input_not, stretch=1)
        
        btn_layout = QHBoxLayout()
        btn_iptal = PushButton("İptal")
        btn_iptal.clicked.connect(self.reject)
        
        btn_kaydet = PrimaryPushButton("Kaydet")
        btn_kaydet.clicked.connect(self._kaydet)
        
        btn_layout.addStretch()
        btn_layout.addWidget(btn_iptal)
        btn_layout.addWidget(btn_kaydet)
        layout.addLayout(btn_layout)

    def _kaydet(self):
        yeni_not = self.input_not.toPlainText().strip()
        try:
            self.service.cari_not_guncelle(self.cari_id, yeni_not)
            InfoBar.success("Başarılı", "Not kaydedildi.", parent=self.window())
            self.accept()
        except Exception as e:
            InfoBar.error("Hata", str(e), parent=self)

class HareketDuzenleDialog(QDialog):
    def __init__(self, hareket_id: int, mevcut_tutar: float, mevcut_aciklama: str, parent=None):
        super().__init__(parent)
        self.hareket_id = hareket_id
        self.service = CariService()
        
        self.setWindowTitle("İşlemi Düzenle")
        self.setFixedSize(400, 250)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"QDialog {{ background-color: {CARD_BG}; }}")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        title = StrongBodyLabel("İşlemi Düzenle")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title)
        
        form = QFormLayout()
        form.setSpacing(12)
        
        self.input_tutar = DoubleSpinBox()
        self.input_tutar.setRange(0.00, 9999999.99)
        self.input_tutar.setDecimals(2)
        self.input_tutar.setValue(mevcut_tutar)
        form.addRow(BodyLabel("Yeni Tutar:"), self.input_tutar)
        
        self.input_aciklama = LineEdit()
        self.input_aciklama.setText(mevcut_aciklama)
        form.addRow(BodyLabel("Yeni Açıklama:"), self.input_aciklama)
        
        layout.addLayout(form)
        layout.addStretch()
        
        btn_layout = QHBoxLayout()
        btn_iptal = PushButton("İptal")
        btn_iptal.clicked.connect(self.reject)
        
        btn_kaydet = PrimaryPushButton("Güncelle")
        btn_kaydet.clicked.connect(self._kaydet)
        
        btn_layout.addStretch()
        btn_layout.addWidget(btn_iptal)
        btn_layout.addWidget(btn_kaydet)
        layout.addLayout(btn_layout)

    def _kaydet(self):
        yeni_tutar = self.input_tutar.value()
        yeni_aciklama = self.input_aciklama.text().strip()
        
        if yeni_tutar <= 0:
            InfoBar.error("Hata", "Geçerli bir tutar giriniz.", parent=self)
            return
            
        try:
            self.service.cari_hareket_guncelle(self.hareket_id, yeni_tutar, yeni_aciklama)
            InfoBar.success("Başarılı", "İşlem güncellendi.", parent=self.window())
            self.accept()
        except Exception as e:
            InfoBar.error("Hata", str(e), parent=self)
