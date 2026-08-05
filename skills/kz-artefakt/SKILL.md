---
name: kz-artefakt
description: Bir aşama/tur/faz kapanırken devreye gir — sohbet çıktısı tamamlanma kanıtı sayılmaz; künyeli rapor, doğrulama kapıları tablosu, doğrulama sınırları bölümü, kodda-teyitli eksiklik envanteri ve kalıcı hafıza kaydı üret.
---

# kz-artefakt — Her aşama fiziksel çıktı bırakır

## Kural

**Sohbet çıktısı, ajan transkripti veya hafıza asla tamamlanma kanıtı değildir.**

Bir aşama kapandıysa diskte üç iz olmalıdır:

1. `kz-journal` zincirinde `ACTION_RESULT` (makine-okunur, hash'li),
2. insan-okunur bir **rapor** (bu skill),
3. gerekiyorsa **hafıza kaydı** (tekrar karşılaşılacak bilgi).

Zincir "ne oldu"yu kanıtlar; rapor "neden ve hangi sınırlarla"yı anlatır. İkisi
birbirinin yerine geçmez.

## Rapor kalıbı

```markdown
# <Görev kodu> — <tek satırlık başlık>

| | |
|---|---|
| Tarih | <YYYY-AA-GG> |
| Görev | <kod> |
| Sahip | <ajan/oturum kimliği> |
| Günlük | `<journal yolu>` seq <n> (ACTION_INTENT) |
| Kapsam | <tek cümle: neye dokunuldu> |
| Dış koşul | <VAR/YOK — hangi dış sisteme erişildi, erişilmediyse açıkça HAYIR> |
| Gizlilik | Bu belge hassas veri içermez; yalnız `dosya:satır` ve sayısal bulgular |
| Sonuç | PASS / PARTIAL / BLOCKED / FAIL |

## 0. Yönetici özeti
<3-6 madde. En önemli bulgu başta. Her madde tek başına anlamlı olmalı.>

## 1. Yöntem
<Neye nasıl bakıldı. Hangi komut, hangi dosya, hangi sürüm. Okuyucu bunu
tekrar edebilmeli.>

## 2. Bulgular
<Her bulgu: ne + kanıt (dosya:satır veya komut→sonuç) + ne bloklar + öneri>

## 3. Doğrulama kapıları
| Kapı | Komut | Beklenen | Sonuç |
|---|---|---|---|
| <ad> | `<komut>` | <eşik> | <gerçek> ✅/⚠️/❌ |

## 4. Doğrulama sınırları — bu raporun bilmedikleri
<DÜRÜSTLÜK BÖLÜMÜ — aşağıya bak>

## 5. Yapılmayacaklar
<Bilinçli olarak kapsam dışı bırakılanlar + gerekçe. Bu bölüm, kapsam
kaymasına karşı tek kalıcı savunmadır.>

## 6. Sonraki adım
<Tek, kesin, çalıştırılabilir adım. Liste değil, tek şey.>
```

### Doğrulama kapıları tablosu

Her kapı bir **komuta** bağlıdır; "kontrol edildi" bir kapı değildir. Kapı,
`ACTION_INTENT`'te önceden yazılmış olan kabul kriteridir — sonuca uydurulmaz.

Kapı sağlanamadıysa sonuç PARTIAL veya BLOCKED yazılır ve hangi kapının neden
sağlanamadığı adıyla belirtilir. Kapıyı gevşetmek, raporu yalanlamaktır.

### Doğrulama sınırları bölümü — dürüstlük bölümü

Raporun en değerli bölümüdür ve **atlanamaz**. İçine yazılacaklar:

- Ne ölçülmedi, neden ölçülemedi.
- Hangi hüküm **hipotez**, hangisi ölçüm. (Hipotezler "canlı/gerçek koşulda
  doğrulanmadan uygulanmamalıdır" notuyla.)
- Hangi bulgu **dolaylı kanıta** dayanıyor (kaynak okuması var, çalıştırma yok).
- Hangi sayı bu turun sayım yöntemine bağlı ve farklı yöntemle sapabilir.
- Dış koşul gerektiren ve bu turda hiç denenmeyen yollar.

Bu bölüm yoksa rapor, bilmediğini biliyormuş gibi sunar — en pahalı hata budur.
Güven ürünü olan bir sistemde, yanlış "çalışıyor" beyanı hiç beyan etmemekten
daha zararlıdır.

## Kodda-teyitli eksiklik envanteri

Ayrı bir kalıp. Amaç: "neyimiz eksik" sorusuna hafızadan değil koddan cevap vermek.

Kurallar:

- **Hiçbir madde kör hafızadan yazılmaz.** Her kanıt o turda yeniden doğrulanır
  ve `dosya:satır` ile verilir.
- Kaynakla çelişen madde varsa çelişki **ayrıca işaretlenir** (silinmez).
- Her madde beş alan taşır.

```markdown
### <Sınıf><n>. <başlık>
- (i) NE eksik — <tek cümle>
- (ii) Kanıt — `<dosya>:<satır>` <orada ne var>; <ek kanıt>
- (iii) NEYİ blokluyor — <somut yetenek/karar>
- (iv) Severity — BLOCKING / non-blocking
- (v) Önerilen düzeltme + kapsam — <ne yapılacak, ne kadar iş>
```

Sınıflandırma:

| Sınıf | Anlamı | Ayırt edici soru |
|---|---|---|
| **A** | Dış koşul gerekli (kullanıcı adımı, erişim, donanım) | Kod hazır mı? Evet → A |
| **B** | Şimdi kapatılabilir açık | Bugün, tek başına kapanır mı? |
| **C** | Bilinçli karar — "eksik" değil **kilitli** | Bir kararla kapalı mı? |
| **D** | Test borcu | Davranış doğru ama kanıtı zayıf mı? |

Bu ayrım kritiktir: **C sınıfı bir maddeyi "eksik" diye listelemek yol haritasını
kirletir** ve daha önce bilinçle verilmiş bir kararı sessizce tersine çevirmeye
davet eder. Aynı şekilde A sınıfı bir maddeyi "kod açığı" sanmak, olmayan bir işe
efor harcatır.

Envanterin sonunda tek paragraflık **özet hüküm**: neyin GO'yu bloklayıp neyin
bloklamadığı, ve önerilen sıra.

## Taban çizgisi disiplini

Değişiklikten **önce** ölçüm alınır, **sonra** kıyaslanır. Fark açıklanamıyorsa
aşama kapanmaz.

```
Taban:   <komut> → <sayı/sonuç>   (değişiklikten ÖNCE, aynı ortamda)
Sonrası: <komut> → <sayı/sonuç>
Fark:    <+n / -n> → <her farkın adı ve gerekçesi>
```

Uygulama kuralları:

- Taban ve sonrası **aynı komutla, aynı ortamda** alınır. Farklı dizinden veya
  farklı ortam değişkenleriyle koşan aynı komut farklı sayı verir; bu, sahte
  regresyon ve sahte iyileşmenin en sık kaynağıdır. Komutun nereden koşturulduğu
  sözleşmenin parçasıdır ve rapora yazılır.
- Açıklanamayan **tek** bir fark bile kapanışı durdurur. "Muhtemelen ilgisiz"
  bir fark, ölçülmemiş bir yan etkidir.
- Sayılar rapora değil **komuta** bağlanır: rapora yazılan sayı o günün fotoğrafıdır
  ve drift eder. Kalıcı çözüm, sayıyı üreten adımı doğrulama betiğine koymaktır
  (bkz. `kz-denetim`, "sayı drift'i").

## Hafıza sistemi

Kalıcı olması gereken bulgu **ayrı bir hafıza dosyasına** yazılır. Ayırt edici
soru tektir: *Bu bilgi olmadan bir sonraki oturum aynı hatayı yapar mı?*

**Yaz:**

- Tekrar karşılaşılacak **ortam tuzağı** (belirli bir hata mesajının aslında
  ortam kaynaklı olması, platforma özgü bir davranış farkı, geçici dizin/kodlama
  tuzağı). Bunlar saatler yakar ve her oturumda sıfırdan keşfedilir.
- **Kullanıcı tercihi** (dil, üslup, onay eşiği, hangi kararların sorulacağı).
- **Mimari karar ve gerekçesi** — özellikle "bunu neden yapmıyoruz".
- Belgelerin **nerede yaşadığı**: projenin gerçek hafızası genelde depo içindeki
  belgelerdir; hafıza dosyası bunlara işaret eden bir indeks olmalıdır.

**Yazma:**

- Deponun zaten kaydettiği şey — kod yapısı, dosya listesi, sürüm geçmişi.
  Bunlar hafızada bayatlar ve yanlış bilgi haline gelir.
- Anlık durum ("şu an faz 3'teyiz"). Durumun yeri checkpoint'tir (`kz-journal`).
- Hassas veri — hafıza da `kz-gizlilik` kapsamındadır.

Hafıza kaydı **nokta atışı gözlemdir, canlı durum değildir**. Her kayda tarih
konur; bir kaydın iddiası koda dair ise, kullanılmadan önce koda karşı yeniden
doğrulanır.

## Anti-desenler

| Anti-desen | Neden yanlış |
|---|---|
| Turu yalnız sohbet özetiyle kapatmak | Bir sonraki oturum bunu göremez |
| "Doğrulama sınırları" bölümünü atlamak | Rapor, bilmediğini biliyormuş gibi sunar |
| Kapıyı sonuca uydurmak | Kapı, kabul kriteri olmaktan çıkar |
| Bilinçli kararı (C) "eksik" listelemek | Verilmiş karar sessizce tersine döner |
| Dış-koşullu maddeyi (A) kod açığı sanmak | Olmayan işe efor harcanır |
| Envanter maddesini hafızadan yazmak | Kanıt yoksa madde iddiadır |
| Taban ölçümü almadan değişiklik yapmak | Fark açıklanamaz, regresyon görünmez |
| Sayıyı rapora sabitlemek | Drift eder; sayı komuta bağlanmalı |
| "Yapılmayacaklar" bölümünü yazmamak | Kapsam kayması için savunma kalmaz |
| Hafızaya kod yapısı yazmak | Bayatlar ve yanlış bilgiye dönüşür |

## İlgili parçalar

- `kz-journal` — raporun makine-okunur karşılığı; rapor künyesi journal seq'ine atıf yapar.
- `kz-denetim` — rapor teslim edilmeden önceki bağımsız ölçüm turu.
- `kz-gizlilik` — rapor, envanter ve hafıza dosyaları da taranır.
- `kz-devir` — program sonunda tüm artefaktları tek belgede toplayan kapanış.
