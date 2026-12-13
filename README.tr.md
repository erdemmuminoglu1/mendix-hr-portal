# İK Portalı — Çalışan Self Servis ve İK Yönetimi (Mendix 11)

Kurgusal şirket **Karaçam Endüstri A.Ş.** (alüminyum profil üretimi, İzmir merkez + Manisa fabrika) için geliştirilmiş,
rol bazlı bir **İK portalı**. Çalışanlar izin, bordro, belge ve bilgi değişikliği taleplerini kendileri yönetir;
yöneticiler ekiplerinin izinlerini onaylar; İK uzmanları tüm süreci tek yerden yürütür ve raporlar.

> Mendix 11.15 · Türkçe arayüz · 6 özel modül · 38 entity · 209 microflow · 52 sayfa · 89 otomatik microflow testi
>
> 📄 **[Vaka çalışması: sorun, tasarım kararları ve gerekçeleri](docs/VAKA-CALISMASI.md)** · 🇬🇧 [English README](README.md)

![İK ana sayfa](docs/ekran/08_ik_anasayfa.png)

## Öne çıkan özellikler

| Alan | Neler var |
|---|---|
| **İzin yönetimi** | Talep → yönetici onayı → (gerekirse) İK ikinci onayı akışı; **yasal izinler (raporlu, ölüm, evlilik, doğum, babalık) yöneticinin takdirine bağlı değil, doğrudan İK onayına gider**; ret gerekçesi zorunlu; bakiye ve çakışma denetimi; hafta sonu / resmi tatil / yarım gün hesabı; kıdeme ve yaşa göre yasal yıllık izin hakkı; raporlu, evlilik, doğum ve babalık izninde **belge zorunlu** (belgesiz talep gönderilemez) |
| **Ekip izin takvimi** | Aylık ısı haritası: kişi × gün. Onaylı, yarım gün, onay bekleyen, hafta sonu, resmi tatil ayrı renk. Çalışan yalnızca "izinli" görür; izin türünü yalnızca yönetici ve İK görür |
| **Bordro** | İK toplu ZIP yükler, dosyalar sicil numarasına göre çalışanlara dağıtılır; hatalı dosyalar yükleme sonucunda raporlanır; çalışan yalnızca kendi bordrosunu indirir |
| **Belge talepleri** | Çalışma belgesi, maaş yazısı, SGK dökümü. İK belgeyi yükler **ya da çalışma belgesini otomatik PDF üretir** (Apache PDFBox, Türkçe karakterli gömülü yazı tipi) |
| **Duyurular** | Birim, lokasyon, yaka tipi ve pozisyona göre hedefli duyuru; zorunlu okuma, son okuma tarihi, **metin değişince yeniden onay (sürümleme)** |
| **İK raporları** | Birim bazlı izin kullanımı, izin türü dağılımı, duyuru okuma oranları, belge talebi süreleri — veritabanında toplanan **view entity**'ler, **Excel'e aktarma** |
| **Güvenlik ve denetim** | 4 rol, XPath entity erişim kuralları, alan düzeyinde yetki, denetim kaydı |
| **PDF izin formu** | Onaylı izin talebi için indirilebilir PDF form |

**Aynı raporlu izin talebi, iki rol:** raporlu izin yasal bir hak olduğu için talep yöneticiyi atlayıp doğrudan İK'ya
gider. Yönetici talebi görür ama onaylayamaz, reddedemez ve sağlık raporunu göremez (KVKK: özel nitelikli veri), yalnızca
rapor eklendiğini görür; İK raporu görür ve indirir, her indirme denetim kaydına yazılır.

![Yönetici sağlık raporunu göremez, İK görür](docs/ekran/izin_belge.gif)

## Ekran görüntüleri

| Çalışan: ana sayfa | Ekip izin takvimi (İK) |
|---|---|
| ![](docs/ekran/01_calisan_anasayfa.png) | ![](docs/ekran/11_ik_takvim.png) |

| Yönetici: onay bekleyenler | İK raporu: birim bazlı izin |
|---|---|
| ![](docs/ekran/06_yonetici_onay_bekleyenler.png) | ![](docs/ekran/14_rapor_birim_izin.png) |

| Çalışan: izinlerim | İK: duyuru yönetimi |
|---|---|
| ![](docs/ekran/02_calisan_izinlerim.png) | ![](docs/ekran/12_ik_duyuru_yonetimi.png) |

Mobil uyumlu (390 px): [ana sayfa](docs/ekran/m1_mobil_anasayfa.png) · [izinlerim](docs/ekran/m2_mobil_izinlerim.png) · [onay](docs/ekran/m3_mobil_onay.png).
Tüm ekranlar: [`docs/ekran/`](docs/ekran/).

## Roller ve yetki modeli

| Rol | Ne görür / yapar |
|---|---|
| **Çalışan** | Yalnızca kendi kaydı, izinleri, bordrosu, belgeleri; duyuruları okur ve onaylar |
| **Yönetici** | Çalışan haklarına ek olarak ekibinin izin talepleri ve hareketleri; onaylar / reddeder. **Ekibin bordrosunu, özlük belgelerini ve izin belgelerini (ör. sağlık raporu) göremez** |
| **İK uzmanı** | Tüm kayıtlar, duyuru yayınlama, bordro yükleme, belge hazırlama, raporlar |
| **Sistem yöneticisi** | Kullanıcı ve ayarlar |

Erişim kuralları entity düzeyinde **XPath** ile tanımlıdır; "kendi kaydı" `Calisan_Account = [%CurrentUser%]`,
"ekibim" ise `Calisan_Yonetici/Calisan_Account = [%CurrentUser%]` üzerinden çözülür. Arayüzdeki gizleme yalnızca
kolaylıktır; yetki sunucuda uygulanır (`İK` olmayan kullanıcı rapor sayfalarına doğrudan gitse 403 alır —
tarayıcı testiyle doğrulandı).

## Mimari ve teknik kararlar

- **6 özel modül:** `IK_Temel` (çalışan, birim, pozisyon, görev tanımı), `Izin`, `Bordro`, `Belge`, `Icerik`, `Ortak`
  (denetim, demo veri, başlangıç). Ortak çalışan verisi `IK_Temel`'de tutulur; diğer modüller ona bağlanır.
- **Toplamalar view entity ile:** İK raporları (OQL) veritabanında hesaplanır; microflow içinde liste çekip saymak yok.
  OQL kısıtları nedeniyle iki katmanlı görünüm kullanıldı (satır düzeyinde görünüm → onun toplamı).
- **Kalıcı olmayan nesnelerle takvim:** İzin takvimi entity erişim kurallarına dokunmadan, microflow'da kurulan
  kalıcı olmayan nesnelerle çizilir; gizlilik kuralları (çalışan izin türünü görmez) bu katmanda uygulanır.
- **Sunucu tarafı iş kuralları microflow'larda:** gün sayısı, bakiye, çakışma, ikinci onay gereksinimi, yıllık izin
  hakkı hesabı ayrı alt microflow'lardır ve tek tek test edilir (`SUB_Izin_GunHesapla`, `SUB_Izin_HakEdilen`, ...).
- **Java action:** PDF üretimi için Apache PDFBox (Apache 2.0). AGPL lisanslı kütüphaneler bilinçli olarak dışarıda.
- **Denetim izi:** bordro/izin/belge işlemleri `DenetimKaydi`'na yazılır (izin belgesinin her indirilişi dahil); ayrı sayfadan İK izler.
- **Hata ve sınır durumları:** ZIP'te eşleşmeyen dosya, ters tarih, geçmiş tarihli talep, bakiyeyi aşan izin,
  aynı dönemde çakışan talep, yeniden onay gerektiren duyuru güncellemesi gibi durumlar testlerle kapsanır.

## Kalite kapıları

Projede her değişiklik aynı sırayla şu kapılardan geçer:

| Kapı | Sonuç |
|---|---|
| Sözdizimi ve referans denetimi | temiz |
| `mxbuild` (docker check) | **0 hata** |
| Microflow testleri (`mxcli test`) | **89/89** geçiyor |
| Tarayıcı uçtan uca senaryoları (Playwright, `e2e/`) | İK raporları 20/20, izin, bordro, belge, duyuru, takvim, PDF |
| Lint (`mxcli lint`) | 0 hata, 0 uyarı (27 bilgi notu: bilinçli satır bazlı erişim) |
| İdempotans | script'ler ikinci çalıştırmada hiçbir şey yazmaz |

## Çalıştırma

Gereksinimler: Windows/Linux, [mxcli](https://github.com/mendixlabs/mxcli/releases) (proje köküne `mxcli` / `mxcli.exe` olarak indirilir), Mendix runtime (mxbuild otomatik kurulur), Python 3 (yalnızca uçtan uca testler için).

```bash
# 1) Uygulamayı yerelde başlat (yerleşik HSQLDB; ayrı veritabanı gerekmez)
./mxcli run --local --db-type hsqldb --detach -p IKPortal.mpr
./mxcli run wait -p IKPortal.mpr            # http://localhost:8080

# 2) Sunum için gerçekçi etkinlik verisiyle (izin talepleri, duyurular, belge talepleri):
./mxcli run --local --db-type hsqldb --constant Ortak.VitrinVeriYukle=true --detach -p IKPortal.mpr
```

Demo hesapları (parola hepsi için: `Karacam-Test-2026`):

| Kullanıcı | Rol | Dene |
|---|---|---|
| `calisan1` | Çalışan | İzin talebi aç, takvime ve duyurulara bak |
| `yonetici1` | Yönetici | Ekibin bekleyen izinlerini onayla / reddet |
| `ik1` | İK uzmanı | Bordro yükle, belge hazırla, raporlar, Excel'e aktar |

Testler: `./mxcli test tests/ -p IKPortal.mpr --local` · Tarayıcı senaryoları: [`e2e/README.md`](e2e/README.md).

## Geliştirme yöntemi

Uygulamayı yapay zekâ destekli bir iş akışıyla geliştirdim; yapay zekâ aracı olarak Claude Code'dan destek aldım.
Gereksinimleri, kapsamı, KVKK'ya göre kimin hangi veriyi görebileceğini ve kabul ölçütlerini ben belirledim
([`docs/GEREKSINIMLER.md`](docs/GEREKSINIMLER.md)). Kodun büyük bölümü bu yönlendirmeyle üretildi; her adımı gözden
geçirip otomatik testler ve tarayıcı senaryolarıyla doğruladım. İzin belgesi entity'sini, ilişkisini ve erişim
kurallarını (yönetici erişemez) Studio Pro'da kendim kurdum.

Model, **mxcli / MDL (Mendix Definition Language)** script'leri olarak sürüm kontrolündedir (`mdlsource/00..25_*.mdl`);
her script yeniden çalıştırılabilir (idempotent) ve proje Studio Pro ile açılıp düzenlenebilir.

## Dosya haritası

| Yol | İçerik |
|---|---|
| `mdlsource/` | Model script'leri (veri modeli, güvenlik, microflow'lar, sayfalar, raporlar) |
| `tests/` | Microflow testleri (89) |
| `e2e/` | Playwright tarayıcı senaryoları ve ekran görüntüleri |
| `docs/` | Ekran görüntüleri, vaka çalışması, gereksinimler |
| `docs/GEREKSINIMLER.md` | Gereksinimler: roller, veri modeli, kapsam |

## Bilinen sınırlar

- Gerçek bir İK sistemi (bordro motoru, SGK, e-imza) ile entegrasyon yok; bordro dosyaları İK tarafından yüklenir.
- E-posta/SMS bildirimi bilinçli olarak yok; bildirimler uygulama içinde.
- Duyuru raporundaki "okuma oranı" sütunu Excel dışa aktarmasında yer almaz.
- Canlı ortam (bulut dağıtımı) bu depoda yapılandırılmadı; deneme lisansı yerel çalışmayı sınırlar.

### Üretime geçmek için

Bu proje bir portföy çalışmasıdır. Gerçek bir şirkette kullanılmadan önce gerekenler:

| Alan | Gereken |
|---|---|
| KVKK ve mevzuat | Aydınlatma metni, açık rıza gereken durumlar, saklama ve imha süreleri; izin hesaplarının hukuk / İK tarafından doğrulanması |
| Kimlik doğrulama | Şirket hesabıyla tek oturum (SSO: Entra ID / SAML / OIDC); kullanıcıların İK sisteminden otomatik oluşturulması |
| Bildirimler | Onay bekleyen talep, onay / ret ve zorunlu duyuru için e-posta veya Teams bildirimi |
| Zamanlanmış işler | Yıl sonu izin devri, bakiye yenileme, son okuma tarihi hatırlatmaları |
| Entegrasyonlar | Bordro sistemi, SGK, e-imza; mavi yaka çalışanlar için kiosk veya mobil erişim |
| Operasyon | Test / kabul / canlı ortam ayrımı, yedekleme, izleme, sızma testi |
| Demo veri | Demo veri ve şifresi README'de yazan demo hesaplar kapatılmalı (`ASU_DemoVeri`, `Ortak.VitrinVeriYukle`) |
| Maliyet | Kullanıcı sayısına göre Mendix lisansı ve barındırma |

## Lisans

[MIT](LICENSE). Üçüncü taraf bileşenler kendi lisanslarına tabidir.
