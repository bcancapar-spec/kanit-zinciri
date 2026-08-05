<#
.SYNOPSIS
    Kanit Zinciri eklentisinin script'lerini kullanima hazirlar ve dogrular.

.DESCRIPTION
    Yaptigi is SALT-OKUNUR + TAVSIYE niteligindedir:
      1. Calisir bir Python bulur (py -3 / python / python3) ve surumunu bildirir.
      2. Eklentinin script ve sema dosyalarinin yerinde oldugunu dogrular.
      3. Her iki script'i --help ile calistirip gercekten kosabildiklerini kanitlar.
      4. hassas_tarama.py'yi git pre-commit hook'u olarak kurmayi ONERIR - komutu EKRANA
         YAZAR, KENDISI KURMAZ. Bir hook, kullanicinin commit akisini kalici olarak
         degistirir; bu karar kullanicinin olmalidir.

    Hicbir dosyayi degistirmez, hicbir hook yazmaz, hicbir paket kurmaz.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\kur.ps1
#>

$ErrorActionPreference = "Stop"

$EklentiKoku = Split-Path -Parent $PSScriptRoot
$ScriptDizini = Join-Path $EklentiKoku "scripts"
$SemaDizini = Join-Path $EklentiKoku "schemas"

Write-Host "== Kanit Zinciri kurulum yardimcisi ==" -ForegroundColor Cyan
Write-Host "Eklenti koku: $EklentiKoku"
Write-Host ""

# --- 1) Python bul ------------------------------------------------------------------------
# Adaylar sirayla denenir; ILK calisan kullanilir. Hicbiri calismazsa fail-closed durulur -
# "muhtemelen vardir" varsayimiyla devam etmek, sorunu ilk gercek kullanimda patlatir.
$Adaylar = @(
    @{ Komut = "py";      Argumanlar = @("-3") },
    @{ Komut = "python";  Argumanlar = @() },
    @{ Komut = "python3"; Argumanlar = @() }
)

$Python = $null
$PythonArg = @()
foreach ($aday in $Adaylar) {
    $bulunan = Get-Command $aday.Komut -ErrorAction SilentlyContinue
    if ($null -eq $bulunan) { continue }
    try {
        $surum = & $aday.Komut @($aday.Argumanlar + "--version") 2>$null
    } catch {
        continue
    }
    if ($LASTEXITCODE -eq 0) {
        $Python = $aday.Komut
        $PythonArg = $aday.Argumanlar
        Write-Host "[OK] Python bulundu: $Python $($PythonArg -join ' ') -> $surum" -ForegroundColor Green
        break
    }
}

if ($null -eq $Python) {
    Write-Host "[HATA] Calisir bir Python bulunamadi (py -3 / python / python3 denendi)." -ForegroundColor Red
    Write-Host "       Script'ler yalniz standart kutuphane kullanir; ek paket gerekmez."
    exit 1
}

# Ekrana yazdirilacak komutlarda kullanilacak tam cagri (orn. "py -3"). Argumansiz yorumlayicida
# fazladan bosluk kalmasin diye Trim() edilir.
$PythonKomut = ($Python + " " + ($PythonArg -join " ")).Trim()

# --- 2) Dosya envanteri -------------------------------------------------------------------
$Beklenen = @(
    (Join-Path $ScriptDizini "kanit_journal.py"),
    (Join-Path $ScriptDizini "hassas_tarama.py"),
    (Join-Path $SemaDizini "hassas-desenler.json"),
    (Join-Path $SemaDizini "journal-girdi.schema.json"),
    (Join-Path $SemaDizini "checkpoint.schema.json")
)

$Eksik = @()
foreach ($yol in $Beklenen) {
    if (Test-Path $yol) {
        Write-Host "[OK] $yol"
    } else {
        Write-Host "[EKSIK] $yol" -ForegroundColor Red
        $Eksik += $yol
    }
}
if ($Eksik.Count -gt 0) {
    Write-Host ""
    Write-Host "[HATA] $($Eksik.Count) dosya eksik - eklenti kurulumu tamamlanmamis." -ForegroundColor Red
    exit 1
}

# --- 3) Script'ler gercekten kosuyor mu ---------------------------------------------------
# "Dosya var" ile "calisiyor" ayni sey degildir; her iddia bir olcumle dogrulanir.
Write-Host ""
$TumOk = $true
foreach ($ad in @("kanit_journal.py", "hassas_tarama.py")) {
    $yol = Join-Path $ScriptDizini $ad
    try {
        $null = & $Python @($PythonArg + @($yol, "--help"))
    } catch {
        Write-Host "[HATA] $ad calistirilamadi: $($_.Exception.Message)" -ForegroundColor Red
        $TumOk = $false
        continue
    }
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] $ad calisiyor (--help)" -ForegroundColor Green
    } else {
        Write-Host "[HATA] $ad calistirilamadi (exit $LASTEXITCODE)" -ForegroundColor Red
        $TumOk = $false
    }
}
if (-not $TumOk) { exit 1 }

# --- 4) pre-commit hook ONERISI (kurulum YAPILMAZ) ---------------------------------------
Write-Host ""
Write-Host "== Onerilen: hassas_tarama.py'yi pre-commit hook olarak kurun ==" -ForegroundColor Cyan

$RepoKoku = $null
try {
    $RepoKoku = (& git rev-parse --show-toplevel 2>$null)
} catch {
    $RepoKoku = $null
}

if ([string]::IsNullOrWhiteSpace($RepoKoku)) {
    Write-Host "[BILGI] Calisma dizini bir git deposu degil - hook onerisi atlandi."
    Write-Host "        Deponuzun kokunde tekrar calistirin."
} else {
    $HookYolu = Join-Path (Join-Path $RepoKoku ".git/hooks") "pre-commit"
    $TaramaYolu = (Join-Path $ScriptDizini "hassas_tarama.py") -replace '\\', '/'

    if (Test-Path $HookYolu) {
        Write-Host "[DIKKAT] Zaten bir pre-commit hook var: $HookYolu" -ForegroundColor Yellow
        Write-Host "         Uzerine YAZMAYIN - asagidaki exec satirini mevcut hook'a ELLE ekleyin."
    }

    Write-Host ""
    Write-Host "Kurmak icin su komutu SIZ calistirin (bu script kendisi kurmaz):"
    Write-Host ""
    # -Encoding ascii KASITLI: PowerShell 5.1'de 'utf8' BOM yazar ve BOM, hook dosyasinin
    # basindaki #!/bin/sh satirini bozar (Windows'ta hook'lari sh calistirir).
    Write-Host "  Set-Content -Path '$HookYolu' -Encoding ascii -Value @'"
    Write-Host "#!/bin/sh"
    Write-Host "# Kanit Zinciri: staged icerikte hassas veri taramasi (fail-closed)."
    Write-Host "exec $PythonKomut `"$TaramaYolu`" --staged"
    Write-Host "'@"
    Write-Host ""
    Write-Host "Hook davranisi:" -ForegroundColor Cyan
    Write-Host "  exit 0 -> temiz, commit devam eder"
    Write-Host "  exit 1 -> ihlal bulundu, commit ENGELLENIR (dosya:satir:kural yazdirilir,"
    Write-Host "            ham deger ASLA yazdirilmaz)"
    Write-Host "  exit 2 -> altyapi hatasi (git/spec), commit yine ENGELLENIR - taranamayan"
    Write-Host "            bir degisiklik 'temiz' sayilmaz"
    Write-Host ""
    Write-Host "Acil durumda atlamak icin: git commit --no-verify  (izini journal'a dusurun)"
}

# --- 5) Hizli kullanim ---------------------------------------------------------------------
Write-Host ""
Write-Host "== Hizli kullanim ==" -ForegroundColor Cyan
Write-Host "  $PythonKomut `"$ScriptDizini\hassas_tarama.py`" --changed"
Write-Host "  $PythonKomut `"$ScriptDizini\hassas_tarama.py`" --paths <dosya-veya-dizin>"
Write-Host "  $PythonKomut `"$ScriptDizini\kanit_journal.py`" init --agent-id <ad> --run-id <id> --model <model> --role executor --summary `"Tur baslatildi`""
Write-Host "  $PythonKomut `"$ScriptDizini\kanit_journal.py`" validate --journal <journal.jsonl>"
Write-Host ""
Write-Host "Journal varsayilan yolu: .\docs\kanit-zinciri\<agent-id>.jsonl"
Write-Host "(KANIT_JOURNAL_DIZINI ortam degiskeni ile degistirilebilir)"
Write-Host ""
Write-Host "[HAZIR] Dogrulama tamamlandi - hicbir dosya degistirilmedi." -ForegroundColor Green
exit 0
