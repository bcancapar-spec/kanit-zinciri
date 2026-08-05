# Bilinen tarama bulguları (bu deponun kendisinde)

Bu paket kendi aracıyla kendini tarar. Aşağıdaki bulgular **bilinçlidir ve kabul
edilmiştir**; sızıntı değildir. Burada belgelenmelerinin sebebi, `kz-gizlilik`'in kuralı:
*bir bulgu ya düzeltilir ya gerekçelendirilir — sessizce görmezden gelinmez.*

Son tarama: **25 dosya / 3563 satır → 2 açık bulgu** (§1–2). Başlangıçta 8 bulgu vardı;
altısı düzeltildi (§3 ve "düzeltilenler" bölümü), ikisi biçim kısıtı nedeniyle
gerekçelendirilerek bırakıldı.

## 1–2. Manifest dosyalarındaki e-posta

| | |
|---|---|
| Nerede | `.claude-plugin/plugin.json:7`, `.claude-plugin/marketplace.json:5` |
| Kural | `eposta_adresi` |
| Neden bulgu | Tarayıcı her e-posta desenini işaretler; kimin e-postası olduğunu bilemez |
| Neden kabul | Paket **yazarının kendi** iletişim bilgisi. Plugin manifest şeması bu alanı bekler; üçüncü bir kişinin verisi değildir |
| Neden waiver yok | JSON yorum satırı desteklemez, satır-içi `gizlilik-allow:` işareti konulamaz |

## 3–4. Bu belgenin kendisi <!-- gizlilik-allow:gomulu_belge_izi:asagidaki aciklama kural adi anlatiyor, veri degil -->

| | |
|---|---|
| Nerede | `docs/BILINEN-BULGULAR.md` (bu dosya) |
| Kural | `gomulu_belge_izi` |
| Neden bulgu | Bu belge, yakalanan kuralı **anlatırken** ondan söz eder. Tarayıcı bağlam bilmez; açıklamayı da veri sanar |
| Neden kabul | İçerik bir belge imzası değil, o imzayı **tarif eden metin**. Sorunu anlatan belgenin sorunun kendisine düşmesi bu sınıfın doğasıdır |
| Nasıl kapatıldı | Bölüm başlığına HTML yorumu olarak gerekçeli waiver konuldu |

Bu bulgu, paketin yazımı sırasında **gerçekten** yaşandı: belge yazıldıktan sonra yapılan
tarama onu yakaladı. Kaydı buraya konuluyor çünkü metodolojinin iddiası tam da bu — araç
kendi belgesini bile denetler ve bulgu gerekçelendirilmeden geçilmez.

## Aynı sınıftan olup düzeltilenler

Bu bulguların hepsi "desen tanımı, veriyle karıştırıldı" sınıfındandı ve kapatıldı:

- `schemas/hassas-desenler.json` — desen kataloğu kendi desenlerini içeriyordu. JSON yorum
  desteklemediği için satır-içi waiver konulamadı; bunun yerine **anlamı aynı, kaçışlı
  yazım** kullanıldı ve eşdeğerliği testle doğrulandı.
- `scripts/kanit_journal.py:114` — desen tanımı (Python satır-içi yorumu ile waiver)
- `agents/kz-gizlilik-denetcisi.md` ve `agents/kz-rapor-katibi.md` — kural adı örneği
  (HTML yorumu ile waiver)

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
