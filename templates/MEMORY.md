# Hafıza indeksi

> **Bu dosya bir İNDEKStir, içerik deposu değildir.** Her satır bir hafıza kaydına işaret
> eder; kaydın kendisi ayrı bir dosyada yaşar. Buraya olgu yazılmaz — yazılırsa indeks
> şişer, geri çağırma bulanıklaşır ve iki ayrı yerde çelişen kayıt oluşur.
>
> Şablon: `kanit-zinciri/templates/MEMORY.md`. Kullanırken bu alıntı bloğunu silin.
> Ayrıntılı kurallar: `kanit-zinciri/docs/HAFIZA.md`.

## Biçim

Satır başına bir kayıt, üç parça:

```
- [Başlık](dosya-adi.md) — kancacık: bu kaydın ne zaman lazım olacağını söyleyen tek cümle
```

Kancacık **konuyu değil tetikleyiciyi** anlatmalı. "Test tuzağı" değil; "şu dört test
düştüğünde önce şuna bak" gibi. Geri çağırma kararı bu cümleye bakarak verilir.

## Kayıtlar

<!-- Aşağıdaki satırlar örnektir; kendi kayıtlarınızla değiştirin. -->

### Kullanıcı ve çalışma biçimi (`type: user` / `feedback`)

- [Örnek: yanıt dili ve üslup](ornek-uslup.md) — hangi dilde, ne kadar ayrıntıda yanıt bekleniyor
- [Örnek: takıldığında ne yap](ornek-blokta-davranis.md) — bir blokta ne zaman bağımsız denetim turu açılır

### Proje bilgisi (`type: project`)

- [Örnek: faz durumu anlık görüntüsü](ornek-faz-durumu.md) — hangi ayak geride, neyin dış koşula bağlı olduğu

### Referans ve tuzaklar (`type: reference`)

- [Örnek: ortam kaynaklı sahte test hatası](ornek-ortam-tuzagi.md) — belirli testler düştüğünde kod regresyonu sanmadan önce bakılacak ortam koşulu

## Bakım

Bu indeks, kayıt dosyalarıyla birlikte güncellenir:

| Olay | İndekste yapılacak |
|---|---|
| Yeni kayıt yazıldı | Satır eklenir |
| Kayıt güncellendi | Kancacık hâlâ doğru mu diye bakılır |
| Kayıt yanlış çıktı | **Hem dosya hem satır silinir** |
| İki kayıt aynı konuyu kapsıyor | Birleştirilir, tek satır kalır |

**Denetim sorusu:** bu indekse bakan biri, hangi kaydın ne zaman lazım olacağını dosyaları
açmadan anlayabiliyor mu? Anlayamıyorsa kancacıklar zayıftır.

## Sınır

Hafıza kaydı **kanıt değildir.** "Hafızada şu iş bitti yazıyor" bir kabul gerekçesi olamaz —
tamamlanma kanıtı günlükte (`kz-journal`) ve tur artefaktındadır (`kz-artefakt`). Hafıza
yalnızca bir işaret: *"bunu daha önce öğrendik, tekrar öğrenme."*

Hafıza da bir çıktıdır: `kz-gizlilik` kuralları burada da geçerlidir. Hassas veri, kimlik
bilgisi, anahtar veya gerçek kayıt numarası hafıza dosyasına yazılmaz.
