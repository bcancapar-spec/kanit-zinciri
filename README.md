# kanıt-zinciri

**Her aşama diske kanıt bırakır. Hiçbir şey sessizce geçmez. Her iddia ölçümle doğrulanır.**

Uzun soluklu, çok oturumlu, çok ajanlı ve hata maliyeti yüksek projeler için bir çalışma
metodolojisi. Bağlam sıkıştığında, oturum düştüğünde, kullanım limiti geldiğinde veya iş
başka bir modele/kişiye devredildiğinde — çalışmanın nerede kaldığı ve **neyin gerçekten
doğrulandığı** diskten okunabilir kalır.

## Neden

Yapay zekâ destekli uzun projelerde tekrar eden dört arıza vardır:

1. **Sohbet kanıt değildir.** Bağlam özetlenir, oturum kapanır, model değişir. "Yaptım"
   demek, yapıldığının kaydı değildir.
2. **İddialar birikir, ölçüm birikmez.** Bir turda söylenen "şu modül hazır" ifadesi,
   sonraki turlarda doğrulanmadan gerçek muamelesi görür ve yanlış kararların temeli olur.
3. **Hassas veri sızıntısı sessizdir.** Bir log satırı, bir hata mesajı, bir örnek fixture
   fark edilmeden dışarı çıkar. Fark edildiğinde geç olur.
4. **Devir bayat olur.** Devir belgesi işin ortasında yazılırsa, devralan yanlış bir devam
   noktasına bakar.

Bu plugin dördüne de yapısal cevap verir: zincirli günlük, bağımsız denetim, fail-closed
gizlilik kapısı ve en-son-üretilen devir belgesi.

## Kaynak

Bu metodoloji teorik değildir. Türkiye'nin ulusal yargı portalıyla çalışan, gerçek dava
verisi taşıyan, çok aylık ve çok ajanlı bir üretim projesinden damıtıldı. Orada
400'den fazla hash-zincirli günlük girdisi, onlarca tur raporu ve birden çok bağımsız
denetim turu birikti — bu paket o pratiğin alan-bağımsız hâlidir.

Denetim turunun işe yaradığının somut kanıtı: bir turda üretilen analiz raporunun iki
iddiası bağımsız ölçümle **çürütüldü** ve yol haritasından, mimariye zarar verecek üç madde
çıkarıldı. O iddialar kabul edilseydi, yanlış bir yöne haftalarca emek gidecekti.

## İçerik

### Skill'ler

| Skill | Ne zaman devreye girer |
|---|---|
| **`kz-journal`** | Her anlamlı aşamanın öncesi ve sonrası. Çekirdek disiplin. |
| **`kz-gizlilik`** | Bir çıktı dışarı gitmeden, bir tur kapanmadan önce. |
| **`kz-denetim`** | Bir faz kapanırken, mimari karar öncesi, rapor teslim edilmeden. |
| **`kz-artefakt`** | Tur sonunda rapor/envanter üretirken. |
| **`kz-devir`** | Oturum bitiminde, limit geldiğinde, devrederken. |

### Agent'lar

| Agent | Rolü |
|---|---|
| `kz-gizlilik-denetcisi` | Salt-okunur hassas veri taraması; FAIL/PASS raporlar, kod düzeltmez. |
| `kz-kanit-toplayici` | Bağımsız denetim öncesi kanıt paketi hazırlar. |
| `kz-rapor-katibi` | Tur raporunu maskelenmiş özetten yazar. |
| `kz-dongusu` | Kod değişikliği + derleme/sözdizimi + hedefli test döngüsünü tek görevde kapatır. |

### Script'ler

| Script | İşlev |
|---|---|
| `scripts/kanit_journal.py` | Hash-zincirli günlük CLI: `init`/`intent`/`result`/`decision`/`handoff`/`checkpoint`/`validate`/`resume-summary` |
| `scripts/hassas_tarama.py` | Hassas veri taraması. İhlalde **ham değeri yazdırmaz** — yalnız dosya/satır/kural/uzunluk. |
| `scripts/kur.ps1` | Kurulum yardımcısı; pre-commit kancası kurulum komutunu önerir. |

Script'ler **yalnız Python standart kütüphanesini** kullanır. Bağımlılık yok, ağ erişimi yok.

### Şemalar

`schemas/` altında: hassas veri desenleri, günlük girdisi ve checkpoint için JSON Schema.

## Kurulum

```bash
claude plugin marketplace add bcancapar-spec/kanit-zinciri
```

```bash
claude plugin install kanit-zinciri@kanit-zinciri
```

## Hızlı başlangıç

Bir iş turuna başlarken niyeti yaz:

```bash
python scripts/kanit_journal.py intent --journal docs/journal.jsonl \
  --run-id proje-1 --agent-id ben --model <model> --role executor \
  --summary "X modülüne zaman aşımı ekle" \
  --field kabul_kapilari="[hedefli test PASS, tam suite regresyonsuz, tarama temiz]"
```

İşi yap, sonra sonucu yaz:

```bash
python scripts/kanit_journal.py result --journal docs/journal.jsonl \
  --run-id proje-1 --agent-id ben --model <model> --role executor \
  --summary "Zaman aşımı eklendi" --field result=PASS \
  --field commands="[pytest 1109 passed, cargo test 8/8]"
```

Zinciri doğrula:

```bash
python scripts/kanit_journal.py validate --journal docs/journal.jsonl
```

## Temel kurallar

- **Sohbet, ajan transkripti ve hafıza tamamlanma kanıtı değildir.** Kanıt diskteki
  artefakttır.
- **Denetleyen, denetlenen işi yapmamış olmalıdır.** Kendi işini onaylamak denetim değildir.
- **Şüphede dur.** Gizlilik kapısı fail-open değil fail-closed çalışır.
- **Çürütülen iddia silinmez, geri çekilir ve izi bırakılır.** Neyin neden yanlış olduğu da
  kayıttır.
- **Devir belgesi en son üretilir.** Erken üretilen belge bayat bir devam noktası ilan eder.

## Lisans

MIT.
