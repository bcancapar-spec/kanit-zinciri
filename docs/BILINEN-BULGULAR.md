# Bilinen tarama bulguları (bu deponun kendisinde)

Bu paket kendi aracıyla kendini tarar. Aşağıdaki dört bulgu **bilinçlidir ve kabul
edilmiştir**; sızıntı değildir. Burada belgelenmelerinin sebebi, `kz-gizlilik`'in kuralı:
*bir bulgu ya düzeltilir ya gerekçelendirilir — sessizce görmezden gelinmez.*

Son tarama: **24 dosya / 3501 satır → 4 bulgu**, hepsi aşağıda.

## 1–2. Manifest dosyalarındaki e-posta

| | |
|---|---|
| Nerede | `.claude-plugin/plugin.json:7`, `.claude-plugin/marketplace.json:5` |
| Kural | `eposta_adresi` |
| Neden bulgu | Tarayıcı her e-posta desenini işaretler; kimin e-postası olduğunu bilemez |
| Neden kabul | Paket **yazarının kendi** iletişim bilgisi. Plugin manifest şeması bu alanı bekler; üçüncü bir kişinin verisi değildir |
| Neden waiver yok | JSON yorum satırı desteklemez, satır-içi `gizlilik-allow:` işareti konulamaz |

## 3–4. Desen dosyasının kendi desenlerini içermesi

| | |
|---|---|
| Nerede | `schemas/hassas-desenler.json:57` (iki eşleşme) |
| Kural | `gomulu_belge_izi` |
| Neden bulgu | Kuralın kendisi (`%PDF-`, `JVBERi0` gibi imza dizeleri) dosyada **düz metin olarak** durur; tarayıcı onu veri sanır |
| Neden kabul | Bunlar veri değil, **kuralın tanımı**. Bir desen kataloğunun kendi desenlerini içermesi kaçınılmazdır |
| Neden waiver yok | Aynı sebep — JSON yorum desteklemez |

## Aynı sınıftan olup düzeltilenler

Dört bulgu daha vardı; onlar satır-içi waiver ile kapatıldı, çünkü bulundukları dosya
biçimi yorum destekliyordu:

- `scripts/kanit_journal.py:114` — desen tanımı (Python yorumu)
- `agents/kz-gizlilik-denetcisi.md:34` ve `agents/kz-rapor-katibi.md:57` — kural adı örneği
  (HTML yorumu)

Kullanılan biçim:

```
gizlilik-allow:<kural_adi>:<gerekçe>
```

Waiver **yalnız yazıldığı satırda** ve **yalnız adı geçen kural** için geçerlidir; aynı
satırdaki başka bir kural yine bulgu üretir. Gerekçe boşsa waiver hiçbir şeyi muaf tutmaz —
fail-closed.

## Kullanıcı için sonuç

Bu depoyu kendi projenizde tararsanız, kendi kurallarınıza göre bu dört bulgu yine çıkacaktır.
İki seçeneğiniz var: taramayı yalnız kendi kaynak dizinlerinize yöneltmek, ya da bu dosyayı
kabul kaydı olarak referans göstermek.

Kendi projenizde aynı sınıfta bulgular çıktığında izlenecek yol da budur: **düzeltilebiliyorsa
düzeltin, düzeltilemiyorsa gerekçesiyle yazın.** Üçüncü bir seçenek — kuralı kapatmak —
yoktur; bir kez kapatılan kural kalıcı olarak kapalı kalır ve gerçek sızıntıyı da kaçırır.
