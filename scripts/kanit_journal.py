#!/usr/bin/env python
"""kanit_journal.py - append-only, hash-zincirli kanit journal'i (Kanit Zinciri eklentisi).

Amac: cok-ajanli/cok-oturumlu calismada her asamanin FIZIKSEL bir iz birakmasi. Sohbet
gecmisi, ajan transkripti veya hafiza ASLA tamamlanma kaniti degildir; kanit diskteki
degistirilemez zincirdir.

Alt komutlar:
    init             yeni bir journal baslatir (sequence=1, prev_hash=GENESIS)
    intent           bir eylem ONCESI niyet kaydi (ACTION_INTENT)
    result           eylem SONRASI sonuc kaydi (ACTION_RESULT)
    decision         gerekceli karar kaydi (DECISION; --decision + --why zorunlu)
    handoff          devir kaydi (ASSIGNMENT; --next-owner zorunlu)
    checkpoint       journal'in dogrulanmis son durumundan atomik anlik-goruntu yazar
    validate         zinciri bastan sona dogrular (silmez/onarmaz - yalniz raporlar)
    resume-summary   kesintiden sonra devam icin ozet cikarir (yarim eylem tespiti dahil)

Kullanim ornekleri:
    kanit_journal.py init --agent-id ajan-x --run-id RUN-1 --model <model> --role executor \\
        --summary "Tur baslatildi"
    kanit_journal.py intent --agent-id ajan-x --run-id RUN-1 --model <model> --role executor \\
        --summary "X modulu degistirilecek" --field task_id=T-001
    kanit_journal.py validate --journal docs/kanit-zinciri/ajan-x.jsonl
    kanit_journal.py resume-summary --journal docs/kanit-zinciri/ajan-x.jsonl

Journal yolu verilmezse varsayilan: <KANIT_JOURNAL_DIZINI ortam degiskeni ya da
./docs/kanit-zinciri>/<agent-id>.jsonl. Yol CALISMA DIZININE goredir (script'in kendi
konumuna DEGIL) - eklenti baska bir projeye kurulduğunda journal o projede kalir.

HASH-ZINCIRI SOZLESMESI (degistirilemez):

    kanonik = json.dumps(entry_hash_HARIC_girdi, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"))
    entry_hash = sha256(kanonik.encode("utf-8")).hexdigest()

`prev_hash` girdinin ICINDEDIR (kanonik forma dahildir); ilk girdide "GENESIS"; `sequence`
1'den baslar ve tam bir artar. Diske yazilan satir da AYNI kanonik formu kullanir (tek kaynak).

FAIL-CLOSED ILKELERI:
  1. Append ONCESI zorunlu alan/tip semasi dogrulanir (SemaHatasi).
  2. Append ONCESI girdinin TUM string alanlari (prev_hash/entry_hash HARIC - asagidaki
     _REDAKSIYON_DISI_ALANLAR notuna bak) bariz sir desenlerine karsi taranir; eslesme varsa
     GizlilikHatasi - HICBIR SEY yazilmaz ve HAM DEGER hicbir hata mesajinda gorunmez
     (yalniz alan yolu + kural adi + eslesme uzunlugu).
  3. Append ONCESI hedef journal dogrulanir; herhangi bir bulgu varsa (bozuk zincir, yarim
     son satir, sema hatasi) append REDDEDILIR - bozuk zincirin uzerine sessizce yazilmaz.
  4. Append SONRASI flush() + os.fsync() - yazi diske GERCEKTEN inmeden fonksiyon donmez.
  5. validate SILME/SESSIZ ONARIM yapmaz - yalniz bulgu RAPORLAR (yarim kuyruk dahil).
  6. Herhangi bir hata cikis kodunu 1 yapar; basarisiz bir islem ASLA sessizce 0 donmez.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

GENESIS = "GENESIS"

ZORUNLU_ALANLAR: tuple[str, ...] = (
    "timestamp",
    "run_id",
    "sequence",
    "agent_id",
    "model",
    "role",
    "action_type",
    "summary",
    "prev_hash",
    "entry_hash",
)

# tip kontrolu string bekleyen alanlar (sequence ayri: int)
_STR_ALANLAR: tuple[str, ...] = tuple(a for a in ZORUNLU_ALANLAR if a != "sequence")

EYLEM_INIT = "JOURNAL_INIT"
EYLEM_INTENT = "ACTION_INTENT"
EYLEM_RESULT = "ACTION_RESULT"
EYLEM_HANDOFF = "ASSIGNMENT"
EYLEM_DECISION = "DECISION"

# Gizlilik taramasindan ACIKCA HARIC tutulan alanlar: bunlar sistem uretimi sha256 hex
# degerleridir, kullanici girdisi DEGILDIR. 64 karakterlik bir hex dizisinde 11 ardisik
# SADECE-RAKAM alt-dizisi (kimlik-no deseni) sansa bagli olarak ORTAYA CIKAR (bir hex
# karakterin rakam olma sansi 10/16; 64 pozisyon boyunca birikmis olasilik kucumsenemez).
# Taramaya dahil edilirse kapi SISTEMATIK yanlis-pozitif uretip journal'i kullanilamaz hale
# getirir - bu PII degil, saf hash gurultusudur.
_REDAKSIYON_DISI_ALANLAR = frozenset({"prev_hash", "entry_hash"})

# Bariz sir/PII desenleri - KASITLI OLARAK KISA. Journal geriye donuk DUZENLENEMEYEN bir
# zincire yazar; buradaki kapi bir diff tarayicisindan (scripts/hassas_tarama.py) DAHA
# SIKIDIR: konumdan/etiketten bagimsizdir, "KURGU yazdim" turu bir kacis penceresi YOKTUR.
# Daha genis kural seti gerekiyorsa --desenler ile schemas/hassas-desenler.json verilebilir.
_BARIZ_SIR_DESENLERI: tuple[tuple[str, str], ...] = (
    ("ulusal_kimlik_no_adayi", r"\b[1-9]\d{10}\b"),
    ("private_key_blogu", r"BEGIN\s+(?:[A-Z0-9]+\s+)*PRIVATE KEY"),
    (
        "bilinen_anahtar_oneki",
        r"\b(sk-|AKIA|ghp_|gho_|ghs_|github_pat_|xox[baprs]-|AIza|glpat-|ya29\.)"
        r"[A-Za-z0-9_\-]{8,}",
    ),
    ("uzun_base64_blok", r"[A-Za-z0-9+/]{200,}={0,2}"),
    (
        "gizli_atama",
        r"(?i)\b(?:password|passwd|parola|api[_-]?key|apikey|secret|token|pin)\b"
        r"\s*[:=]\s*[\"'][^\"']{6,}[\"']",
    ),
    ("gomulu_belge_izi", r"(?:%PDF-|JVBERi0)"),  # gizlilik-allow:gomulu_belge_izi:desen tanimi - kuralin kendisi, veri degil
)


# ── hatalar ──────────────────────────────────────────────────────────────────────────────


class JournalHatasi(Exception):
    """Tum journal hatalarinin ortak taban sinifi. FAIL-CLOSED: her alt-sinif islemi TAMAMEN
    durdurur - kismi yazma veya sessiz atlama YOKTUR."""


class SemaHatasi(JournalHatasi):
    """Yazilacak girdide zorunlu alan eksik veya tip yanlis (yazim yolunda, append ONCESI)."""


class ZincirHatasi(JournalHatasi):
    """Hedef journal zaten bozuk VEYA zaten baslatilmis oldugu icin islem reddedildi."""


class GizlilikHatasi(JournalHatasi):
    """Girdi metni bariz bir sir/PII deseniyle eslesti - append reddedildi. HAM DEGER bu
    hatanin mesajinda ASLA yer almaz (yalniz alan yolu + kural adi + eslesme uzunlugu)."""


# ── kanonik JSON + hash ──────────────────────────────────────────────────────────────────


def kanonik_json(girdi: dict[str, Any]) -> str:
    """Sozlesme: sort_keys=True, ensure_ascii=False, separators=(",", ":"). Hem entry_hash
    hesabinda HEM de diske yazilan satirda kullanilir - iki ayri bicim tutmak, ileride
    birbirinden sapan iki gercek uretir."""
    return json.dumps(dict(girdi), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def entry_hash_hesapla(girdi_hashsiz: dict[str, Any]) -> str:
    """entry_hash HENUZ eklenmemis bir girdiden sha256 hex hesaplar. `entry_hash` anahtari
    zaten varsa ValueError - kendi kendine referans veren bir hash sessizce uretilmemeli."""
    if "entry_hash" in girdi_hashsiz:
        raise ValueError("girdi 'entry_hash' alanini ICERMEMELI (self-reference onlenir)")
    return hashlib.sha256(kanonik_json(girdi_hashsiz).encode("utf-8")).hexdigest()


def simdi_iso() -> str:
    """Yerel saat diliminde, saniye hassasiyetinde, ofset dahil ISO-8601. Locale'e bagli
    strftime bicimleri KULLANILMAZ - cikti her platformda ayni olmali."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


# ── gizlilik kapisi ──────────────────────────────────────────────────────────────────────


def desenleri_derle(spec_yolu: str | Path | None = None) -> list[tuple[str, re.Pattern[str]]]:
    """Bariz sir desenlerini derler. `spec_yolu` verilirse o JSON'un `icerik_kurallari`
    listesindeki kurallar da EKLENIR (yerine gecmez - dahili set hicbir zaman zayiflatilamaz).
    Spec verilmis ama okunamiyorsa GizlilikHatasi: guvenligi DOGRULAYAMIYORSAK yazmayiz."""
    desenler = [(ad, re.compile(kalip)) for ad, kalip in _BARIZ_SIR_DESENLERI]
    if spec_yolu is None:
        return desenler
    yol = Path(spec_yolu)
    try:
        with yol.open("r", encoding="utf-8") as f:
            spec = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        raise GizlilikHatasi(
            f"gizlilik desen spec'i yuklenemedi (fail-closed, yazma reddedildi): {yol} - {exc}"
        ) from exc
    mevcut = {ad for ad, _ in desenler}
    for kural in spec.get("icerik_kurallari", []):
        try:
            ad, kalip = kural["ad"], kural["regex"]
        except (KeyError, TypeError) as exc:
            raise GizlilikHatasi(f"gizlilik kural semasi gecersiz: {yol}") from exc
        if ad in mevcut:
            continue
        try:
            desenler.append((ad, re.compile(kalip)))
        except re.error as exc:
            raise GizlilikHatasi(f"gizlilik kurali derlenemedi: kural={ad}") from exc
    return desenler


def _metin_alanlari(deger: Any, yol: str) -> Iterator[tuple[str, str]]:
    """Girdi icindeki (ic ice dict/list DAHIL) tum string degerlerini (alan_yolu, metin)
    olarak gezer - serbest alanlardaki listeler de (files_changed, tests vb.) taranir."""
    if isinstance(deger, str):
        yield yol, deger
    elif isinstance(deger, dict):
        for k, v in deger.items():
            yield from _metin_alanlari(v, f"{yol}.{k}")
    elif isinstance(deger, (list, tuple)):
        for i, v in enumerate(deger):
            yield from _metin_alanlari(v, f"{yol}[{i}]")


def gizlilik_kapisindan_gecir(
    girdi: dict[str, Any], desenler: list[tuple[str, re.Pattern[str]]] | None = None
) -> None:
    """Girdideki (prev_hash/entry_hash HARIC) TUM string degerleri desenlere karsi tarar.
    Eslesme varsa GizlilikHatasi FIRLATIR (fail-closed, konumdan/etiketten bagimsiz).
    HAM DEGER hicbir mesajda YER ALMAZ - yalniz alan yolu, kural adi ve eslesme UZUNLUGU."""
    aktif = desenler if desenler is not None else desenleri_derle()
    for alan, deger in girdi.items():
        if alan in _REDAKSIYON_DISI_ALANLAR:
            continue
        for yol, metin in _metin_alanlari(deger, alan):
            for kural_adi, desen in aktif:
                eslesme = desen.search(metin)
                if eslesme:
                    raise GizlilikHatasi(
                        "gizlilik kapisi reddetti (fail-closed): "
                        f"alan={yol} kural={kural_adi} "
                        f"eslesme_uzunlugu={len(eslesme.group(0))} "
                        "(HAM DEGER YAZILMADI, onizleme yok)"
                    )


# ── satir bolme (yarim satir / CRLF toleransli) ─────────────────────────────────────────


def _kayitlara_bol(ham: bytes) -> tuple[list[str], str | None, bool]:
    """Ham baytlari TAM satirlara ve (varsa) YARIM son satira ayirir. CRLF toleransli okur;
    bu modulun kendi yazicisi HER ZAMAN LF ile biter, dolayisiyla '\\n' ile bitmeyen bir
    kuyruk bir KESINTI (crash/yarim yazma) isaretidir - silinmez, RAPORLANIR.

    Doner: (tam_satirlar, yarim_satir_veya_None, kodlama_hatasi_var_mi)."""
    if not ham:
        return [], None, False

    kodlama_hatali = False
    try:
        metin = ham.decode("utf-8")
    except UnicodeDecodeError:
        kodlama_hatali = True
        metin = ham.decode("utf-8", errors="replace")

    parcalar = metin.split("\n")
    if parcalar and parcalar[-1] == "":
        parcalar.pop()
        yarim: str | None = None
    else:
        yarim = parcalar.pop() if parcalar else None

    def _cr_temizle(s: str) -> str:
        return s[:-1] if s.endswith("\r") else s

    parcalar = [_cr_temizle(p) for p in parcalar]
    if yarim is not None:
        yarim = _cr_temizle(yarim)
        if yarim == "":
            yarim = None
    return parcalar, yarim, kodlama_hatali


# ── dogrulama ────────────────────────────────────────────────────────────────────────────


class Bulgu:
    """Tek bir dogrulama bulgusu. `tur`: PARSE_ERROR | SCHEMA_ERROR | SEQUENCE_ERROR |
    CHAIN_ERROR | HASH_ERROR | CORRUPT_TAIL | ENCODING_ERROR | MISSING_FILE."""

    __slots__ = ("satir_no", "tur", "detay")

    def __init__(self, satir_no: int | None, tur: str, detay: str) -> None:
        self.satir_no = satir_no
        self.tur = tur
        self.detay = detay

    def to_dict(self) -> dict[str, Any]:
        return {"satir_no": self.satir_no, "tur": self.tur, "detay": self.detay}


class DogrulamaRaporu:
    """validate donus degeri. `ok`, bulgu listesinin BOS olmasiyla esdegerdir (yarim kuyruk
    DAHIL) - ama var olan tam satirlar yine de raporlanir, bilgi kaybi olmaz."""

    def __init__(
        self,
        yol: str,
        girdi_sayisi: int,
        bulgular: list[Bulgu],
        yarim_kuyruk: bool,
        son_sequence: int | None,
        son_hash: str | None,
        girdiler: list[dict[str, Any]],
    ) -> None:
        self.yol = yol
        self.girdi_sayisi = girdi_sayisi
        self.bulgular = bulgular
        self.yarim_kuyruk = yarim_kuyruk
        self.son_sequence = son_sequence
        self.son_hash = son_hash
        self.girdiler = girdiler

    @property
    def ok(self) -> bool:
        return not self.bulgular

    def to_dict(self) -> dict[str, Any]:
        return {
            "yol": self.yol,
            "ok": self.ok,
            "girdi_sayisi": self.girdi_sayisi,
            "yarim_kuyruk": self.yarim_kuyruk,
            "son_sequence": self.son_sequence,
            "son_entry_hash": self.son_hash,
            "bulgular": [b.to_dict() for b in self.bulgular],
        }


def _tip_hatali_alanlar(girdi: dict[str, Any]) -> list[str]:
    hatali = [a for a in _STR_ALANLAR if a in girdi and not isinstance(girdi[a], str)]
    if "sequence" in girdi:
        seq = girdi["sequence"]
        # bool, int'in alt sinifidir: True/False sessizce sequence sayilmamali.
        if isinstance(seq, bool) or not isinstance(seq, int):
            hatali.append("sequence")
    return hatali


def validate_journal(yol: str | Path) -> DogrulamaRaporu:
    """Journal'i uctan uca dogrular: sema (zorunlu alan/tip), sequence monotonlugu, prev_hash
    zincir tutarliligi, entry_hash butunlugu VE yarim yazilmis son satir tespiti. SILME/SESSIZ
    ONARIM YAPMAZ - yalniz raporlar. Dosya yoksa tek bir MISSING_FILE bulgusuyla doner."""
    p = Path(yol)
    if not p.exists():
        return DogrulamaRaporu(
            str(p), 0, [Bulgu(None, "MISSING_FILE", f"journal dosyasi yok: {p}")],
            False, None, None, [],
        )

    satirlar, yarim, kodlama_hatali = _kayitlara_bol(p.read_bytes())

    bulgular: list[Bulgu] = []
    if kodlama_hatali:
        bulgular.append(Bulgu(None, "ENCODING_ERROR", "dosya gecerli UTF-8 degil (olasi bozulma)"))

    yarim_kuyruk = yarim is not None
    if yarim_kuyruk and yarim is not None:
        bulgular.append(
            Bulgu(
                len(satirlar) + 1,
                "CORRUPT_TAIL",
                f"son satir yarim yazilmis (yeni satir ile bitmiyor, {len(yarim)} karakter) - "
                "SILINMEDI/ONARILMADI, yalniz raporlandi",
            )
        )

    beklenen_seq = 1
    beklenen_prev: Any = GENESIS
    son_sequence: int | None = None
    son_hash: str | None = None
    girdiler: list[dict[str, Any]] = []

    for i, ham_satir in enumerate(satirlar, start=1):
        if not ham_satir.strip():
            bulgular.append(Bulgu(i, "PARSE_ERROR", "bos satir"))
            continue
        try:
            girdi = json.loads(ham_satir)
        except json.JSONDecodeError as exc:
            bulgular.append(Bulgu(i, "PARSE_ERROR", f"JSON parse hatasi: {exc}"))
            continue
        if not isinstance(girdi, dict):
            bulgular.append(Bulgu(i, "PARSE_ERROR", "JSON nesnesi (obje) degil"))
            continue

        girdiler.append(girdi)

        eksik = [a for a in ZORUNLU_ALANLAR if a not in girdi]
        if eksik:
            bulgular.append(Bulgu(i, "SCHEMA_ERROR", f"eksik alan(lar): {', '.join(eksik)}"))
        hatali_tip = _tip_hatali_alanlar(girdi)
        if hatali_tip:
            bulgular.append(Bulgu(i, "SCHEMA_ERROR", f"hatali tip: {', '.join(hatali_tip)}"))

        if not all(a in girdi for a in ("sequence", "prev_hash", "entry_hash")):
            continue  # zincir alanlari eksik: sema bulgusu zaten yazildi, zincir hesabi anlamsiz

        seq = girdi["sequence"]
        if isinstance(seq, int) and not isinstance(seq, bool):
            if seq != beklenen_seq:
                bulgular.append(
                    Bulgu(i, "SEQUENCE_ERROR", f"beklenen sequence={beklenen_seq}, gelen={seq}")
                )
            beklenen_seq = seq + 1
            son_sequence = seq

        prev = girdi.get("prev_hash")
        if prev != beklenen_prev:
            bulgular.append(
                Bulgu(
                    i,
                    "CHAIN_ERROR",
                    f"beklenen prev_hash on-eki={str(beklenen_prev)[:12]}, "
                    f"gelen on-ek={str(prev)[:12]}",
                )
            )

        girdi_hash = girdi.get("entry_hash")
        hashsiz = {k: v for k, v in girdi.items() if k != "entry_hash"}
        yeniden = entry_hash_hesapla(hashsiz)
        if girdi_hash != yeniden:
            bulgular.append(
                Bulgu(i, "HASH_ERROR", "entry_hash icerikle uyusmuyor (olasi bozulma/degistirme)")
            )

        # Zincir, DISKTEKI hash uzerinden ilerler: boylece tek bozuk girdi tum kuyrugu
        # gecersiz gostermez, hata yerelde kalir.
        if isinstance(girdi_hash, str):
            beklenen_prev = girdi_hash
            son_hash = girdi_hash
        else:
            beklenen_prev = yeniden

    return DogrulamaRaporu(
        str(p), len(satirlar), bulgular, yarim_kuyruk, son_sequence, son_hash, girdiler
    )


# ── yazma (append) ───────────────────────────────────────────────────────────────────────


def _sonraki_zincir_durumu(p: Path) -> tuple[int, str]:
    """Var olan journal'dan bir sonraki (sequence, prev_hash) durumunu turetir. Dosya yok/bos
    ise (1, GENESIS). Aksi halde ONCE dogrulanir; herhangi bir bulgu varsa append FAIL-CLOSED
    REDDEDILIR - bozuk bir zincirin uzerine yeni girdi eklemek bozulmayi gizler."""
    if not p.exists() or p.stat().st_size == 0:
        return 1, GENESIS
    rapor = validate_journal(p)
    if rapor.bulgular:
        ilk_bes = "; ".join(f"{b.tur}@satir{b.satir_no}" for b in rapor.bulgular[:5])
        fazla = "..." if len(rapor.bulgular) > 5 else ""
        raise ZincirHatasi(
            f"journal bozuk/gecersiz - yazma fail-closed REDDEDILDI "
            f"({len(rapor.bulgular)} bulgu: {ilk_bes}{fazla}). "
            f"Once 'validate' ile inceleyin: {p}"
        )
    if rapor.girdi_sayisi == 0:
        return 1, GENESIS
    if rapor.son_sequence is None or rapor.son_hash is None:
        raise ZincirHatasi(f"journal son durumu turetilemedi (zincir alanlari eksik): {p}")
    return rapor.son_sequence + 1, rapor.son_hash


def _dosyaya_ekle(p: Path, satir: str) -> None:
    """Tek bir kanonik JSON satirini EKLER, sonra flush() + os.fsync(): fonksiyon donmeden once
    veri GERCEKTEN diske iner (kesinti aninda "yazdim sandim" durumu olusmaz). newline="\\n":
    Windows'un otomatik CRLF donusumu devre disi - cikti her platformda LF-only."""
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(p, "a", encoding="utf-8", newline="\n") as f:
            f.write(satir + "\n")
            f.flush()
            os.fsync(f.fileno())
    except OSError as exc:
        raise JournalHatasi(f"journal yazilamadi (fail-closed): {p} - {exc}") from exc


def append_entry(
    yol: str | Path,
    *,
    run_id: str,
    agent_id: str,
    model: str,
    role: str,
    action_type: str,
    summary: str,
    timestamp: str | None = None,
    ek_alanlar: dict[str, Any] | None = None,
    desenler: list[tuple[str, re.Pattern[str]]] | None = None,
) -> dict[str, Any]:
    """Genel yazma fonksiyonu - tum kayit turleri bunun uzerine kuruludur. Sira: (1) zincir
    durumu turetilir (bozuksa ZincirHatasi), (2) girdi kurulur, (3) sema/tip dogrulanir,
    (4) gizlilik kapisindan gecirilir, (5) entry_hash hesaplanir, (6) diske yazilir."""
    p = Path(yol)
    sequence, prev_hash = _sonraki_zincir_durumu(p)

    girdi: dict[str, Any] = {
        "timestamp": timestamp if timestamp is not None else simdi_iso(),
        "run_id": run_id,
        "sequence": sequence,
        "agent_id": agent_id,
        "model": model,
        "role": role,
        "action_type": action_type,
        "summary": summary,
        "prev_hash": prev_hash,
    }
    for k, v in (ek_alanlar or {}).items():
        if k in girdi or k == "entry_hash":
            raise SemaHatasi(f"ek alan cekirdek alanla catisiyor: {k!r}")
        girdi[k] = v

    eksik = [a for a in ZORUNLU_ALANLAR if a != "entry_hash" and a not in girdi]
    if eksik:
        raise SemaHatasi(f"zorunlu alan(lar) eksik: {', '.join(eksik)}")
    hatali_tip = _tip_hatali_alanlar(girdi)
    if hatali_tip:
        raise SemaHatasi(f"hatali tip: {', '.join(hatali_tip)}")

    gizlilik_kapisindan_gecir(girdi, desenler)

    girdi["entry_hash"] = entry_hash_hesapla(girdi)
    _dosyaya_ekle(p, kanonik_json(girdi))
    return girdi


def init_journal(yol: str | Path, **kw: Any) -> dict[str, Any]:
    """Yeni journal baslatir (sequence=1, prev_hash=GENESIS). Hedef dosya VAR ve BOS DEGILSE
    reddedilir - var olan bir zincirin uzerine yeniden init, gecmisi gorunmez kilardi."""
    p = Path(yol)
    if p.exists() and p.stat().st_size > 0:
        raise ZincirHatasi(f"journal zaten baslatilmis (dosya bos degil) - init REDDEDILDI: {p}")
    return append_entry(p, action_type=EYLEM_INIT, **kw)


# ── checkpoint ───────────────────────────────────────────────────────────────────────────


def _atomik_json_yaz(hedef: Path, veri: dict[str, Any]) -> None:
    """Gecici dosya (AYNI dizinde - ayni dosya sistemi garantisi) + fsync + os.replace ile
    ATOMIK yazma. Herhangi bir asamada hata olursa gecici dosya temizlenir ve hata yeniden
    firlatilir; hedef dosya YARIM durumda KALMAZ (os.replace Windows'ta da atomiktir)."""
    hedef.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_ad = tempfile.mkstemp(dir=str(hedef.parent), prefix=hedef.name + ".", suffix=".tmp")
    tmp_yol = Path(tmp_ad)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(veri, ensure_ascii=False, sort_keys=True, indent=2))
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_yol, hedef)
    except BaseException:
        try:
            tmp_yol.unlink()
        except OSError:
            pass
        raise


def build_checkpoint(journal_yolu: str | Path, ek: dict[str, Any] | None = None) -> dict[str, Any]:
    """Journal'in GUNCEL zincir durumundan checkpoint sozlugu kurar. Kaynak ONCE dogrulanir;
    bulgu varsa REDDEDILIR - bozuk bir journal uzerine "temiz" checkpoint ILAN EDILMEZ."""
    p = Path(journal_yolu)
    rapor = validate_journal(p)
    if rapor.bulgular:
        raise ZincirHatasi(
            f"journal gecersiz - checkpoint fail-closed REDDEDILDI "
            f"({len(rapor.bulgular)} bulgu): {p}"
        )
    veri: dict[str, Any] = {
        "journal_path": str(p),
        "entry_count": rapor.girdi_sayisi,
        "last_sequence": rapor.son_sequence,
        "last_entry_hash": rapor.son_hash,
        "updated_at": simdi_iso(),
    }
    for k, v in (ek or {}).items():
        if k in veri:
            raise ValueError(f"ek alan cekirdek checkpoint alaniyla catisiyor: {k!r}")
        veri[k] = v
    return veri


def write_checkpoint(
    checkpoint_yolu: str | Path, journal_yolu: str | Path, ek: dict[str, Any] | None = None
) -> dict[str, Any]:
    """build_checkpoint() + atomik yazma. Donen sozluk diske yazilanla AYNIDIR."""
    veri = build_checkpoint(journal_yolu, ek)
    _atomik_json_yaz(Path(checkpoint_yolu), veri)
    return veri


# ── resume-summary ───────────────────────────────────────────────────────────────────────


def resume_summary(
    journal_yolu: str | Path, checkpoint_yolu: str | Path | None = None, kuyruk_n: int = 3
) -> dict[str, Any]:
    """Kesintiden sonra devam edecek bir ajan/orkestrator icin ozet: son N girdi, zincir
    durumu, bulgular VE yarim-yazilmis-son-satir uyarisi (`yarim_eylem_tespit_edildi`).
    Checkpoint verilirse journal'in GERCEK son durumuyla karsilastirilir (`checkpoint_drift`) -
    surukleme, bir turun kaydedildigi sanilan ama kaydedilmemis oldugunun ilk isaretidir."""
    rapor = validate_journal(journal_yolu)
    ozet: dict[str, Any] = {
        "journal_path": rapor.yol,
        "entry_count": rapor.girdi_sayisi,
        "ok": rapor.ok,
        "last_sequence": rapor.son_sequence,
        "last_entry_hash": rapor.son_hash,
        "yarim_eylem_tespit_edildi": rapor.yarim_kuyruk,
        "bulgular": [b.to_dict() for b in rapor.bulgular],
        "son_girdiler": rapor.girdiler[-kuyruk_n:] if rapor.girdiler else [],
    }
    if checkpoint_yolu is not None:
        cp = Path(checkpoint_yolu)
        if cp.exists():
            try:
                with cp.open("r", encoding="utf-8") as f:
                    ckpt = json.load(f)
            except (OSError, json.JSONDecodeError) as exc:
                raise JournalHatasi(f"checkpoint okunamadi (fail-closed): {cp} - {exc}") from exc
            ozet["checkpoint"] = ckpt
            ozet["checkpoint_drift"] = (
                ckpt.get("last_sequence") != rapor.son_sequence
                or ckpt.get("last_entry_hash") != rapor.son_hash
            )
        else:
            ozet["checkpoint"] = None
            ozet["checkpoint_drift"] = None
    return ozet


# ── CLI ──────────────────────────────────────────────────────────────────────────────────


def _varsayilan_journal_yolu(agent_id: str) -> Path:
    """Varsayilan journal yolu CALISMA DIZININE goredir (script'in kendi konumuna DEGIL):
    eklenti baska bir projeye kuruldugunda kanit o projede kalmali. KANIT_JOURNAL_DIZINI
    ortam degiskeni ile degistirilebilir."""
    kok = os.environ.get("KANIT_JOURNAL_DIZINI") or str(Path.cwd() / "docs" / "kanit-zinciri")
    return Path(kok) / f"{agent_id}.jsonl"


def _alan_ayristir(parca: str) -> tuple[str, Any]:
    """'--field ANAHTAR=DEGER' parcasini (anahtar, deger) cevirir. DEGER once JSON olarak
    ayristirilmaya calisilir (liste/sayi/bool/obje icin), basarisiz olursa DUZ STRING sayilir.
    Boylece --field files_changed='["a.py","b.py"]' calisir."""
    if "=" not in parca:
        raise argparse.ArgumentTypeError(f"--field 'ANAHTAR=DEGER' formatinda olmali: {parca!r}")
    anahtar, deger_str = parca.split("=", 1)
    anahtar = anahtar.strip()
    if not anahtar:
        raise argparse.ArgumentTypeError(f"--field anahtari bos olamaz: {parca!r}")
    try:
        return anahtar, json.loads(deger_str)
    except json.JSONDecodeError:
        return anahtar, deger_str


def _alanlari_topla(parcalar: list[str]) -> dict[str, Any]:
    return dict(_alan_ayristir(p) for p in parcalar)


def _ortak_argumanlari_ekle(sp: argparse.ArgumentParser) -> None:
    sp.add_argument(
        "--journal", default=None,
        help="journal dosya yolu (varsayilan: ./docs/kanit-zinciri/<agent-id>.jsonl)",
    )
    sp.add_argument("--run-id", required=True)
    sp.add_argument("--agent-id", required=True)
    sp.add_argument("--model", required=True)
    sp.add_argument("--role", required=True)
    sp.add_argument("--summary", required=True)
    sp.add_argument("--timestamp", default=None, help="ISO-8601 (varsayilan: simdi)")
    sp.add_argument(
        "--desenler", default=None, metavar="SPEC.json",
        help="ek gizlilik kural spec'i (orn. schemas/hassas-desenler.json); dahili bariz-sir "
             "seti HER ZAMAN uygulanir, bu yalnizca EKLER",
    )
    sp.add_argument(
        "--field", action="append", default=[], metavar="ANAHTAR=DEGER",
        help="serbest ek alan (tekrarlanabilir); DEGER JSON olarak ayristirilmaya calisilir",
    )


def _parser_kur() -> argparse.ArgumentParser:
    ayristirici = argparse.ArgumentParser(
        prog="kanit_journal.py", description=(__doc__ or "").splitlines()[0]
    )
    alt = ayristirici.add_subparsers(dest="komut", required=True)

    for isim in ("init", "intent", "result"):
        _ortak_argumanlari_ekle(alt.add_parser(isim))

    sp_decision = alt.add_parser("decision")
    _ortak_argumanlari_ekle(sp_decision)
    sp_decision.add_argument("--decision", required=True)
    sp_decision.add_argument("--why", required=True, help="kararin GEREKCESI (zorunlu)")

    sp_handoff = alt.add_parser("handoff")
    _ortak_argumanlari_ekle(sp_handoff)
    sp_handoff.add_argument("--next-owner", required=True)

    sp_checkpoint = alt.add_parser("checkpoint")
    sp_checkpoint.add_argument("--journal", required=True)
    sp_checkpoint.add_argument("--checkpoint-path", required=True)
    sp_checkpoint.add_argument("--field", action="append", default=[], metavar="ANAHTAR=DEGER")

    sp_validate = alt.add_parser("validate")
    sp_validate.add_argument("--journal", required=True)
    sp_validate.add_argument("--json", action="store_true")

    sp_resume = alt.add_parser("resume-summary")
    sp_resume.add_argument("--journal", required=True)
    sp_resume.add_argument("--checkpoint-path", default=None)
    sp_resume.add_argument("--json", action="store_true")

    return ayristirici


def _yaz_komutu(args: argparse.Namespace) -> int:
    yol = Path(args.journal) if args.journal else _varsayilan_journal_yolu(args.agent_id)
    ek = _alanlari_topla(args.field)
    if args.komut == "decision":
        ek.setdefault("decision", args.decision)
        ek.setdefault("why", args.why)
    elif args.komut == "handoff":
        ek.setdefault("next_owner", args.next_owner)

    ortak: dict[str, Any] = dict(
        run_id=args.run_id, agent_id=args.agent_id, model=args.model, role=args.role,
        summary=args.summary, timestamp=args.timestamp,
        ek_alanlar=ek or None, desenler=desenleri_derle(args.desenler),
    )
    eylem = {
        "intent": EYLEM_INTENT,
        "result": EYLEM_RESULT,
        "decision": EYLEM_DECISION,
        "handoff": EYLEM_HANDOFF,
    }

    if args.komut == "init":
        girdi = init_journal(yol, **ortak)
    else:
        girdi = append_entry(yol, action_type=eylem[args.komut], **ortak)

    print(
        f"OK: {args.komut} yazildi -> {yol} "
        f"(sequence={girdi['sequence']}, entry_hash={girdi['entry_hash'][:12]}...)"
    )
    return 0


def _checkpoint_komutu(args: argparse.Namespace) -> int:
    veri = write_checkpoint(args.checkpoint_path, args.journal, _alanlari_topla(args.field) or None)
    print(
        f"OK: checkpoint yazildi -> {args.checkpoint_path} "
        f"(last_sequence={veri['last_sequence']}, entry_count={veri['entry_count']})"
    )
    return 0


def _validate_komutu(args: argparse.Namespace) -> int:
    rapor = validate_journal(args.journal)
    if args.json:
        print(json.dumps(rapor.to_dict(), ensure_ascii=False, sort_keys=True))
    elif rapor.ok:
        print(f"PASS: {rapor.yol} ({rapor.girdi_sayisi} girdi, zincir dogrulandi)")
    else:
        print(f"FAIL: {rapor.yol} ({len(rapor.bulgular)} bulgu)")
        for b in rapor.bulgular:
            print(f"  - satir={b.satir_no} tur={b.tur} detay={b.detay}")
    return 0 if rapor.ok else 1


def _resume_komutu(args: argparse.Namespace) -> int:
    """Cikis kodu: temiz zincir + surukleme yok ise 0, aksi halde 1. Bu komut cogu zaman
    "devam etmeden once bak" kapisi olarak calistirilir; bozuk bir zincirde 0 donmek, otomatik
    bir akisin kaldigi yerden SESSIZCE devam etmesine izin verirdi."""
    ozet = resume_summary(args.journal, args.checkpoint_path)
    temiz = bool(ozet["ok"]) and not ozet.get("checkpoint_drift")
    if args.json:
        print(json.dumps(ozet, ensure_ascii=False, sort_keys=True))
        return 0 if temiz else 1

    print(f"journal: {ozet['journal_path']}")
    print(f"toplam girdi: {ozet['entry_count']} (ok={ozet['ok']})")
    print(f"son sequence/hash: {ozet['last_sequence']} / {str(ozet['last_entry_hash'])[:12]}...")
    if ozet["yarim_eylem_tespit_edildi"]:
        print("UYARI: YARIM EYLEM TESPIT EDILDI (son satir yarim yazilmis - silinmedi/onarilmadi)")
    if ozet["bulgular"]:
        print(f"{len(ozet['bulgular'])} bulgu var:")
        for b in ozet["bulgular"]:
            print(f"  - satir={b['satir_no']} tur={b['tur']} detay={b['detay']}")
    if ozet.get("checkpoint_drift"):
        print("UYARI: checkpoint journal ile UYUSMUYOR (drift) - devam etmeden once inceleyin")
    return 0 if temiz else 1


def main(argv: list[str] | None = None) -> int:
    args = _parser_kur().parse_args(argv)
    try:
        if args.komut in ("init", "intent", "result", "decision", "handoff"):
            return _yaz_komutu(args)
        if args.komut == "checkpoint":
            return _checkpoint_komutu(args)
        if args.komut == "validate":
            return _validate_komutu(args)
        if args.komut == "resume-summary":
            return _resume_komutu(args)
        return 1  # argparse zaten engeller; savunma amacli fail-closed
    except JournalHatasi as exc:
        print(f"FAIL (fail-closed): {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print(f"FAIL ({type(exc).__name__}, fail-closed): {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
