# Vaka çalışması: İK Portalı (Mendix 11)

🇬🇧 English: [CASE-STUDY.md](CASE-STUDY.md)

## Sorun

Orta ölçekli bir üretim şirketinde (180 çalışan, iki lokasyon, mavi ve beyaz yaka) izin, bordro, belge ve duyuru
süreçleri e-posta, kâğıt ve Excel üzerinden yürüyor. Sonuçlar tanıdık: kaybolan talepler, kimin neyi onayladığının
belirsizliği, "kim ne zaman izinli" sorusuna cevap bulmak için yapılan telefon trafiği, okunduğu kanıtlanamayan
politika duyuruları.

## Çözüm

Dört role hizmet eden tek bir web portalı:

- **Çalışan** talebini kendisi açar, durumunu izler, bordrosunu ve belgelerini indirir.
- **Yönetici** ekibinin taleplerini tek ekrandan onaylar veya gerekçeyle reddeder; ekip takvimini görür.
- **İK uzmanı** ikinci onayı verir, bordro yükler, belge hazırlar, duyuru yayınlar, raporları alır.
- **Sistem yöneticisi** kullanıcı ve ayarları yönetir.

![Ekip izin takvimi](ekran/11_ik_takvim.png)

## Tasarım kararları ve gerekçeleri

| Karar | Neden |
|---|---|
| **Yetki sunucuda, XPath entity erişim kurallarıyla** | Mendix 11 istemcisinde bir sayfanın veri isteği yetkisiz oturumla tekrar gönderildiğinde sunucu 200 dönebiliyor. Koruyan şey sayfa erişimi değil entity erişim kuralları; bu, tarayıcıda istek tekrarlanarak doğrulandı. Arayüzde gizlemek yeterli değil. |
| **Yönetici ekibin bordrosunu göremez** | İş kuralı bu. `revoke read (...)` ile alanlar runtime yanıtında hiç gönderilmiyor (yanıt incelenerek doğrulandı). |
| **İzin belgesi ayrı entity, yönetici göremez** | Sağlık raporu KVKK'da özel nitelikli kişisel veri. Belge ayrı bir `FileDocument` entity'si olduğu için kendi erişim kuralı var: yalnızca talep sahibi ve İK; yönetici rolüne hiçbir hak verilmedi; yönetici yalnızca kaç belge eklendiğini görür. Belge gerektiren türlerde belgesiz talep gönderilemez; her indirme denetim kaydına yazılır. Tarayıcıda doğrulandı: yöneticiye giden sunucu yanıtlarında dosya yok. |
| **Yasal izinler yöneticiyi atlar** | Raporlu, ölüm, evlilik, doğum ve babalık izni İş Kanunu'ndaki haklardır, yöneticinin takdirine bağlı değildir: doktor raporunu reddedebilen bir yönetici gerçeği yansıtmayan bir kayıt bırakır. İzin türündeki bir ayar (`YoneticiOnayiGerekmez`) bu talepleri doğrudan belgeyi kontrol eden İK'ya gönderir; yönetici onları ayrı bir listede görür, Onayla / Reddet butonu yoktur. Raporlu izin akışı test edilirken bulundu: yönetici, göremediği belgeye dayanan bir talebi reddedebiliyordu. |
| **Hedefli duyuru: hedef kitle kaydederken hesaplanır** | XPath iki niteliği karşılaştıramıyor ve duyurudan oturumdaki çalışana yol yok; lokasyon / yaka tipi koşulu erişim kuralına yazılamıyor. Çözüm: hedef kitle kayıt anında `Duyuru_Hedef` listesine yazılır, kural bu listeye bakar. |
| **Raporlar view entity ile** | Toplama veritabanında yapılır, microflow'da liste çekip saymak yok. OQL'de sol birleşimde alt kayıt süzülemediği ve gruplanan ifade aynı sorguda toplanamadığı için iki katmanlı görünüm (satır düzeyi → toplam) kullanıldı. |
| **Takvim kalıcı olmayan nesnelerle** | Entity erişim kurallarına dokunmadan, çalışanın yalnızca "izinli" görmesi, yönetici ve İK'nın tür ve durumu görmesi sunucuda hesaplanır. Rol ve kapsam her çağrıda sunucuda yeniden belirlenir; istemciden gelen alana güvenilmez. |
| **PDF için Apache PDFBox** | Lisans (Apache 2.0): AGPL lisanslı alternatifler bir kurum içi ürün için risk. Türkçe karakter için gömülü yazı tipi. |
| **Model script olarak (MDL)** | Her değişiklik gözden geçirilebilir, yeniden çalıştırılabilir ve sürüm kontrolünde. İkinci çalıştırmada hiçbir şey yazmayan (idempotent) script'ler. |

## Kalite

- **89 otomatik microflow testi** (gün hesabı, yıllık izin hakkı, bakiye, çakışma, onay akışı, bordro dağıtımı,
  duyuru sürümleme, raporlar), hepsi geçiyor.
- **Tarayıcı uçtan uca senaryoları** (Playwright): her rol için akışlar, yetkisiz erişimde 403, Excel dışa aktarma,
  mobil görünüm.
- **Kapılar:** sözdizimi → mxbuild (0 hata) → lint (0 hata, 0 uyarı) → test.

## Ölçüler

| | |
|---|---|
| Özel modül | 6 |
| Entity | 38 |
| Microflow | 208 |
| Sayfa | 52 |
| Otomatik test | 89 |
| Rol | 4 |

## Sınırlar

Bordro motoru, SGK ve e-imza entegrasyonu yok; bildirimler uygulama içinde (e-posta bilinçli olarak dışarıda);
bulut dağıtımı henüz yapılandırılmadı. Bunlar bir sonraki aşamanın kapsamı (bkz. README).
