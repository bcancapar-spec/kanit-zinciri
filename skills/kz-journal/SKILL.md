---
name: kz-journal
description: Bir aşamaya başlamadan önce niyeti, bitirince sonucu diske yazmak gerektiğinde; oturum düştükten, bağlam sıkıştıktan veya iş bir başkasına geçtikten sonra "nerede kalındı" sorusunun cevabı sohbetten değil diskten okunması gerektiğinde devreye gir.
---

# kz-journal — Append-only, hash-zincirli koordinasyon günlüğü

Bu, `kanit-zinciri` eklentisinin çekirdeğidir. Diğer dört parça (`kz-gizlilik`,
`kz-denetim`, `kz-artefakt`, `kz-devir`) hep bu günlüğe atıf yapar.

## Neden

Sohbet geçmişi kanıt değildir. Bağlam sıkışır ve eski turlar özetlenip erir;
oturum düşer; kullanım limiti gelir; model değişir; iş başka bir ajana veya kişiye
devredilir. Bunların her birinde "ne yapıldı, neden yapıldı, ne doğrulandı"
sorusunun cevabı yalnız sohbette duruyorsa kaybolur.

Tek gerçek kaynak diskteki zincirdir. Bir iş, günlüğe yazılmadıysa yapılmamıştır —
ajanın kendi transkripti, hafızası veya "tamamlandı" beyanı bunun yerine geçmez.

Zincirin ikinci işlevi güvendir: geriye dönük düzenlenemeyen bir kayıt, iyimser
öz-raporlamayı imkânsız kılar. Bir iddia zincirde yoksa sonradan "zaten yapmıştım"
denemez; varsa da tarihi, sahibi ve o anki gerekçesi sabittir.

## Fiziksel biçim

Tek bir append-only JSONL dosyası. Her satır bir girdi, her girdi bir öncekinin
hash'ini taşır.

Zorunlu alanlar:

```
timestamp, run_id, sequence, agent_id, model, role,
action_type, summary, prev_hash, entry_hash
```

Hash sözleşmesi (değiştirilemez — değişirse tüm geçmiş doğrulanamaz hale gelir):

```
kanonik   = json.dumps(entry_hash_HARİÇ_girdi, ensure_ascii=False,
                       sort_keys=True, separators=(",", ":"))
entry_hash = sha256(kanonik.encode("utf-8")).hexdigest()
```

- `prev_hash` girdinin İÇİNDEDİR, yani kanonik forma dahildir. Bir girdiyi sonradan
  düzenlemek, ondan sonraki tüm hash'leri geçersiz kılar.
- İlk girdide `prev_hash = "GENESIS"`.
- `sequence` 1'den başlar, monoton artar. Atlama = bulgu.

## Girdi tipleri

| `action_type` | Ne zaman | Zorunlu ek alanlar |
|---|---|---|
| `INIT` | Yeni bir run başlarken, bir kez | `run_id`, hedef özeti |
| `ACTION_INTENT` | Her anlamlı aşamadan ÖNCE | kapsam, sahip, sahiplenilen dosyalar, gerekçe, kabul kapıları, sonraki tam eylem |
| `ACTION_RESULT` | Aynı aşamadan HEMEN SONRA | değişen dosyalar, çalıştırılan komutlar, sonuç, sapmalar, inisiyatif gerekçesi, kalan iş |
| `DECISION` | Bir ilkeyi/mimariyi/kapsamı değiştiren karar alındığında | karar, gerekçe, reddedilen alternatifler, etkilenen ilke |
| `HANDOFF` | İş bir başkasına geçerken | devir sebebi, sonraki sahip, devam noktası |

`ACTION_INTENT` ve `ACTION_RESULT` **çift** olarak düşünülür. Açık kalmış bir
INTENT, o aşamanın yarım kaldığının kanıtıdır ve resume'da ilk bakılacak yerdir.

### ACTION_INTENT şablonu

```json
{"action_type":"ACTION_INTENT",
 "summary":"<tek cümle: ne yapılacak>",
 "kapsam":"<sınırlar: neye dokunulacak, neye dokunulmayacak>",
 "sahip":"<ajan/oturum kimliği>",
 "sahiplenilen_dosyalar":["<yol>","<yol>"],
 "gerekce":"<bu iş hangi hedefe hizmet ediyor>",
 "kabul_kapilari":["<komut> → <beklenen sonuç>","<komut> → <beklenen sonuç>"],
 "sonraki_tam_eylem":"<çalıştırılacak tek komut / atılacak tek adım>"}
```

`kabul_kapilari` yazılmadan işe başlanmaz. Kapılar önceden yazılmazsa sonuç
"başarılı" ilan edilirken kriter geriye dönük olarak sonuca uydurulur — bu,
öz-raporlamanın en sık çürüdüğü yerdir.

### ACTION_RESULT şablonu

```json
{"action_type":"ACTION_RESULT",
 "summary":"<tek cümle: ne oldu>",
 "degisen_dosyalar":["<yol>","<yol>"],
 "komutlar":["<komut> → <ham sonuç özeti: sayı/durum>"],
 "sonuc":"PASS|PARTIAL|BLOCKED|FAIL",
 "sapmalar":"<INTENT'ten ne farklı yapıldı ve neden>",
 "inisiyatif_gerekcesi":"<istenmeyen ama yapılan iş varsa neden yapıldı>",
 "kalan_is":"<kapanmayan ne var>"}
```

`sonuc` alanında dürüstlük pazarlık konusu değildir:

- **PASS** — tüm kabul kapıları geçildi.
- **PARTIAL** — bir kısmı geçildi; hangisinin geçmediği `kalan_is`'te adıyla yazılır.
- **BLOCKED** — dış koşul (kullanıcı adımı, kurulum, erişim) olmadan kapanamaz.
- **FAIL** — geçilemedi.

PARTIAL'ı PASS yazmak, zincirin tüm değerini yok eder. Bir kapı sağlanamadığında
doğru davranış kapıyı gevşetmek değil, PARTIAL yazıp sebebi kaydetmektir.

### DECISION şablonu

```json
{"action_type":"DECISION",
 "summary":"<kararın tek cümlesi>",
 "karar":"<ne yapılacak / ne yapılmayacak>",
 "gerekce":"<neden>",
 "reddedilen_alternatifler":["<alternatif> — <ret sebebi>"],
 "etkilenen_ilke":"<hangi mimari ilke/ADR bundan etkilenir>"}
```

Bir ilkeyi değiştiren her karar buraya yazılır. Aksi halde altı ay sonra kimse
kuralın neden böyle olduğunu bilemez ve kural sessizce aşındırılır.

## Fail-closed yazma kapıları

Günlüğe yazan araç şu sırayı uygulamalıdır. Her adım başarısızsa **hiçbir şey
yazılmaz** — bozuk zincirin üstüne sessizce eklenmez:

1. **Şema doğrulaması** — zorunlu alanlar ve tipleri.
2. **Gizlilik taraması** — girdinin tüm string alanları hassas desenlere karşı
   taranır; eşleşme varsa yazma reddedilir (bkz. `kz-gizlilik`). Bu kapı,
   diff taramasından **daha katıdır**: günlük geriye dönük düzenlenemediği için
   "yakınında KURGU etiketi var" türü muafiyet burada geçersizdir.
3. **Mevcut zincirin doğrulanması** — hedef dosya önce baştan sona doğrulanır;
   kopuk zincir, yarım son satır veya şema hatası varsa append reddedilir.
4. **Yazma sonrası fsync** — kayıt fiziksel olarak diske inmeden fonksiyon dönmez.
5. **Doğrulayıcı asla onarmaz** — yalnız bulgu raporlar (bozuk kuyruk dahil).
   Sessiz onarım, zincirin kanıt değerini bitirir.

## Checkpoint ve resume

Zincir tam geçmiştir; checkpoint ise **hızlı devam** için tutulan atomik anlık
görüntüdür: son sequence, son entry_hash, aktif aşama, aktif sahip, açık kapılar.

Oturum düştüğünde / bağlam sıkıştığında / yeni oturumda sıra:

1. Checkpoint'i oku (nerede kalındı).
2. Zinciri doğrula (`validate`) — checkpoint'in iddia ettiği sequence/hash ile
   zincirin gerçeği uyuşuyor mu.
3. Sürüm kontrol sistemiyle uzlaştır: HEAD ve kirli çalışma ağacı, günlüğün
   söylediği durumla tutarlı mı.
4. Açık kalmış `ACTION_INTENT` var mı — varsa o aşama yarımdır.
5. Devam kararını **yeni bir girdi olarak** yaz (ör. `RESUME_DECISION`): neden
   duruldu, nereden devam ediliyor. Sessiz devam, zincirde açıklanamayan bir
   boşluk bırakır.

## Kullanım

Referans CLI: `scripts/kanit_journal.py`.

```
kanit_journal.py init            --run-id <R> --agent-id <A> --model <M> --role <rol> --summary "<...>"
kanit_journal.py intent          --run-id <R> --agent-id <A> ... --field kapsam=... --field kabul_kapilari='[...]'
kanit_journal.py result          --run-id <R> --agent-id <A> ... --field sonuc=PARTIAL --field kalan_is=...
kanit_journal.py decision        ... --field karar=... --field gerekce=...
kanit_journal.py handoff         ... --field devir_sebebi=... --field sonraki_sahip=...
kanit_journal.py checkpoint      --journal <yol> --out <checkpoint.json>
kanit_journal.py validate        --journal <yol>
kanit_journal.py resume-summary  --journal <yol>
```

Çıkış kodu: başarıda 0; şema/zincir/gizlilik hatasında veya IO hatasında 1.
Günlük yazılamadıysa veya doğrulanamadıysa **asla sessizce 0 dönmez**.

Betik kurulu değilse yukarıdaki JSONL sözleşmesi doğrudan uygulanır — biçim
otoritesi betik değil, sözleşmedir.

## Çok ajanlı kullanım

- Her ajanın kendi günlük dosyası olur; ayrıca **tek bir kanonik koordinasyon
  günlüğü** tutulur. Aşama sınırları, sahiplik devirleri ve kararlar kanonik
  günlüğe yazılır.
- **Dosya sahipliği çakışması yasaktır**: `ACTION_INTENT`'teki
  `sahiplenilen_dosyalar` aynı anda iki ajanda görünüyorsa iş başlamaz.
- Bir alt ajanın döndürdüğü metin kanıt değildir. Alt ajan bir şey yaptıysa,
  o iş için de INTENT/RESULT çifti diske düşer.

## Anti-desenler

| Anti-desen | Neden yanlış |
|---|---|
| Sohbette "yaptım, çalışıyor" demek | Kanıt değil; bir sonraki oturum bunu göremez |
| Günlüğe yazmadan kod değiştirmek | Değişikliğin gerekçesi ve kabul kapısı kaybolur |
| Turu rapor yazmadan kapatmak | Bkz. `kz-artefakt` — aşama fiziksel çıktı bırakmalı |
| INTENT'i işten SONRA yazmak | Kabul kapıları sonuca uydurulur; kapı olmaktan çıkar |
| PARTIAL'ı PASS yazmak | Zincirin tek değeri dürüstlüğüdür |
| Bozuk zinciri "düzeltmek" | Doğrulayıcı raporlar, onarmaz; onarım kanıtı yok eder |
| Ham hassas veriyi summary'ye koymak | Geri alınamaz; zincir silinemez (bkz. `kz-gizlilik`) |
| Devir belgesini günlüğün önünde yazmak | Bayat devam noktası ilan eder (bkz. `kz-devir`) |

## İlgili parçalar

- `kz-gizlilik` — günlüğe yazmadan önceki zorunlu tarama kapısı.
- `kz-artefakt` — aşama sonunda üretilecek insan-okunur rapor ve envanter kalıbı.
- `kz-denetim` — günlükteki iddiaların bağımsız yeniden ölçümü.
- `kz-devir` — zincirin son sequence/hash'ini taşıyan kapanış belgesi.
