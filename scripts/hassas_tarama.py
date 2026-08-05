#!/usr/bin/env python
"""hassas_tarama.py - hassas veri on-onleyici icerik taramasi (Kanit Zinciri eklentisi).

Amac: dis bir binary (gitleaks vb.) indirmeden, oz-yeterli bir kapi. Hazir secret-scanner
kurallari genellikle YALNIZ kimlik bilgisi arar; buradaki kural seti kisisel veriyi de
(kimlik no, IBAN, kart, telefon, e-posta) kapsar - gecmisteki sizinti girisimlerinin buyuk
bolumu "sir" degil, alan verisiydi.

Kural seti KODA GOMULU DEGILDIR: schemas/hassas-desenler.json okunur (`icerik_kurallari` ve
`hassas_dosya_desenleri` alanlari). Boylece kural eklemek kod degistirmeyi gerektirmez.

Kullanim:
    hassas_tarama.py --staged            # git INDEX'teki (staged) dosyalarin TAM icerigini tarar
    hassas_tarama.py --changed           # unstaged degisen + untracked dosyalarin guncel halini tarar
    hassas_tarama.py --paths f1 dizin/   # verilen dosya/DIZIN yollarinin guncel icerigini tarar

`--staged` neden diff DEGIL de INDEX'in TAM icerigini tarar: yalniz eklenen ('+') satirlari
taramak, bir ihlal BIR KEZ commit'lendikten sonra onu sonsuza dek gorunmez kilar. INDEX'in tam
icerigi tarandiginda, o dosyaya her dokunuldugunda eski ihlal yeniden gorulur.

`--paths` git'ten TAMAMEN BAGIMSIZDIR: yollari dogrudan diskten okur - dolayisiyla .gitignore'lu
bir dosya/dizin adini ACIKCA verirseniz o da taranir (dizin verilirse `.git/` haric rekursif).
`--staged`/`--changed` ise git kesfine dayanir ve yapisal olarak .gitignore'lu yollari GOREMEZ.

MUAFIYET: genel bir yakinlik/etiket penceresi (satirda "KURGU"/"ORNEK" gecmesi) BILINCLI OLARAK
YOKTUR - etiket yazmak ucuz, sizinti pahalidir. Muafiyet yalniz pozitif, kural-ozel ve gerekceli
tek yoldan verilir:

    gizlilik-allow:<kural-adi>:<kisa-gerekce>        (kucuk/buyuk harf duyarsiz)

Kural adi bos VEYA gerekce bos ise (ya da format hic eslesmiyorsa - ciplak `gizlilik-allow`)
waiver HICBIR SEYI muaf tutmaz (fail-closed). Waiver yalniz yazildigi SATIRDA ve yalniz ADI
GECEN kuralda gecerlidir; ayni satirdaki baska bir kural yine yakalanir.

FAIL-CLOSED: binary/okunamayan dosyalar ve `hassas_dosya_desenleri` glob'larina uyan yollar
SESSIZCE ATLANMAZ - ayri birer ihlal kaydi uretir.

GUVENLIK: bulgu raporunda HAM DEGER hicbir zaman yazdirilmaz - yalnizca dosya:satir, kural adi
ve eslesme uzunlugu. Ilk-N-karakter onizlemesi YOKTUR (dusuk entropili bir deger icin sabit bir
onizleme brute-force edilebilir; bu yuzden bilerek eklenmemistir).

Cikis kodlari: 0 = temiz, 1 = ihlal bulundu, 2 = altyapi/kosum hatasi (git yok, repo yok,
spec okunamadi, kural semasi gecersiz).
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

EKLENTI_KOKU = Path(__file__).resolve().parent.parent
VARSAYILAN_SPEC_YOLU = EKLENTI_KOKU / "schemas" / "hassas-desenler.json"

# `gizlilik-allow:<kural-adi>:<kisa-gerekce>` - kucuk/buyuk harf duyarsiz. Gerekce kismi bos
# olmayan bir karakterle BASLAMAK ZORUNDADIR (\S): "gizlilik-allow:kural:" muaf tutmaz.
_WAIVER_DESENI = re.compile(r"gizlilik-allow:([a-z0-9_]+):(\S.*)", re.IGNORECASE)


class AltyapiHatasi(Exception):
    """Kosum/altyapi hatasi (git, spec, kural semasi) - fail-closed. main() bunu yakalar ve
    exit code 2 doner (taksonomi: 0=temiz, 1=ihlal, 2=altyapi hatasi). Bir altyapi hatasinin
    "temiz" (0) sayilmasi, kapinin sessizce devre disi kalmasi demek olurdu."""


class GitHatasi(AltyapiHatasi):
    """Git cagrisi basarisiz: git bulunamadi VEYA returncode != 0."""


# ── spec yukleme ─────────────────────────────────────────────────────────────────────────


def spec_yukle(spec_yolu: Path = VARSAYILAN_SPEC_YOLU) -> dict[str, Any]:
    try:
        with spec_yolu.open("r", encoding="utf-8") as f:
            veri = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        raise AltyapiHatasi(f"desen spec'i okunamadi: {spec_yolu} ({exc})") from exc
    if not isinstance(veri, dict):
        raise AltyapiHatasi(f"desen spec'i nesne degil: {spec_yolu}")
    return veri


def kurallari_derle(spec: dict[str, Any]) -> list[tuple[str, re.Pattern[str]]]:
    """spec['icerik_kurallari'] -> [(kural_adi, derlenmis_regex), ...]. Tek bir kural bile
    derlenemiyorsa TUM tarama durur (exit 2): yarim bir kural setiyle "temiz" demek yaniltir."""
    derlenmis: list[tuple[str, re.Pattern[str]]] = []
    for kural in spec.get("icerik_kurallari", []):
        try:
            ad, kalip = kural["ad"], kural["regex"]
        except (KeyError, TypeError) as exc:
            raise AltyapiHatasi("kural semasi gecersiz ('ad'/'regex' bekleniyor)") from exc
        try:
            derlenmis.append((ad, re.compile(kalip)))
        except re.error as exc:
            raise AltyapiHatasi(f"kural derlenemedi: {ad} ({exc})") from exc
    if not derlenmis:
        raise AltyapiHatasi("spec'te hic icerik kurali yok - tarama anlamsiz olurdu")
    return derlenmis


# ── git sarmalayici ──────────────────────────────────────────────────────────────────────


def _git(*args: str, cwd: Path, metin: bool = True) -> subprocess.CompletedProcess[Any]:
    """TUM git cagrilarinin tek gectigi yer. Basarisizlik SESSIZCE yutulmaz: git yoksa veya
    returncode != 0 ise GitHatasi (stderr'in ILK SATIRI ile - tam govde loga sizabilir)."""
    try:
        sonuc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=metin,
            encoding="utf-8" if metin else None,
            errors="replace" if metin else None,
            check=False,
        )
    except FileNotFoundError as exc:
        raise GitHatasi("git calistirilamadi (PATH'te bulunamadi)") from exc
    if sonuc.returncode != 0:
        ham = sonuc.stderr
        if isinstance(ham, bytes):
            ham = ham.decode("utf-8", errors="replace")
        ilk_satir = (ham or "").strip().splitlines()
        raise GitHatasi(
            ilk_satir[0] if ilk_satir else f"git {' '.join(args)} basarisiz (exit {sonuc.returncode})"
        )
    return sonuc


def _git_satirlari(*args: str, cwd: Path) -> list[str]:
    return [s for s in _git(*args, cwd=cwd).stdout.splitlines() if s.strip()]


# ── bulgu uretimi (HAM DEGER TASIMAZ) ────────────────────────────────────────────────────


def bulgu_uret(dosya: str, satir_no: int, kural_adi: str, eslesen: str) -> dict[str, Any]:
    """Bulgu kaydi HAM DEGERI TASIMAZ - onizleme alani BILEREK yoktur. Yalnizca dosya, satir,
    kural ve eslesen degerin toplam uzunlugu."""
    return {"dosya": dosya, "satir": satir_no, "kural": kural_adi, "uzunluk": len(eslesen)}


def dosya_ihlali_uret(dosya: str, kural_adi: str) -> dict[str, Any]:
    """Dosya duzeyi (satir-bagimsiz) ihlal: binary/okunamaz dosya veya hassas yol deseni."""
    return {"dosya": dosya, "satir": None, "kural": kural_adi, "uzunluk": None}


def _waiver_kurallari(satir: str) -> set[str]:
    """Satirdaki GECERLI waiver'larin kural adlarini (casefold) dondurur. Kural adi veya
    gerekce bos ise o waiver hicbir kurali muaf tutmaz - fail-closed."""
    muaf: set[str] = set()
    for m in _WAIVER_DESENI.finditer(satir):
        kural_adi = m.group(1).strip().casefold()
        gerekce = m.group(2).strip()
        if kural_adi and gerekce:
            muaf.add(kural_adi)
    return muaf


def satir_tara(
    dosya: str, satir_no: int, satir: str, kurallar: list[tuple[str, re.Pattern[str]]]
) -> list[dict[str, Any]]:
    """ESLESME-BAZLI tarama: her eslesme ayri degerlendirilir. Kural-ozel waiver o satirdaki
    YALNIZ adi gecen kurali susturur; ayni satirdaki baska bir kural yine bulgu uretir."""
    muaf = _waiver_kurallari(satir)
    bulgular: list[dict[str, Any]] = []
    for kural_adi, desen in kurallar:
        if kural_adi.casefold() in muaf:
            continue
        for eslesme in desen.finditer(satir):
            bulgular.append(bulgu_uret(dosya, satir_no, kural_adi, eslesme.group(0)))
    return bulgular


# ── dosya kesfi + fail-closed dosya kontrolleri ──────────────────────────────────────────


def hassas_yol_mu(yol: str, hassas_desenler: list[str]) -> bool:
    """`hassas_dosya_desenleri` glob'larina karsi kontrol. Dizin-stili desenler ('secrets/'
    gibi, sonu '/') yol PARCALARIYLA tam segment karsilastirilir; dosya-stili desenler
    ('*.key', 'id_rsa*') dosya ADIYLA fnmatch ile karsilastirilir."""
    p = Path(yol)
    parcalar = p.as_posix().split("/")
    for desen in hassas_desenler:
        if desen.endswith("/"):
            if desen[:-1] in parcalar:
                return True
            continue
        if fnmatch.fnmatch(p.name, desen):
            return True
    return False


def dosya_binary_mi(yol: str) -> bool:
    """NUL bayti var mi VEYA UTF-8'e cevrilemiyor mu. Okuma hatasi da binary/okunamaz sayilir
    - okuyamadigimiz bir dosyanin temiz oldugunu SOYLEYEMEYIZ (fail-closed)."""
    try:
        ham = Path(yol).read_bytes()
    except OSError:
        return True
    if b"\x00" in ham:
        return True
    try:
        ham.decode("utf-8")
    except UnicodeDecodeError:
        return True
    return False


def _dizin_dosyalari(dizin: str) -> list[str]:
    """Bir dizin altindaki TUM dosyalari rekursif listeler (git-BAGIMSIZ kesif - gitignore'lu
    dizinler dahil). `.git/` alt-agaci atlanir: git ic nesneleri anlamli bir tarama hedefi
    degildir (cogunlukla sikistirilmis/binary)."""
    dosyalar: list[str] = []
    for p in sorted(Path(dizin).rglob("*")):
        if ".git" in p.parts:
            continue
        if p.is_file():
            dosyalar.append(str(p))
    return dosyalar


def paths_satirlari(
    yollar: list[str], hassas_desenler: list[str]
) -> tuple[list[tuple[str, int, str]], list[dict[str, Any]]]:
    """Verilen dosya/DIZIN yollarinin GUNCEL (calisma agaci) icerigini satir satir dondurur.
    Fail-closed: hassas-yol desenine uyan veya binary/okunamaz dosyalar SESSIZCE atlanmaz -
    ayri ihlal kaydi olarak ikinci listede doner. Var olmayan yol sessizce atlanir (cagiran
    yolu kendisi uretmemis olabilir)."""
    genisletilmis: list[str] = []
    for yol in yollar:
        p = Path(yol)
        genisletilmis.extend(_dizin_dosyalari(yol) if p.is_dir() else [yol])

    satirlar: list[tuple[str, int, str]] = []
    ihlaller: list[dict[str, Any]] = []
    for yol in genisletilmis:
        p = Path(yol)
        if not p.is_file():
            continue
        if hassas_yol_mu(yol, hassas_desenler):
            ihlaller.append(dosya_ihlali_uret(yol, "hassas_dosya_deseni"))
            continue
        if dosya_binary_mi(yol):
            ihlaller.append(dosya_ihlali_uret(yol, "binary_veya_okunamaz_dosya"))
            continue
        try:
            icerik = p.read_text(encoding="utf-8")
        except OSError:
            ihlaller.append(dosya_ihlali_uret(yol, "binary_veya_okunamaz_dosya"))
            continue
        for i, satir in enumerate(icerik.splitlines(), start=1):
            satirlar.append((yol, i, satir))
    return satirlar, ihlaller


def staged_yollar(kok: Path) -> list[str]:
    """Staged TUM yollar (silinenler DAHIL): "hic staged degisiklik var mi" kontrolu ve
    hassas-yol taramasi icin - silinmis bir `secrets/x.key` de yol deseni olarak raporlanir."""
    return _git_satirlari("diff", "--cached", "--name-only", cwd=kok)


def staged_binary_yollar(kok: Path) -> set[str]:
    """`git diff --cached --numstat`: binary dosyalarda hem eklenen hem silinen sutunu '-'."""
    binary: set[str] = set()
    for satir in _git_satirlari("diff", "--cached", "--numstat", cwd=kok):
        parcalar = satir.split("\t")
        if len(parcalar) >= 3 and parcalar[0] == "-" and parcalar[1] == "-":
            binary.add(parcalar[2])
    return binary


def staged_index_satirlari(
    kok: Path, hassas_desenler: list[str]
) -> tuple[list[tuple[str, int, str]], list[dict[str, Any]]]:
    """Staged dosyalarin (silinenler haric) git INDEX'indeki TAM icerigini `git show :<yol>`
    ile okur - CALISMA AGACI DEGIL, commit'e GERCEKTEN girecek olan icerik. Satir numaralari
    dosyanin gercek satir numaralaridir (diff hunk hesabina gerek yok)."""
    dosyalar = _git_satirlari("diff", "--cached", "--name-only", "--diff-filter=d", cwd=kok)
    binary_kumesi = staged_binary_yollar(kok)

    satirlar: list[tuple[str, int, str]] = []
    ihlaller: list[dict[str, Any]] = []
    for goreli in dosyalar:
        if hassas_yol_mu(goreli, hassas_desenler):
            ihlaller.append(dosya_ihlali_uret(goreli, "hassas_dosya_deseni"))
            continue
        if goreli in binary_kumesi:
            ihlaller.append(dosya_ihlali_uret(goreli, "binary_veya_okunamaz_dosya"))
            continue
        ham = _git("show", f":{goreli}", cwd=kok, metin=False).stdout
        if b"\x00" in ham:
            ihlaller.append(dosya_ihlali_uret(goreli, "binary_veya_okunamaz_dosya"))
            continue
        try:
            icerik = ham.decode("utf-8")
        except UnicodeDecodeError:
            ihlaller.append(dosya_ihlali_uret(goreli, "binary_veya_okunamaz_dosya"))
            continue
        for i, satir in enumerate(icerik.splitlines(), start=1):
            satirlar.append((goreli, i, satir))
    return satirlar, ihlaller


def degisen_yollar(kok: Path) -> list[str]:
    """`--changed` kaynagi: izlenen ama staged olmayan degisen dosyalar BIRLESIMI untracked
    dosyalar, silinenler haric. Yollar repo koküne gore MUTLAK dondurulur - cagiran process'in
    calisma dizininden bagimsiz calissin diye."""
    degisen = set(_git_satirlari("diff", "--name-only", cwd=kok))
    untracked = set(_git_satirlari("ls-files", "--others", "--exclude-standard", cwd=kok))
    silinen = set(_git_satirlari("ls-files", "--deleted", cwd=kok))
    return [str(kok / y) for y in sorted((degisen | untracked) - silinen)]


def repo_koku(baslangic: Path | None = None) -> Path:
    """Calisma dizininden git repo kokunu bulur. Repo yoksa GitHatasi (exit 2) - `--staged`/
    `--changed` bir repo VARSAYAR, repo yoksa "temiz" demek yanlis guven verirdi."""
    kok = baslangic or Path.cwd()
    cikti = _git("rev-parse", "--show-toplevel", cwd=kok).stdout.strip()
    if not cikti:
        raise GitHatasi("git repo koku belirlenemedi")
    return Path(cikti)


# ── raporlama ────────────────────────────────────────────────────────────────────────────


def _ihlal_satiri(b: dict[str, Any]) -> str:
    if b["satir"] is None:
        return f"IHLAL: {b['dosya']} kural={b['kural']}"
    return f"IHLAL: {b['dosya']}:{b['satir']} kural={b['kural']} uzunluk={b['uzunluk']}"


def _artefakt_yaz(
    yol: Path | None,
    mod: str,
    taranan_dosya: int,
    taranan_satir: int,
    bulgular: list[dict[str, Any]],
    dosya_duzeyi_ihlal: int,
    exit_kodu: int,
) -> None:
    """Makine-okur, PII-FREE kosum artefakti: her tarama fiziksel bir iz biraksin diye.
    Icinde yalniz sayilar ve kural adlari vardir - dosya icerigi veya eslesen deger YOKTUR."""
    if yol is None:
        return
    kural_bazinda: dict[str, int] = {}
    for bulgu in bulgular:
        kural = str(bulgu["kural"])
        kural_bazinda[kural] = kural_bazinda.get(kural, 0) + 1
    veri = {
        "mod": mod,
        "zaman_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "taranan_dosya": taranan_dosya,
        "taranan_satir": taranan_satir,
        "ihlal_toplam": len(bulgular),
        "kural_bazinda": kural_bazinda,
        "dosya_duzeyi_ihlal": dosya_duzeyi_ihlal,
        "exit_kodu": exit_kodu,
    }
    try:
        yol.parent.mkdir(parents=True, exist_ok=True)
        gecici = yol.with_name(f".{yol.name}.tmp")
        gecici.write_text(
            json.dumps(veri, ensure_ascii=True, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        gecici.replace(yol)
    except OSError as exc:
        raise AltyapiHatasi(f"artefakt yazilamadi ({type(exc).__name__})") from exc


# ── main ─────────────────────────────────────────────────────────────────────────────────


def main(argv: list[str] | None = None) -> int:
    ayristirici = argparse.ArgumentParser(
        prog="hassas_tarama.py", description=(__doc__ or "").splitlines()[0]
    )
    grup = ayristirici.add_mutually_exclusive_group(required=True)
    grup.add_argument("--staged", action="store_true", help="git INDEX'indeki icerigi tara")
    grup.add_argument(
        "--changed", action="store_true",
        help="unstaged degisen (izlenen) + untracked dosyalarin guncel halini tara",
    )
    grup.add_argument(
        "--paths", nargs="+", metavar="YOL",
        help="verilen dosya/DIZIN yollarini tara (git-bagimsiz; dizin verilirse .git/ haric rekursif)",
    )
    ayristirici.add_argument(
        "--desenler", type=Path, default=VARSAYILAN_SPEC_YOLU,
        help=f"kural spec'i (varsayilan: {VARSAYILAN_SPEC_YOLU})",
    )
    ayristirici.add_argument(
        "--artefakt-json", type=Path, default=None, help="PII-free makine-okur kosum artefakti yolu"
    )
    args = ayristirici.parse_args(argv)
    mod = "staged" if args.staged else ("changed" if args.changed else "paths")
    artefakt = args.artefakt_json

    def sonlandir(
        taranan_dosya: int,
        taranan_satir: int,
        bulgular: list[dict[str, Any]],
        dosya_duzeyi: int,
        kod: int,
    ) -> int:
        try:
            _artefakt_yaz(artefakt, mod, taranan_dosya, taranan_satir, bulgular, dosya_duzeyi, kod)
        except AltyapiHatasi as exc:
            print(f"HATA: {exc}")
            return 2
        return kod

    try:
        spec = spec_yukle(args.desenler)
        kurallar = kurallari_derle(spec)
    except AltyapiHatasi as exc:
        print(f"HATA: {exc}")
        return sonlandir(0, 0, [], 0, 2)

    hassas_desenler = list(spec.get("hassas_dosya_desenleri", []))
    girilen_yol_sayisi: int | None = None
    taranan_yollar: set[str] = set()

    try:
        if args.staged:
            kok = repo_koku()
            if not staged_yollar(kok):
                print("SKIP: staged bos")
                return sonlandir(0, 0, [], 0, 0)
            satirlar, dosya_ihlalleri = staged_index_satirlari(kok, hassas_desenler)
            # Silinen staged dosyalar icerik taramasindan haric tutulur, ama hassas ADLI bir
            # dosyanin silinmesi de raporlanmali - yol taramasi TUM staged yollar uzerinde.
            for yol in staged_yollar(kok):
                if hassas_yol_mu(yol, hassas_desenler) and not any(
                    i["dosya"] == yol for i in dosya_ihlalleri
                ):
                    dosya_ihlalleri.append(dosya_ihlali_uret(yol, "hassas_dosya_deseni"))
        elif args.changed:
            yollar = degisen_yollar(repo_koku())
            girilen_yol_sayisi = len(yollar)
            satirlar, dosya_ihlalleri = paths_satirlari(yollar, hassas_desenler)
            taranan_yollar.update(y for y in yollar if Path(y).is_file())
        else:
            girilen_yol_sayisi = len(args.paths)
            satirlar, dosya_ihlalleri = paths_satirlari(args.paths, hassas_desenler)
            taranan_yollar.update(y for y in args.paths if Path(y).is_file())
    except AltyapiHatasi as exc:
        print(f"HATA: {exc}")
        return sonlandir(0, 0, [], 0, 2)

    taranan_yollar.update(s[0] for s in satirlar)
    taranan_yollar.update(str(b["dosya"]) for b in dosya_ihlalleri)

    icerik_bulgulari: list[dict[str, Any]] = []
    for dosya, satir_no, satir in satirlar:
        icerik_bulgulari.extend(satir_tara(dosya, satir_no, satir, kurallar))
    bulgular = dosya_ihlalleri + icerik_bulgulari

    if not bulgular:
        if girilen_yol_sayisi == 0:
            print(f"OK: tarama temiz ({mod}, degisen/verilen dosya yok - 0 dosya, 0 satir)")
            return sonlandir(0, 0, [], 0, 0)
        if girilen_yol_sayisi is not None and not satirlar:
            # Yol verildi/bulundu ama hicbir satir okunamadi ve hicbir ihlal de yok: sessizce
            # "temiz" demek, yanlis yol verildigini gizlerdi.
            print(
                "HATA: verilen dosyalarda hic satir okunamadi "
                f"(mod={mod}, {girilen_yol_sayisi} yol verildi/bulundu, 0 satir/ihlal)"
            )
            return sonlandir(len(taranan_yollar), 0, [], 0, 1)
        print(f"OK: tarama temiz ({mod}, {len(taranan_yollar)} dosya, {len(satirlar)} satir)")
        return sonlandir(len(taranan_yollar), len(satirlar), [], 0, 0)

    for b in bulgular:
        print(_ihlal_satiri(b))
    print(
        f"TOPLAM {len(bulgular)} ihlal ({len(taranan_yollar)} dosya, {len(satirlar)} satir "
        "tarandi) - HAM DEGER YAZDIRILMADI (onizleme yok; yalniz dosya/satir/kural/uzunluk)."
    )
    return sonlandir(len(taranan_yollar), len(satirlar), bulgular, len(dosya_ihlalleri), 1)


if __name__ == "__main__":
    sys.exit(main())
