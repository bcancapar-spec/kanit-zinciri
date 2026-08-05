---
name: kz-denetim
description: Bir faz kapanırken, bir mimari karar verilmeden veya bir rapor/yol haritası teslim edilmeden önce devreye gir — verilen özetteki her iddiayı bu oturumda gerçek dosya okuması, grep ve komutla yeniden ölçüp iddia→ölçüm→hüküm tablosu üret.
---

# kz-denetim — Bağımsız doğrulama turu

## Ne zaman

- Bir faz PASS/PARTIAL ilan edilmeden önce.
- Bir mimari karar (yeni bağımlılık, yeni yüzey, kapsam genişlemesi) alınmadan önce.
- Bir rapor, envanter veya yol haritası teslim edilmeden önce.
- Bir dış kaynaktan (başka bir ürün, başka bir ajan, eski bir belge) alınan
  bulgular karar girdisi olarak kullanılacağı zaman.

Denetim, işi yavaşlatan bir tören değildir. Denetlenen turlarda tipik olarak
iddiaların bir kısmı çürür ve **yol haritasından zararlı maddeler çıkar** — yani
denetim, yapılmayacak işi bulduğu için net hızlandırıcıdır.

## ALTIN KURAL

**Hiçbir bulguyu sana verilen özetten kopyalayarak kabul etme.**

Her iddia, bu oturumda gerçek dosya okuması / grep / komut çalıştırması ile
YENİDEN ÖLÇÜLÜR. Kaynak belge doğru bile olsa yeniden ölçülür: belge kodun
gerisinde kalır, sayılar drift eder, "şu dosyada şu var" iddiası refactor'dan
sonra sessizce yanlışlanır.

Yeniden ölçmenin maliyeti düşüktür; yanlış bir sayıya dayanarak alınan mimari
kararın maliyeti yüksektir.

Bir iddia ölçülemiyorsa (dış koşul, canlı erişim, kurulu olmayan bağımlılık)
hüküm "doğru" değil, **ölçülemedi**dir ve raporun sınırlar bölümüne yazılır.

## Çıktı formatı: iddia → ölçüm → hüküm

Denetim raporunun omurgası tek bir tablodur:

| Kaynak iddiası | Bu oturumun ölçümü | Hüküm |
|---|---|---|
| `<iddia birebir alıntı>` | `<çalıştırılan komut / okunan dosya:satır>` → `<sonuç>` | ✅ DOĞRU |
| `<iddia>` | `<ölçüm>` | ⚠️ DÜZELTME: `<doğrusu>` |
| `<iddia>` | `<ölçüm>` | ⚠️ ABARTILI: `<gerçek kapsam>` |
| `<iddia>` | `<ölçüm>` | ⚠️ EKSİK: `<bulunan fazlası>` |
| `<iddia>` | ölçülemedi — `<neden>` | ⛔ ÖLÇÜLEMEDİ |

Hüküm sözlüğü:

| Hüküm | Anlamı |
|---|---|
| **DOĞRU** | Ölçüm iddiayı birebir doğruladı |
| **DÜZELTME** | İddia yanlış; doğrusu ölçüldü ve yazıldı |
| **ABARTILI** | İddia doğru yönde ama kapsamı/şiddeti şişirilmiş |
| **EKSİK** | İddia doğru ama tabloyu tamamlamıyor; ölçüm daha fazlasını buldu |
| **YANLIŞ ÇERÇEVE** | Veriler doğru, karşılaştırma yanlış katmanlar arasında yapılmış |
| **GERİ ÇEKİLDİ** | İddia çürüdü; kaynak belgede iptal edilmeli |
| **ÖLÇÜLEMEDİ** | Bu oturumda doğrulanamadı; sınırlar bölümüne taşındı |

Ölçüm hücresi **nasıl ölçüldüğünü** göstermelidir: komut + sonuç, veya
`dosya:satır` + orada ne yazdığı. "Kontrol ettim, doğru" bir ölçüm değildir.

En değerli hükümler DOĞRU olanlar değil, **ABARTILI / EKSİK / YANLIŞ ÇERÇEVE**
olanlardır. Bunlar tamamen yanlış olmayan, o yüzden kimsenin sorgulamadığı ve
yanlış kararlara yol açan iddialardır.

## Denetim salt görüştür

Denetim turu **üretim kodu değiştirmez**. Hiçbir binary çalıştırmaz, hiçbir dış
sisteme yazmaz, hiçbir kalıcı durumu bozmaz.

Gerekçe: denetim, işi yapanın yaptığını doğrulamak içindir. Denetleyen aynı turda
düzeltme de yaparsa, düzeltmesini denetleyen kimse kalmaz ve iki rol tek elde
birleşir. Öneriler ayrı bir uygulama turunda, kendi `ACTION_INTENT`'iyle
(bkz. `kz-journal`) hayata geçer.

Bu kural raporun başında açıkça yazılır — okuyucu, belgenin ne olduğunu ilk
paragrafta bilmelidir.

## Denetim raporu değiştirmelidir

Denetimin çıktısı bir dosya değil, bir **değişikliktir**. Denetlenen belge
güncellenmeden denetim tamamlanmış sayılmaz:

- Çürütülen iddia **geri çekilir ve izi bırakılır** — silinmez. İlgili bölüm
  "⚠️ BU BÖLÜM GERİ ÇEKİLDİ" başlığıyla kalır, altında neyin neden çürüdüğü
  yazar. Silinen bir iddia, altı ay sonra aynı yanlışın yeniden keşfedilmesine
  yol açar; geri çekilmiş bir iddia ise ikinci kez önerildiğinde hemen tanınır.
- Denetlenen belgenin başına bir **denetim şeridi** eklenir: kaç iddia ölçüldü,
  kaçı doğru, kaçı düzeltildi, denetimin raporu değiştiren sonuçları maddeler
  halinde, görüş belgesine bağlantı.
- Yol haritasından çıkan maddeler, listeden silinmez; "çıkarıldı — gerekçe"
  notuyla işaretlenir.
- Hüküm değişimi `kz-journal`'a bir `DECISION` girdisi olarak düşer.

## Bağımsızlık

**Denetleyen, denetlenen işi yapmamış olmalıdır.** Ayrı oturum, ayrı ajan,
tercihen ayrı model. Aynı oturumda "şimdi de kendimi denetleyeyim" demek
denetim değil, aynı önyargının ikinci turudur.

Denetleyene verilecek girdi: denetlenecek belgenin yolu + kod tabanına erişim.
Verilmeyecek girdi: "şunlar zaten doğrulandı" listesi. Bu liste, denetimin tam
olarak kırmaya çalıştığı şeydir.

Denetleyen ayrıca **kendi bulduğu yeni bulguları** ayrı bir bölümde raporlar —
kendisinden istenmese bile. Kaynak belgenin sormadığı soruların cevabı, denetimin
en yüksek katma değerli çıktısıdır.

## Rapor şablonu

```markdown
# Denetim Görüşü — <denetlenen belge> (<tarih>)

Kaynak: `<yol>` (<satır sayısı>).
Bu belge o raporun **bağımsız yeniden doğrulamasıdır**. Hiçbir bulgu rapordan
kopyalanarak kabul edilmedi; her iddia bu oturumda gerçek dosya okuması / grep /
komut ile yeniden ölçüldü. Bu belge **SALT GÖRÜŞtür** — bu oturumda hiçbir üretim
kodu değiştirilmedi, hiçbir binary çalıştırılmadı, hiçbir dış sisteme erişilmedi.

**Gizlilik**: Bu belgede hassas veri yoktur; yalnız `dosya:satır` referansları ve
yapısal/sayısal bulgular vardır.

## 0. YÖNETİCİ ÖZETİ
<3-6 madde: en önemli düzeltme başta; "rapor genel olarak X" hükmü; öncelik önerisi>

## 1. İDDİA DOĞRULAMA (iddia → ölçüm → hüküm)
### 1.1 "<iddia birebir>"
**Ölçüm.** <komut / dosya:satır / sayı>
**HÜKÜM: <hüküm>.** <tek paragraf gerekçe>
...
<sonra özet tablo>

## 2. KARAR SORULARI
<kaynak belgenin sorduğu her soruya net cevap: EVET/HAYIR + gerekçe + kapsam>

## 3. BU DOĞRULAMADA BULUNAN YENİ BULGULAR
<Y1, Y2, ... — sorulmayan ama ölçülen>

## 4. RİSKLER VE YAPILMAMASI GEREKENLER
<K1, K2, ... — yol haritasından çıkması gerekenler ve neden>

## 5. BU GÖRÜŞÜN SINIRLARI
<ne ölçülmedi, hangi hüküm hipotez, hangi ölçüm dolaylı kanıta dayanıyor>
```

## Sık rastlanan çürütme kalıpları

Denetimde en çok bu dört kalıp yakalanır — iddiaları bunlara karşı sına:

1. **Katman karıştırma** — iki farklı katmanın verisi karşılaştırılıp "çelişki"
   ilan edilmiş. (Örn. bir arayüzün gösterdiği liste ile bir API'nin iç kod uzayı.)
   Çelişki yoktur; karşılaştırma yanlıştır.
2. **Kanıt sınıfı karıştırma** — farklı güven seviyesindeki iki bulgu aynı tabloda
   sunulmuş. Bazı çıkarımlar kaynağından güvenilir okunabilir, bazıları yalnız
   "üyelik" gösterir, eşleşme kanıtı içermez. Bu ayrım rapora yazılmalıdır.
3. **Sayı drift'i** — belgedeki sayaç (metot sayısı, test sayısı, kapsam yüzdesi)
   koddan geri kalmış. Çözüm sayıyı düzeltmek değil, **sayıyı belgeye değil bir
   komuta bağlamaktır**; doğrulama betiğine envanter adımı eklenir.
4. **İç çelişki** — belgenin bir bölümündeki küme, başka bölümündeki tabloyla
   uyuşmuyor. Tek başına bir hata değil, o bölümün ölçülmeden yazıldığının işaretidir.

## Anti-desenler

| Anti-desen | Neden yanlış |
|---|---|
| Özetteki bulguyu doğrulamadan aktarmak | Denetimin tanımını ihlal eder |
| Denetimde kod düzeltmek | Denetleyen ile uygulayan aynı el olur |
| Yalnız DOĞRU hükümleri raporlamak | Değer, çürütülen iddialardadır |
| Çürütülen bölümü silmek | Aynı yanlış altı ay sonra yeniden önerilir |
| "Kontrol edildi" yazıp ölçümü göstermemek | Ölçüm gösterilmeyen hüküm iddiadan farksızdır |
| Ölçülemeyeni "doğru" saymak | ÖLÇÜLEMEDİ ayrı bir hükümdür; sınırlara yazılır |
| Kendi işini kendi denetlemek | Aynı önyargının ikinci turu |
| Denetimi belgeyi güncellemeden kapatmak | Denetimin çıktısı dosya değil, değişikliktir |

## İlgili parçalar

- `kz-artefakt` — denetim raporu da bir artefakttır; künye + doğrulama sınırları
  bölümleri oradan gelir.
- `kz-journal` — denetim turu da INTENT/RESULT çifti bırakır; hüküm değişimleri
  `DECISION` olarak yazılır.
- `kz-gizlilik` — denetim raporu ham değer değil `dosya:satır` taşır.
- `kz-devir` — devir belgesindeki "doğrulanmış" iddialar bu turdan geçmiş olmalıdır.
