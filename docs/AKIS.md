# Akış haritası

Bu belge, `kanit-zinciri` metodolojisinin parçalarının birbirine nasıl bağlandığını gösterir.
Skill'ler tek tek okunabilir; buradaki şey **sıra** ve **kapılar**.

## 1. Bir turun anatomisi

```mermaid
flowchart TD
    A[Tur başlar] --> B[kz-journal: ACTION_INTENT]
    B --> B1{Kapsam, sahip,<br/>dokunulacak dosyalar,<br/>kabul kapıları yazıldı mı?}
    B1 -->|hayır| B
    B1 -->|evet| C[Taban çizgisi ölçümü]
    C --> D[İŞ: kod / analiz / tasarım]
    D --> E[Hedefli doğrulama]
    E --> F{Kabul kapıları<br/>geçti mi?}
    F -->|hayır| D
    F -->|evet| G[kz-gizlilik: hassas veri taraması]
    G --> H{Temiz mi?}
    H -->|hayır| G1[Maskele veya gerekçeli waiver] --> G
    H -->|evet| I[kz-artefakt: tur raporu]
    I --> J[kz-journal: ACTION_RESULT]
    J --> K[checkpoint güncelle]
    K --> L{Faz kapanıyor mu?}
    L -->|hayır| M[Tur biter]
    L -->|evet| N[kz-denetim: bağımsız doğrulama]
    N --> O{İddialar<br/>ölçümle tutuyor mu?}
    O -->|hayır| P[Raporda GERİ ÇEK,<br/>izi bırak] --> N
    O -->|evet| Q[kz-devir: devir belgesi]
    Q --> M
```

**Kritik kapılar:** `ACTION_INTENT` yazılmadan işe başlanmaz; gizlilik taraması geçilmeden
rapor yazılmaz; rapor yazılmadan `ACTION_RESULT` girilmez; denetim geçilmeden faz kapanmaz;
devir belgesi **en son** üretilir.

## 2. Kanıt zinciri

Günlük append-only bir JSONL'dir ve her girdi bir öncekine hash ile bağlanır:

```mermaid
flowchart LR
    G0["seq 1<br/>INIT<br/>prev: null"] --> G1["seq 2<br/>ACTION_INTENT<br/>prev: hash(1)"]
    G1 --> G2["seq 3<br/>ACTION_RESULT<br/>prev: hash(2)"]
    G2 --> G3["seq 4<br/>DECISION<br/>prev: hash(3)"]
    G3 --> G4["seq 5<br/>HANDOFF<br/>prev: hash(4)"]
    G4 -.->|checkpoint| CP[("checkpoint.json<br/>last_sequence: 5<br/>last_entry_hash")]
```

Bir girdiyi sonradan değiştirmek veya silmek zinciri kırar; `validate` bunu yakalar.
Checkpoint zincirin ucunu işaretler — oturum düştüğünde devam noktası buradan okunur.

## 3. Rollerin ayrımı

```mermaid
flowchart TD
    subgraph Y[Yürüten]
        Y1[İşi yapar]
        Y2[ACTION_INTENT / RESULT yazar]
        Y3[Tur raporunu üretir]
    end
    subgraph D[Denetleyen — AYRI oturum/ajan]
        D1[İddiaları YENİDEN ölçer]
        D2[iddia → ölçüm → hüküm]
        D3[Üretim kodu DEĞİŞTİRMEZ]
    end
    subgraph K[Kapılar — otomatik]
        K1[hassas_tarama.py]
        K2[pre-commit kancası]
        K3[test taban çizgisi]
    end
    Y3 --> D1
    D2 --> Y3
    Y1 --> K1
    K1 --> K2
```

**Bağımsızlık şartı:** denetleyen, denetlediği işi yapmamış olmalıdır. Kendi işini onaylamak
denetim değildir — bu kural olmadan denetim turu bir tekrar okumaya dönüşür.

## 4. Hassas veri kapısı

```mermaid
flowchart TD
    A[Çıktı üretildi] --> B[Katman A:<br/>deterministik desen taraması]
    B --> C{Eşleşme var mı?}
    C -->|hayır| G[Geçir]
    C -->|evet| D[Katman B:<br/>eşleme tabanlı maskeleme]
    D --> E{Eşlenemeyen<br/>hassas aralık var mı?}
    E -->|evet| F[BLOKLA — fail-closed]
    E -->|hayır| G
    F --> H[Gerekçeli waiver<br/>veya düzeltme]
    H --> B
```

**Fail-closed:** şüphe hâlinde geçirmek değil, durdurmak. Bir sızıntı geri alınamaz; bir
gecikme alınabilir.

Raporlama kuralı: ihlal bildiriminde **ham değer asla yazdırılmaz** — yalnız dosya, satır,
kural adı ve uzunluk. Aksi hâlde tarama raporunun kendisi sızıntı olur.

## 5. Devir zinciri

```mermaid
flowchart LR
    A[Oturum 1] -->|HANDOFF girdisi<br/>+ devir belgesi| B[Oturum 2]
    B -->|HANDOFF| C[Oturum 3]
    C -->|HANDOFF| D[...]
    A -.->|journal + checkpoint| J[(Tek gerçek kaynak:<br/>diskteki zincir)]
    B -.-> J
    C -.-> J
```

Devralan, önceki oturumun sohbetini okumaz — **zinciri** okur. Devir belgesi son journal
sequence'ini, VCS HEAD'ini, açık gereksinimleri ve **tek bir exact sonraki komutu** taşır.

## 6. Anti-desenler

| Anti-desen | Neden yanlış |
|---|---|
| Sohbette "yaptım" demek | Sohbet kanıt değildir; özetlenir, kaybolur |
| Journal'a yazmadan kod değiştirmek | Değişikliğin gerekçesi ve kabul kapısı kayıtsız kalır |
| Kendi işini denetlemek | Aynı kör noktalar tekrar eder |
| Çürütülen iddiayı silmek | Neyin neden yanlış olduğu da kayıttır; silinirse tekrar yapılır |
| Devir belgesini erken yazmak | Bayat bir devam noktası ilan eder |
| Taramayı "geçici olarak" kapatmak | Geçici kapatma kalıcı olur; waiver mekanizması bunun içindir |
| Ham değeri hata mesajına koymak | Tarama raporu sızıntı kaynağına dönüşür |
