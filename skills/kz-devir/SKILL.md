---
name: kz-devir
description: Oturum biterken, kullanım limiti gelince, iş başka bir modele/ajana/kişiye geçerken veya tüm program tamamlandığında devreye gir — zincirin son sequence/hash'i, VCS gerçeği, açık gereksinimler, test kanıtı ve tek kesin sonraki komuttan oluşan devir belgesini üret.
---

# kz-devir — Devir belgesi

## Ne zaman

- Oturum bitiminde (planlı kapanış).
- **Kullanım limiti** geldiğinde (plansız kesinti).
- İş başka bir modele, ajana veya kişiye devredilirken.
- Tüm program ve onun bağımsız doğrulaması tamamlandığında (final handoff).

Devir belgesi, devralanın tek okuması gereken belgedir. Devralan bu belgeyi
okuyup çalışmaya başlayabilmelidir; sohbet geçmişine, transkripte veya devredenin
hafızasına ihtiyaç duymamalıdır.

## KRİTİK KURAL: en son üretilir

Devir belgesi, **diğer tüm işler ve kayıtlar bittikten sonra** yazılır.

Gerekçe: belge, zincirin son sequence/hash'ini ve çalışma ağacının o anki halini
ilan eder. Belge önce yazılır sonra iki kayıt daha eklenirse, belge **bayat bir
devam noktası** ilan etmiş olur — devralan yanlış yerden başlar ve bunu ancak
çakışma yaşadığında fark eder.

Doğru sıra:

```
1. Tüm iş bitir                         → kod/veri değişiklikleri
2. Tüm ACTION_RESULT'ları yaz           → kz-journal
3. Kapanış raporlarını yaz              → kz-artefakt
4. Kapanış DECISION/HANDOFF girdilerini yaz → kz-journal
5. Zinciri doğrula (validate)           → son seq + son hash SABİTLENİR
6. Checkpoint'i güncelle
7. ANCAK ŞİMDİ devir belgesini yaz      → 5. adımın çıktısını kopyalar
```

Belge yazıldıktan sonra yeni bir günlük girdisi eklenirse belge güncellenir veya
"bu belgeden sonra seq N eklendi" notu düşülür. Sessiz sapma kabul edilemez.

## Zorunlu içerik

Aşağıdakilerin **hepsi** bulunmalıdır. Eksik olan varsa belge devir belgesi değil,
bir durum notudur.

1. **Zincirin son hali** — kanonik günlük dosyasının yolu, doğrulama sonucu
   (PASS/FAIL), son içerik kararının sequence'i, ve **final sequence + entry_hash**.
2. **VCS gerçeği** — HEAD (hash + başlık + dal) ve **kirli çalışma ağacı gerçeği**:
   hangi dosyalar değişik/izlenmemiş durumda. Bu, en sık atlanan ve devralanı en
   çok yanıltan alandır. "Temiz" değilse temiz yazılmaz; hangi dosyanın neden
   commit beklediği adıyla yazılır.
3. **Tamamlanan gereksinimler** — faz faz, her biri kanıtına (commit, rapor,
   test sayısı) bağlı.
4. **Açık gereksinimler** — üçe ayrılır ve karıştırılmaz:
   - dış koşula bağlı bloklar (kod hazır, dış adım bekliyor),
   - kapatılabilir açıklar,
   - **bilinçli ertelenenler** ("eksik" değil **kilitli**; kapıyı açacak karar
     ne ise o yazılır). Bkz. `kz-artefakt` envanter sınıflandırması.
5. **Kanonik test kanıtı** — bu turda **taze çalıştırılmış** komutlar ve sonuçları
   (sayı + süre). Eski turdan kopyalanan sayı kanıt değildir.
6. **Güvenlik/gizlilik değişmezleri** — devirle aynen korunacak kurallar
   maddeler halinde. Devralan bunları yeniden keşfetmek zorunda kalmamalıdır.
7. **Devir sebebi** — açıkça. Planlı kapanış mı, kullanım limiti mi, rol devri mi.
8. **Ajan sahipliği** — aktif ajan var mı, hangileri kapalı, kimin neyi sahiplendiği.
9. **TEK KESİN SONRAKİ KOMUT** — tek satır, kopyala-çalıştır. Liste değil.

## Şablon

````markdown
# DEVİR BELGESİ — <proje adı>

- Tarih: <YYYY-AA-GG>
- Yazan: <ajan/model kimliği>
- Run: <run_id>
- Niteliği: <ara devir / final handoff>
- Devir sebebi: <planlı kapanış | kullanım limiti | rol devri>
- Gizlilik: Bu belgede hassas veri YOKTUR — yalnız yapısal/teknik/durum bilgisi.

## 1. ZİNCİR + VCS GERÇEĞİ
- Kanonik günlük: `<yol>`
  - Doğrulama: `validate` → **PASS/FAIL**
  - Son içerik kararı: seq **<n>** (`<hash kısaltması>`)
  - Kapanış kayıtları: seq <n> INTENT, seq <n> RESULT, seq <n> HANDOFF
  - **FİNAL: seq <n>, entry_hash `<tam hash>`**
- Checkpoint: `<yol>` — last_sequence=<n>, active_phase=`<...>`
- HEAD: **`<hash>`** — "<commit başlığı>" (dal: <dal>)
- Kirli çalışma ağacı (dürüst kayıt): <değişik/izlenmemiş dosyalar ve neden>

## 2. TAMAMLANAN GEREKSİNİMLER
### <Faz kodu> — <başlık> (commit `<hash>`; <test sayısı>)
- <madde> — <kanıt>

## 3. AÇIK GEREKSİNİMLER
### Dış koşula bağlı (kod hazır)
1. <ne> — <hangi dış adım gerekli> — <ilgili protokol belgesi>
### Kapatılabilir açıklar
2. <ne> — <kanıt: dosya:satır> — <kapsam>
### Bilinçli ertelenen (kilitli, eksik değil)
3. <ne> — <hangi kararla kapalı> — <açılış ön şartı>

## 4. KANONİK TEST KANITI (bu turda taze çalıştırıldı)
| Komut | Sonuç |
|---|---|
| `<komut>` | <sayı/durum> (<süre>) |

## 5. DEĞİŞMEZLER (devirle AYNEN KORUNUR)
1. <ilke> — <tek cümle gerekçe>

## 6. AJAN SAHİPLİĞİ
- Aktif ajan: <var/yok> · Kapalı ajanlar: <liste>
- Referans belgeler: <yollar>

## 7. TEK KESİN SONRAKİ KOMUT
```<kabuk>
<tek satır komut>
```
Sonrası (sıra ile): 1. <...> 2. <...>
````

## Kullanım limiti devri

Kullanım limiti nedeniyle iş devrediliyorsa bu bir **takeover**'dır, yeni bağımsız
bir koşu değildir. Kurallar:

- **Devralan sıfırdan başlamaz.** En son doğrulanmış günlük/checkpoint'ten devam
  eder, mevcut çalışma ağacı değişikliklerini korur, her yeni aşamayı aynı zincire
  yazar.
- **Devir sebebi açıkça yazılır.** Nihai tamamlanma raporu, devrin kullanım
  limitinden kaynaklandığını, hangi günlük/checkpoint/rapor kanıtına dayandığını,
  doğrulanmış sonucu ve limitin bıraktığı işin kayıtlı devam noktasından
  sürdürüldüğünü belirtir.
- **Kullanım limiti kapsamı ASLA daraltmaz.** Test, güvenlik kapıları, gizlilik
  kapısı, dış-koşullu işler ve kabul kriterleri aynen kalır. "Limit geldi, bu
  turda testleri atlayalım" geçersizdir — doğru davranış kapsamı korumak ve
  aşamayı PARTIAL bırakmaktır (bkz. `kz-journal`).
- Duruş anında **formal bir duraklama kaydı** yazılır (ör. `PAUSED_RECOVERABLE`)
  ve devam edildiğinde **formal bir devam kararı** (`RESUME_DECISION`) — hangi
  noktadan, hangi doğrulamayla.

## Devir öncesi kontrol listesi

```
[ ] Tüm ACTION_RESULT'lar yazıldı, açık INTENT kalmadı
[ ] Zincir validate → PASS
[ ] Checkpoint güncel (last_sequence zincirle uyuşuyor)
[ ] Kapanış raporları yazıldı (kz-artefakt)
[ ] Gizlilik taraması temiz (kz-gizlilik) — belge dahil
[ ] Test komutları TAZE çalıştırıldı, sayılar bu turdan
[ ] Kirli çalışma ağacı dürüstçe kaydedildi
[ ] Açık maddeler A/B/C olarak ayrıldı
[ ] Tek kesin sonraki komut yazıldı ve çalıştırılabilir
[ ] Belge EN SON üretildi — sonrasında yeni günlük girdisi eklenmedi
```

## Anti-desenler

| Anti-desen | Neden yanlış |
|---|---|
| Devir belgesini işin ortasında yazmak | Bayat devam noktası ilan eder |
| "Çalışma ağacı temiz" diye varsaymak | Devralan kaybolur; en sık yanıltma kalemi |
| Eski turun test sayısını kopyalamak | Kanıt değil, alıntıdır; taze koşulmalı |
| Sonraki adımı liste olarak vermek | Devralan nereden başlayacağını bilemez; **tek** komut |
| Bilinçli erteleneni "eksik" yazmak | Verilmiş karar sessizce tersine döner |
| Kullanım limitinde kapsamı daraltmak | Limit bir gerekçe değildir; PARTIAL yaz, kapsamı koru |
| Devir sebebini yazmamak | Devralan neyin yarım, neyin bilinçli olduğunu ayıramaz |
| Değişmezleri belgeye almamak | Devralan güvenlik kurallarını yeniden keşfetmek zorunda kalır |

## İlgili parçalar

- `kz-journal` — final sequence/hash ve HANDOFF girdisinin kaynağı.
- `kz-artefakt` — devir belgesinin atıf yaptığı faz raporları ve envanter.
- `kz-denetim` — "doğrulandı" denen her madde bu turdan geçmiş olmalıdır.
- `kz-gizlilik` — devir belgesi de taranır; yalnız yapısal bilgi taşır.
