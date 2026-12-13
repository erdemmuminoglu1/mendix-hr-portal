# IKPortal – Çalışan Self Servis & İK Portalı (Mendix 11.15)

Kurgusal şirket: Karaçam Endüstri A.Ş. – alüminyum profil üretimi, 180 çalışan
(İzmir Çiğli merkez 60 kişi, Manisa OSB fabrika 120 kişi; 70 beyaz yaka, 110 mavi yaka).
Birimler: Genel Müdürlük, İK, Finans, Satış, Satın Alma, Üretim, Kalite, Depo ve Lojistik, Bilgi İşlem.

## Modüller
IK_Temel, Izin, Bordro, Belge, Icerik, Ortak

## Roller (modül rolleri + user role'ler)
- Calisan: kendi kaydı, kendi izin/bordro/belge/hareket kayıtları; duyuruları okur.
- Yonetici: Calisan + ekibinin (Yonetici ilişkisi kendisi olan çalışanlar) izin talepleri, hareketleri, görev tanımları; ekibinin izinlerini onaylar/reddeder. Ekibin bordrosunu ve özlük belgelerini GÖREMEZ.
- IKUzmani: tüm kayıtları görür/düzenler; duyuru yayınlar; bordro yükler.
- SistemYoneticisi: kullanıcı ve ayarlar (Administration modülü).
User roles: Calisan, Yonetici (Calisan+Yonetici), IK (Calisan+IKUzmani), Admin.
Erişim kuralları XPath ile: Calisan ↔ System.User ilişkisi (Calisan_Account) üzerinden "kendi kaydı".

## Veri modeli
| Modül | Entity | Attribute'lar | İlişkiler |
|---|---|---|---|
| IK_Temel | Birim | Ad (string 100), Kod (string 20) | Birim_UstBirim → Birim |
| IK_Temel | Pozisyon | Ad, Kod | Pozisyon_Birim → Birim |
| IK_Temel | GorevTanimi | Amac (string unlimited), Sorumluluklar (unlimited), Yetkinlikler (unlimited), Versiyon (integer), GecerlilikTarihi (datetime) | GorevTanimi_Pozisyon → Pozisyon |
| IK_Temel | Calisan | SicilNo (string 20, unique), Ad, Soyad, Eposta, Telefon, DogumTarihi (datetime), IseGirisTarihi (datetime), YakaTipi (enum BeyazYaka/MaviYaka), Lokasyon (enum Izmir/Manisa), Aktif (boolean, default true) | Calisan_Birim → Birim, Calisan_Pozisyon → Pozisyon, Calisan_Yonetici → Calisan, Calisan_Account → Administration.Account |
| IK_Temel | CalisanHareketi | HareketTuru (enum IseGiris/Terfi/BirimDegisikligi/UnvanDegisikligi/UcretDegisikligi/Cikis), Tarih, EskiDeger, YeniDeger, Aciklama | CalisanHareketi_Calisan → Calisan |
| Izin | IzinTuru | Ad, YillikIzinMi (bool), UcretliMi (bool), BelgeGerekli (bool), IKOnayiGerekli (bool), MaksGun (integer) | – |
| Izin | IzinTalebi | Baslangic (datetime), Bitis (datetime), YarimGun (bool), GunSayisi (decimal), Aciklama, Durum (enum TalepDurumu), RetGerekcesi, TalepTarihi | IzinTalebi_Calisan → Calisan, IzinTalebi_IzinTuru → IzinTuru, IzinTalebi_Onaylayan → Calisan |
| Izin | IzinBakiyesi | Yil (integer), HakEdilen (decimal), Kullanilan (decimal), Devreden (decimal) | IzinBakiyesi_Calisan → Calisan |
| Izin | ResmiTatil | Tarih (datetime), Ad, YarimGun (bool) | – |
| Bordro | Bordro (generalization System.FileDocument) | Yil (integer), Ay (integer), YuklenmeTarihi | Bordro_Calisan → Calisan |
| Belge | BelgeTalebi | BelgeTuru (enum CalismaBelgesi/MaasYazisi/SGKDokumu/Diger), Aciklama, Durum (enum BelgeTalepDurumu Bekliyor/Hazirlandi/TeslimEdildi/Reddedildi), TalepTarihi, TeslimTarihi | BelgeTalebi_Calisan → Calisan |
| Belge | OzlukBelgesi (generalization System.FileDocument) | BelgeTuru (enum OzlukBelgeTuru), OzelNitelikli (bool), GecerlilikTarihi | OzlukBelgesi_Calisan → Calisan |
| Belge | BilgiDegisiklikTalebi | Alan (enum DegisiklikAlani Adres/Telefon/Banka/AcilDurumKisisi), EskiDeger, YeniDeger, Durum (enum TalepDurumu) | BilgiDegisiklikTalebi_Calisan → Calisan |
| Icerik | Duyuru | Baslik, Icerik (unlimited), YayinTarihi, BitisTarihi, Kategori (enum Duyuru/Politika/SSS/Form), ZorunluOkuma (bool) | Duyuru_Birim (reference set) → IK_Temel.Birim |
| Icerik | OkumaKaydi | OkunmaTarihi | OkumaKaydi_Calisan → Calisan, OkumaKaydi_Duyuru → Duyuru |
| Ortak | DenetimKaydi | Islem, Nesne, NesneId, Tarih, KullaniciAdi | – |

TalepDurumu enum: Taslak, Bekliyor, YoneticiOnayladi, Onaylandi, Reddedildi, IptalEdildi

## İş kuralları (microflow'larla uygulanır)
- Yıllık izin: 1 yıl dolmadan hak yok; 1–5 yıl 14 gün, 5–15 yıl 20 gün, 15+ yıl 26 gün; 18 yaş altı ve 50 yaş üstü en az 20 gün.
- Gün sayısı: hafta sonu ve ResmiTatil hariç; yarım gün 0,5.
- Onay: Yönetici onaylar/reddeder (ret gerekçesi zorunlu). IzinTuru.IKOnayiGerekli veya yıllık izin > 10 iş günü ise İK ikinci onayı.
- İK onayı gereken izin türleri: Ücretsiz izin, Raporlu izin.

## Demo veri (ASU_DemoVeri – yalnızca veri yoksa çalışsın)
9 birim, ~15 pozisyon, 25 örnek çalışan (bazıları yönetici; farklı kıdem ve yaşlar), izin türleri
(Yıllık, Mazeret, Raporlu, Ücretsiz, Evlilik, Doğum, Babalık, Ölüm), 2026 resmi tatilleri,
test kullanıcıları: calisan1 (Calisan), yonetici1 (Yonetici), ik1 (IK), parola 'Karacam-Test-2026' (projenin parola politikası: en az 12 karakter, rakam, büyük/küçük harf).

## Genişletilmiş kapsam
Temel kapsamda: zorunlu okuma + "Okudum, anladım" + okuma kaydı + İK okuma durumu sayfası; birime göre hedefli
duyuru (reference set); belge talebi akışı (çalışma belgesi dahil). Aşağıdaki özellikler bunun üzerine eklendi.
Teknik kararlar: marketplace modülü gerektiğinde önce değerlendirilir; PDF üretimi Apache 2.0 / MIT lisanslı bir Java
kütüphanesiyle (Apache PDFBox), AGPL (iText) kullanılmaz; e-posta bildirimi kapsam dışı.

### Ekip izin takvimi
- Aylık tablo: satırlarda kişiler, sütunlarda ayın günleri; ay ileri/geri/bu ay. Hafta sonu ve resmi tatil gri,
  onaylı izin renkli, yarım gün ayrı işaretli. Marketplace widget'ı yok (Mendix list view + tema SCSS).
- Kapsam: yönetici kendi ekibini (+ kendisi), İK birim seçerek herkesi, çalışan kendi birimindeki aktif çalışanları.
- Gizlilik: çalışan yalnızca "izinli" görür (izin türü ve onay bekleyen talepler görünmez); yönetici ve İK izin
  türünü ve onay bekleyenleri de görür. Entity erişim kuralları değişmez; takvim kalıcı olmayan nesnelerle,
  microflow'da kurulur.
- Takvimin altında o ayın izin listesi (kişi, tarih aralığı, gün; yönetici/İK için tür ve durum).

### Okudum onayı + hedefli duyurular
- Hedefleme: birime ek olarak lokasyon (İzmir/Manisa), yaka tipi ve pozisyon; boş olan ölçüt kısıt koymaz,
  dolu ölçütler VE ile birleşir. Erişim kuralı (XPath) ve hedef kitle hesabı birlikte güncellenir.
- Son okuma tarihi: zorunlu duyuruya son tarih; geçmişse çalışanın ana sayfasında kırmızı uyarı, İK okuma durumu
  sayfasında "geciken" filtresi (uygulama içi; e-posta yok).
- Güncellenince yeniden onay: zorunlu duyurunun metni değişince sürüm artar; eski sürümün okuma kaydı geçersiz sayılır,
  çalışan yeni sürümü tekrar onaylar. Okuma kaydı hangi sürümü onayladığını tutar.

### PDF izin formu + çalışma belgesi
- Apache PDFBox (Apache 2.0) Java bağımlılığı + Java action; şablon kodda (Türkçe karakterli gömülü yazı tipi).
- İzin formu: onaylanmış izin talebi için PDF (çalışan, tür, tarihler, gün, onaylayanlar); çalışan kendi talebinden,
  yönetici/İK yetkili oldukları taleplerden indirir.
- Çalışma belgesi: çalışma belgesi talebinde İK "Otomatik hazırla" ile çalışan bilgilerinden PDF üretir (elle yükleme
  seçeneği kalır); belge talebe bağlanır, denetim kaydı yazılır.

### İK raporları / Excel
- İK raporları (view entity / OQL ile, veritabanında toplanır): birim bazında izin kullanımı ve kalan bakiye,
  dönemsel izin dağılımı (tür bazında), duyuru okuma oranları, belge talebi süreleri.
- Excel dışa aktarma: Data Grid 2'nin dışa aktarma özelliğiyle (marketplace gerekmez).

### İzin belgesi (KVKK)
- Belge gerektiren izin türlerinde (IzinTuru.BelgeGerekli: raporlu, evlilik, doğum, babalık) belge eklenmeden talep
  gönderilemez.
- Belge sağlık verisi içerebilir: çalışan kendi belgesini, İK tüm belgeleri görür; yönetici belgeye erişemez (entity
  erişim kuralı), yalnızca kaç belge eklendiğini görür. Her İK indirmesi denetim kaydına yazılır.

### Yasal izinler
- Raporlu, ölüm, evlilik, doğum ve babalık izinleri yasal haktır, yöneticinin takdirine bağlı değildir
  (IzinTuru.YoneticiOnayiGerekmez). Talep yönetici onayını atlar, doğrudan İK onayına gider; yönetici talebi "Ekibimin
  İK onayındaki talepleri" listesinde görür ama onaylayamaz / reddedemez.
- Ölüm izni geçmiş tarihli girilebilir (olay ani olduğu için çalışan izni çoğu zaman sonradan girer).
- "Yönetici Onayladı" durumu "İK Onayında" olarak gösterilir (yönetici onayladıysa da, adım atlandıysa da talep İK'dadır).
