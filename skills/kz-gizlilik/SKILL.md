---
name: kz-gizlilik
description: Hassas veri taşıyan bir projede herhangi bir içerik dışarı çıkmadan önce devreye gir — dış model/API çağrısı, log, rapor, günlük girdisi, commit, capture veya paylaşılan dosya; ayrıca "bunu paylaşmak güvenli mi", "maskeleme yeterli mi", "pre-commit kapısı kur" türü işlerde.
---

# kz-gizlilik — Fail-closed hassas veri kapısı

## Layer 0 ilkesi

Hassas veri dış araca, loga, rapora, günlüğe veya sürüm kontrolüne **asla**
sızmaz. Şüphede kalınca dur — fail-open değil, **fail-closed**.

Bu, diğer tüm kalite hedeflerinin üstündedir. Bir tur test kapısını geçemeden
kapanabilir; hassas veri sızıntısı ise geri alınamaz. Özellikle
`kz-journal` zinciri ve commit geçmişi geriye dönük düzenlenemez: oraya bir kez
düşen veri, kalıcıdır.

Kapı kodun sonuna değil, **çıkışın önüne** konur: içerik üretildikten sonra
temizlenmez, dışarı çıkmadan önce süzülür. Arayüz katmanı güvenlik sınırı
değildir; nihai kapı çekirdek koddadır.

## İki katman

### Katman A — deterministik regex zemini

Biçimi belirli olan her şey burada yakalanır ve **tutarlı token**'a maskelenir:
kimlik numarası, banka hesap numarası, telefon, e-posta, plaka, kayıt kimliği
(yıl/sıra biçimli referanslar), bilinen anahtar önekleri, uzun base64 blokları,
özel anahtar başlıkları.

İki teknik zorunluluk:

- **Sağlama doğrulaması** — biçimsel eşleşme yetmez. Kontrol basamağı olan
  kimlik/hesap numaralarında checksum doğrulanır; aksi halde her rastgele
  rakam dizisi yanlış-pozitif üretir ve kapı gürültüden kapanmaz hale gelir.
- **Aksan katlama (ASCII fold)** — kullanıcılar aksansız yazar. Tarama, 1:1
  uzunluk koruyan bir katlama üzerinden çalışmalıdır ki aksanlı ve aksansız
  yazımların ikisi de yakalansın, span konumları da orijinal metinle hizalı kalsın.

Katman A ayrıca **biçimi belirsiz** olanları (kişi adı, kurum adı) maskelemez,
yalnız **işaretler** — rol sözcüğü + ad kalıbı, kurum eki kalıbı gibi
deterministik göstergelerle.

### Katman B — eşleme tabanlı maskeleme

Katman A'nın işaretlediği belirsiz span'lar burada gerçek bir token'a eşlenir.
Eşleme **yereldir ve geri çevrilebilirdir**: token→gerçek değer haritası asla
dışarı çıkmaz, dönen cevap yerelde de-anonimleştirilir.

En güvenli ilk Katman B, olasılıksal bir model değil, **yerel bilinen-değerler
sözlüğüdür** (projenin kendi veritabanındaki taraf/kurum adları). Genel amaçlı
NER ayrı ve ağır bir kavşaktır; kapının çalışması ona bağlanmaz.

### Fail-closed kapı

**Eşlenemeyen hassas span kaldıysa dış çağrı BLOKLANIR.** İnsan onayına düşer.

Tetik determinizmdir: Katman A'nın hassas-şekilli işaretlediği ve
eşlenemeyen span. Bir modelin olasılıksal güveni tetik değildir — anti-halüsinasyon
ilkesinin tarayıcıya uygulanışı budur.

Katman B verilmezse daha ÇOK blok üretilir, daha az değil. Kapının varsayılan
davranışı her zaman kısıtlayıcı yöndedir.

## Zorunlu çağrı sırası

Dış model/API'ye giden tek yol tek bir geçit fonksiyonu olmalıdır. Sıra:

1. Yetki kontrolü
2. Tarama (Katman A + Katman B)
3. **Kapı**: eşlenemeyen hassas span varsa BLOK
4. Bütçe/kota kapısı
5. Yönlendirme
6. Sağlayıcı çağrısı — yalnız maskelenmiş metin gider
7. De-anonimleştirme — eşleme yerelde kalır
8. Denetim kaydı — ham istem/eşleme yazılmaz, hash/referans yazılır

Bu sırayı atlayan yeni kod, güvenlik açığı sayılır. Yeni bir dış çağrı yolu
açılıyorsa geçitten geçmediği an bulgu üretilmelidir.

## Raporlama kuralı

Bulgu raporunda **ham değer hiçbir zaman yazdırılmaz**. Yalnız:

```
<dosya>:<satır>  kural=<kural-adı>  uzunluk=<n>
```

İlk-N-karakter önizlemesi YOKTUR — düşük entropili değerlerde sabit bir önizleme
veya hash brute-force edilebilir. Sidecar kayıtlarındaki satır hash'i de tek
yönlüdür; ham satır hiçbir yerde yazdırılmaz.

Aynı kural denetim kayıtları için de geçerlidir: ham istem yazılmaz, eşleme
değerleri düz yazılmaz, hata zarfları hassas veri taşımaz.

## Kapsam — yalnız üretim kodu değil

Sızıntı en sık üretim kodunun dışında olur. Tarama şunların **hepsini** kapsar:

- üretim kodu
- **testler ve fixture'lar** (en sık kaynak: "gerçekçi olsun diye" konan gerçek değer)
- raporlar, tasarım belgeleri, envanterler
- **commit mesajları**
- **yorum satırları ve docstring'ler**
- yapılandırma, capture/kanıt dosyaları, örnek çıktılar
- `kz-journal` girdileri

Ayrıca **fail-closed dosya kontrolü**: okunamayan (ikili / geçersiz kodlama)
dosyalar ve hassas-dosya-adı desenlerine uyan yollar sessizce atlanmaz — ayrı
birer ihlal kaydı üretir. "Tarayamadım" ile "temiz" aynı şey değildir.

## Waiver — gerekçeli, satır-hash'ine bağlı

Körü körüne suppress yoktur. Muafiyet yalnız iki pozitif yoldan mümkündür:

**1. Satır-içi waiver** (yorum yazılabilen tüm formatlarda):

```
gizlilik-allow:<kural-adı>:<kısa-gerekçe>
```

Kural adı boş, gerekçe boş veya biçim eşleşmiyorsa waiver **hiçbir şeyi muaf
tutmaz** (fail-closed). Çıplak `gizlilik-allow` geçersizdir.

**2. Sidecar waiver** (yorum yazılamayan veri formatları için, ör. `.json`):

```json
{"dosya":"<yol>","satir":<n>,"kural":"<kural-adı>",
 "gerekce":"<boş olamaz>","satir_sha256":"<hash>"}
```

Kritik nokta: waiver **satırın hash'ine bağlıdır**. Satır değişirse waiver
kendiliğinden geçersizleşir. Bu, "bir kez muaf tutulan sonsuza dek muaf" tuzağını
kapatır.

Yorum yazılabilen bir formatta sidecar kaydı bulunması, waiver'ın kendi
geçerliliğinden bağımsız **ayrı bir ihlaldir** — o formatlarda tek mekanizma
satır-içi gramerdir. Aksi halde muafiyetler görünmez bir dosyada birikir.

Yakınlık/pencere muafiyeti ("yanında KURGU yazıyor") kullanılmaz. Gerçek görünümlü
bir değer, etiketli olsa bile bulgu üretir — etiketin kendisi de yanlış olabilir.

## Kullanım

Referans tarayıcı: `scripts/hassas_tarama.py`.

```
hassas_tarama.py --staged             # commit'e GİRECEK içeriğin tamamı
hassas_tarama.py --changed            # değişen + izlenmeyen dosyaların güncel hali
hassas_tarama.py --paths <yol> ...    # verilen dosya/DİZİN yolları (VCS'ten bağımsız)
hassas_tarama.py --range <A>..<B>     # aralıktaki eklenen satırlar
```

Çıkış kodu taksonomisi:

- `0` temiz
- `1` ihlal bulundu
- `2` altyapı hatası (VCS yok, spec okunamadı) — **bu asla "temiz" sayılmaz**

Üç tasarım kararı ve gerekçeleri:

- **`--staged` çalışma ağacını değil INDEX'i okur** ve diff'i değil **tam içeriği**
  tarar. Yalnız eklenen satırlar taranırsa, bir kez commit'lenmiş ihlal bir daha
  hiçbir taramaya girmez. Tam içerik taramasıyla eski ihlal, o dosyaya her
  dokunulduğunda yeniden görünür.
- **`--paths` sürüm kontrolünden bağımsızdır**: yoksayılan (`.gitignore`'lu)
  dizinleri de tarar. Varsayılan modlar yapısal olarak yoksayılan yolları göremez;
  bu bilinçli bir performans kararıdır, ama "görünmüyor" ile "yok" karıştırılmamalıdır.
- Kural seti bir **spec dosyasından** okunur, koda gömülmez. Yeni desen tek yerde
  eklenir; tarayıcı, pre-commit kapısı ve günlük yazıcısı aynı kaynağı kullanır.

## Pre-commit kapısı

`--staged` modu pre-commit hook'una bağlanır; ihlalde commit engellenir.

İki bağımsız kural kümesi kullanmak savunma derinliğidir: hazır sır tarayıcıları
API anahtarı/token bulur ama **alan-özgü hassas veriyi** (kayıt kimlikleri, kurum
adları, kişi adları) yakalamaz. Geçmiş sızıntı-adayları tipik olarak ikinci
sınıftandır. Bu yüzden projenin kendi kural seti asıl kapıdır; hazır tarayıcı ek
katmandır.

Pre-commit kapısına ek olarak tarama, projenin toplu doğrulama betiğinde de bir
adım olarak kalmalıdır — hook atlanabilir, doğrulama adımı raporlanır.

## Anti-desenler

| Anti-desen | Neden yanlış |
|---|---|
| Sızıntıyı sonradan temizlemek | Günlük ve commit geçmişi geriye dönük düzenlenemez |
| "Test verisi, sorun olmaz" | Fixture'lar en sık sızıntı kaynağıdır; kapsam dışı bırakılmaz |
| Bulgu raporuna ilk N karakteri koymak | Düşük entropili değer brute-force edilir |
| Çıplak suppress / dosya-geneli muafiyet | Muafiyet gerekçeli ve satır-hash'ine bağlı olmalı |
| Tarayamadığı dosyayı atlamak | "Tarayamadım" ≠ "temiz"; ayrı ihlal üretmeli |
| Kapıyı arayüz katmanına koymak | Arayüz güvenlik sınırı değildir; kapı çekirdekte |
| Geçidi atlayan ikinci bir dış çağrı yolu | Tek geçit ilkesi bozulur; sıra garantisi biter |
| Belirsizlikte devam etmek | İlke fail-closed'dır; şüphede dur |

## İlgili parçalar

- `kz-journal` — her günlük girdisi yazılmadan önce bu kapıdan geçer.
- `kz-artefakt` — rapor ve envanterler de taranır; rapor `dosya:satır` referansı
  taşır, ham değer taşımaz.
- `kz-denetim` — denetim raporu da aynı kurala tabidir.
- `kz-devir` — devir belgesi hassas veri değil, yalnız yapısal/durum bilgisi taşır.
