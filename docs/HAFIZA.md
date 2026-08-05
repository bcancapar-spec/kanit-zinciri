# Hafıza sistemi

Metodolojinin dördüncü ayağı. Günlük **ne olduğunu** kaydeder, rapor **ne bulunduğunu**,
denetim **neyin doğru olduğunu** — hafıza ise **bir daha öğrenilmemesi gerekeni** tutar.

## İki ayrı hafıza vardır, karıştırılmaz

### 1. Proje hafızası — depo içinde

Projenin kendi belgeleri: mimari kararlar, alan bilgisi, çalışma prensipleri, faz durumları.
Depoda yaşar, sürüm kontrolündedir, ekip görür.

Buraya **projeye ait** ve **uzun ömürlü** olan yazılır: bir mimari kararın gerekçesi, bir dış
sistemin belgelenmemiş davranışı, bir güvenlik sınırının nedeni.

### 2. Oturum hafızası — depo dışında

Modelin oturumlar arası taşıdığı kısa notlar. Depoya girmez; kullanıcıya/makineye özeldir.

Buraya **çalışma biçimine** ait olan yazılır: kullanıcının tercihleri, tekrar eden bir ortam
tuzağı, bir aracın bilinen kusuru.

## Ne yazılır, ne yazılmaz

**Yazılır** — dört tip:

| Tip | Ne | Örnek kalıp |
|---|---|---|
| `user` | Kullanıcı kim, nasıl çalışmak istiyor | "Yanıtlar Türkçe ve dolgusuz olsun" |
| `feedback` | Verilen yönlendirme, düzeltme veya onaylanmış yaklaşım | "Bir blokta takılınca bağımsız denetim turu aç" |
| `project` | Koddan/geçmişten türetilemeyen proje bilgisi | "Şu faz dış koşul bekliyor; kod hazır" |
| `reference` | Dış kaynak işaretçisi, tekrar karşılaşılacak tuzak | "Şu test hatası ortam kaynaklıdır, regresyon değil" |

**Yazılmaz:**

- Deponun zaten kaydettiği şey — kod yapısı, sürüm geçmişi, geçmiş düzeltmeler. Bunlar
  koddan okunur; hafızaya kopyalamak eskimeye davetiyedir.
- Yalnız o konuşmaya ait olan şey — geçici durumlar, ara hesaplar.
- **Hassas veri.** Hafıza da bir çıktıdır; `kz-gizlilik` kuralları burada da geçerlidir.

## Hafıza kaydının anatomisi

Her kayıt tek bir olgu tutar. Bir dosyaya iki fikir sığdırılmaz — geri çağırma bulanıklaşır.

```markdown
---
name: <kisa-kebab-slug>
description: <tek satır — geri çağırmada alaka bunun üzerinden ölçülür>
metadata:
  type: user | feedback | project | reference
---

<olgu>

**Neden:** <bu neden kayda değer>
**Nasıl uygulanır:** <somut davranış değişikliği>

İlgili: [[baska-kayit-adi]]
```

`feedback` ve `project` tiplerinde **Neden** ve **Nasıl uygulanır** satırları zorunludur.
Gerekçesiz bir kural, bağlam değişince yanlış uygulanır.

## Bakım kuralları

**Yazmadan önce ara.** Aynı konuyu kapsayan bir kayıt varsa yenisini açma, onu güncelle.
Çift kayıt, çelişkili kayda dönüşür.

**Yanlış çıkanı sil.** Hafıza kaydı bir zaman damgasıdır, canlı gerçek değil. Bir kayıt
artık doğru değilse düzeltilir veya kaldırılır — "belki lazım olur" diye tutulmaz.

**Göreli tarihleri mutlaklaştır.** "Geçen hafta" değil, tam tarih. Kayıt aylar sonra okunur.

**Kayıt bir dosya/fonksiyon adı içeriyorsa, kullanmadan önce doğrula.** Hafıza yazıldığı
andaki gerçeği yansıtır; kod o zamandan beri değişmiş olabilir.

## Günlükle ilişkisi

İkisi farklı sorulara cevap verir ve birbirinin yerine geçmez:

| | Günlük (`kz-journal`) | Hafıza |
|---|---|---|
| Soru | Bu turda ne oldu? | Bir daha neyi öğrenmemeliyim? |
| Kapsam | Tek tur | Projeler arası |
| Değişebilir mi | Hayır — append-only, hash-zincirli | Evet — güncellenir, silinir |
| Kanıt değeri | Yüksek (zincir doğrulanır) | Yok (işaret, kanıt değil) |

**Kritik ayrım:** hafıza kaydı tamamlanma kanıtı **değildir**. "Hafızada şu iş bitti yazıyor"
bir kabul gerekçesi olamaz — kanıt günlükte ve artefakttadır.

## Tipik kazanç

Bu metodolojinin çıktığı projede hafızaya alınan kayıtların en çok işe yarayanları, kod
hatası sanılan **ortam tuzakları** oldu: belirli bir test grubunun geçici dizin konumu
yüzünden sahte hata vermesi, satır sonu dönüşümünün kaynak-hash testlerini düşürmesi gibi.
Bunlar her seferinde saatler yiyordu; kayda geçtikten sonra ilk bakışta tanınır oldu.

Kalıp şu: **bir arıza ikinci kez "kod regresyonu sandım ama değilmiş" diye bitiyorsa, o bir
hafıza kaydıdır.**
