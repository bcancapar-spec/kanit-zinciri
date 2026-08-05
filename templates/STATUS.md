# <PROJE ADI> — Durum

> **Bu belge kalıcıdır ve her faz sonunda GÜNCELLENİR.** Tur raporları biriktirici,
> bu belge özettir: "şu an neredeyiz" sorusunun tek cevabı burasıdır. Bir tur raporu
> okumadan bu belgeye bakan biri, projenin gerçek durumunu görebilmelidir.
>
> Şablon: `kanit-zinciri/templates/STATUS.md`. Kullanırken bu alıntı bloğunu silin.

| | |
|---|---|
| Son güncelleme | `<YYYY-AA-GG>` |
| Son görev | `<T###>` |
| Günlük sequence / hash | `<n>` / `<ilk-12-hane>` |
| VCS HEAD | `<kısa-sha>` — `<branch>` |
| Çalışma ağacı | `temiz` \| `kirli (<n> dosya — gerekçe)` |
| Kanonik test | `<komut>` → `<sonuç>` |
| Genel durum | `DEVAM` \| `FAZ KAPANDI` \| `DIŞ KOŞUL BEKLİYOR` \| `BLOKLU` |

## 1. Şu an nerede

<3–6 cümle. Son fazda ne kapandı, şu an ne çalışıyor, bir sonraki kavşak ne.
Geçmiş anlatımı DEĞİL — bugünün fotoğrafı. Tarihsel bölüm en altta.>

## 2. Yetenek matrisi

Her satır **kodda teyitli** olmalı: iddia ediyorsan `dosya:satır` verebilmelisin.

| Yetenek | Durum | Nerede | Not |
|---|---|---|---|
| `<yetenek>` | ✅ VAR | `<dosya:satır>` | |
| `<yetenek>` | ⚠️ KISMİ | `<dosya:satır>` | `<eksik olan tam olarak ne>` |
| `<yetenek>` | ❌ YOK | — | `<niye yok: karar mı, sıra mı gelmedi>` |

Durum sözlüğü: **VAR** = uçtan uca çalışıyor ve testi var · **KISMİ** = bir kısmı çalışıyor,
sınırı belli · **YOK** = hiç yok. "Neredeyse bitti" diye bir durum yoktur.

## 3. Açık işler

`kz-artefakt` sınıflandırması:

**A — Dış koşul bekliyor** (kod hazır, bizden kaynaklanmıyor)
- `<madde>` — bekleyen koşul: `<ne>`

**B — Kapatılabilir açık** (bizim elimizde, sırada)
- `<madde>` — `<dosya:satır>` — tahmini iş: `<küçük/orta/büyük>`

**C — Bilinçli karar** (eksik DEĞİL — kapsam dışı bırakıldı)
- `<madde>` — gerekçe: `<neden>` — karar kaydı: günlük seq `<n>`

**D — Test borcu**
- `<madde>` — hangi davranış test edilmiyor

> **C ile B'yi karıştırmayın.** C bir karardır ve gerekçesi günlükte kayıtlıdır; onu
> "eksik" diye raporlamak, alınmış bir kararı her turda yeniden tartışmaya açar.

## 4. Doğrulama kapıları

Bu projede bir turun kapanması için geçilmesi gerekenler:

| Kapı | Komut | Son sonuç |
|---|---|---|
| Birim/entegrasyon testi | `<komut>` | `<sonuç>` |
| Derleme / sözdizimi | `<komut>` | `<sonuç>` |
| Statik analiz | `<komut>` | `<sonuç>` |
| Hassas veri taraması | `python scripts/hassas_tarama.py --staged` | `<sonuç>` |
| Günlük zinciri | `python scripts/kanit_journal.py validate --journal <yol>` | `<sonuç>` |

## 5. Bilinen tuzaklar

Tekrar karşılaşılacak, kod hatası **sanılan** durumlar. Buraya yazılan her madde bir kez
saat yemiştir; ikinci kez yememesi için burada.

- `<belirti>` → gerçek sebep: `<ne>` → önce şuna bak: `<kontrol>`

## 6. Sonraki adım

**Tek, exact, çalıştırılabilir komut veya eylem.** Belirsiz ifade ("X iyileştirilecek")
yazılmaz — devralan kişi düşünmeden başlayabilmelidir.

```
<komut>
```

Gerekçe: `<neden bu, neden şimdi>`

---

## Tarihsel

<Kapanmış fazların kısa özeti, en yeni üstte. Bu bölüm büyür; §1 büyümez.>

- `<YYYY-AA-GG>` — `<T###>` — `<tek satır: ne kapandı>`
