# ArtBola v26 — Auto-Downloader Logo Asli Klub, Liga & Turnamen (Windows PowerShell)
# Sumber: https://football-logos.cc/ (All Football Logos)

param(
    [switch]$Force,
    [int]$Size = 256
)

$ErrorActionPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$BaseUrl = "https://football-logos.cc"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$LogosDir = Join-Path $Root "logos"
$LigaDir = Join-Path $LogosDir "liga"
$TurnamenDir = Join-Path $LogosDir "turnamen"
$IndexPath = Join-Path $Root "index.html"

New-Item -ItemType Directory -Force -Path $LogosDir, $LigaDir, $TurnamenDir | Out-Null

if (-not (Test-Path $IndexPath)) {
    Write-Host "[ERROR] index.html tidak ditemukan di $Root" -ForegroundColor Red
    exit 1
}

$Headers = @{
    "User-Agent" = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    "Referer" = "https://football-logos.cc/"
}

function Normalize-Text([string]$s) {
    if (-not $s) { return "" }
    $norm = $s.Normalize([Text.NormalizationForm]::FormD)
    $sb = New-Object Text.StringBuilder
    foreach ($ch in $norm.ToCharArray()) {
        if ([Globalization.CharUnicodeInfo]::GetUnicodeCategory($ch) -ne [Globalization.UnicodeCategory]::NonSpacingMark) {
            [void]$sb.Append($ch)
        }
    }
    $clean = $sb.ToString().ToLower().Trim()
    $clean = [regex]::Replace($clean, "[^a-z0-9]+", " ").Trim()
    return $clean
}

function Get-HtmlText([string]$Url) {
    try {
        $resp = Invoke-WebRequest -Uri $Url -Headers $Headers -UseBasicParsing -TimeoutSec 20
        return $resp.Content
    } catch {
        return $null
    }
}

function Get-BestPngUrl([string]$Html, [int]$PrefSize, [string]$PageUrl) {
    $matches = [regex]::Matches($Html, '(?:href|src)=["'']([^"'']+\.png(?:\?[^"'']*)?)["'']', 'IgnoreCase')
    $list = @()
    foreach ($m in $matches) {
        $u = $m.Groups[1].Value
        $low = $u.ToLower()
        if ($low -match "1200x630|favicon|og-image|banner|shirt|kit|wallpaper|flag|preview|screenshot") { continue }
        if ($u.StartsWith("/")) { $u = "$BaseUrl$u" }
        elseif (-not $u.StartsWith("http")) { $u = "$BaseUrl/$u" }
        $list += $u
    }
    if ($list.Count -eq 0) { return $null }
    foreach ($sz in @("$PrefSize", "256", "128", "512", "700", "64")) {
        foreach ($u in $list) {
            if ($u -match "${sz}x${sz}|/$sz/|-$sz\.|_$sz\.") { return $u }
        }
    }
    return $list[0]
}

function Extract-CollectionItems([string]$Html) {
    $out = @()
    $aMatches = [regex]::Matches($Html, '<a\b([^>]*)>(.*?)</a>', 'IgnoreCase,Singleline')
    foreach ($am in $aMatches) {
        $hrefM = [regex]::Match($am.Groups[1].Value, 'href=["'']([^"'']+)["'']', 'IgnoreCase')
        if (-not $hrefM.Success) { continue }
        $href = $hrefM.Groups[1].Value
        if ($href.StartsWith("/")) { $href = "$BaseUrl$href" }
        if (-not $href.StartsWith($BaseUrl)) { continue }
        $inner = $am.Groups[2].Value
        $imgM = [regex]::Match($inner, '<img\b[^>]*src=["'']([^"'']+)["'']', 'IgnoreCase')
        $img = if ($imgM.Success) { $imgM.Groups[1].Value } else { $null }
        if ($img -and $img.StartsWith("/")) { $img = "$BaseUrl$img" }
        $altM = [regex]::Match($inner, '<img\b[^>]*alt=["'']([^"'']+)["'']', 'IgnoreCase')
        $txt = ([regex]::Replace($inner, '<[^>]+>', ' ') -replace '\s+', ' ').Trim()
        if ($altM.Success -and $altM.Groups[1].Value.Trim()) { $txt = $altM.Groups[1].Value.Trim() }
        $slug = $href.TrimEnd("/").Split("/")[-1]
        if ($txt -or $slug) {
            $out += [pscustomobject]@{ Name = $txt; Slug = $slug; Href = $href; Img = $img }
        }
    }
    return $out
}

function Save-Logo([string[]]$Urls, [string]$Dest, [bool]$Overwrite) {
    if ((Test-Path $Dest) -and ((Get-Item $Dest).Length -gt 100) -and (-not $Overwrite)) { return $true }
    foreach ($u in $Urls) {
        if (-not $u) { continue }
        try {
            Invoke-WebRequest -Uri $u -Headers $Headers -OutFile $Dest -UseBasicParsing -TimeoutSec 20
            if ((Test-Path $Dest) -and ((Get-Item $Dest).Length -gt 100)) { return $true }
        } catch {}
    }
    return $false
}

function Download-FromItem($Item, [string]$Dest, [int]$PrefSize, [bool]$Overwrite) {
    $cUrls = @()
    if ($Item.Img -and ($Item.Img -notmatch "1200x630")) {
        $up = [regex]::Replace($Item.Img, "(64|128|256|512)x\1", "${PrefSize}x${PrefSize}")
        if ($up -ne $Item.Img) { $cUrls += $up }
        $cUrls += $Item.Img
    }
    if ($cUrls.Count -gt 0 -and (Save-Logo $cUrls $Dest $Overwrite)) { return $true }
    $cHtml = Get-HtmlText $Item.Href
    if ($cHtml) {
        $bPng = Get-BestPngUrl $cHtml $PrefSize $Item.Href
        if ($bPng -and (Save-Logo @($bPng) $Dest $Overwrite)) { return $true }
    }
    return $false
}

# Ekstrak CLUBS dari index.html
$indexHtml = Get-Content -Path $IndexPath -Raw -Encoding UTF8
$clubMatch = [regex]::Match($indexHtml, 'const CLUBS = (\[.*?\]);')
if (-not $clubMatch.Success) {
    Write-Host "[ERROR] Data CLUBS tidak ditemukan di index.html" -ForegroundColor Red
    exit 1
}
$Clubs = $clubMatch.Groups[1].Value | ConvertFrom-Json

$DirectClubUrls = @{
    "stuttgart" = "$BaseUrl/germany/vfb-stuttgart/"
    "eibar"     = "$BaseUrl/spain/eibar/"
    "dunkerque" = "$BaseUrl/france/dunkerque/"
    "clermont"  = "$BaseUrl/france/clermont-foot/"
}

$ClubAliases = @{
    "cologne" = @("fc koln", "1 fc koln", "koln", "cologne")
    "koln" = @("fc koln", "1 fc koln", "koln")
    "ferrol" = @("racing club ferrol", "racing ferrol", "ferrol")
    "caen" = @("stade malherbe caen", "sm caen", "caen")
    "chaves" = @("grupo desportivo de chaves", "gd chaves", "chaves")
    "leiria" = @("uniao de leiria", "leiria")
    "viseu" = @("academico de viseu", "viseu")
    "pacos" = @("pacos ferreira", "pacos de ferreira")
    "torreense" = @("s c u torreense", "scu torreense", "torreense")
    "portob" = @("fc porto b", "porto b", "fc porto", "porto")
    "benficab" = @("sl benfica b", "benfica b", "benfica", "sl benfica")
    "casapia" = @("casa pia ac", "casa pia")
    "brescia" = @("brescia", "union brescia")
    "sudtirol" = @("suditrol", "sudtirol", "fc sudtirol")
    "hamburg" = @("hamburger sv", "hsv")
    "gladbach" = @("borussia monchengladbach", "monchengladbach")
    "stpauli" = @("st pauli", "fc st pauli")
    "wolves" = @("wolverhampton wanderers", "wolverhampton", "wolves")
    "westbrom" = @("west bromwich albion", "west brom")
    "qpr" = @("queens park rangers", "qpr")
    "sheffwed" = @("sheffield wednesday")
    "sheffutd" = @("sheffield united")
    "psg" = @("psg", "paris saint germain", "paris sg")
    "guimaraes" = @("vitoria de guimaraes", "vitoria sc", "vitoria guimaraes")
    "nacional" = @("nacional da madeira", "nacional", "cd nacional")
    "avs" = @("avs futebol sad", "avs", "avs futebol")
    "salzburg" = @("red bull salzburg", "rb salzburg", "salzburg")
    "redstarbelgrade" = @("crvena zvezda", "red star belgrade")
    "ulm" = @("ssv ulm 1846 fussball", "ssv ulm", "ulm")
    "regensburg" = @("jahn", "jahn regensburg")
}

$LeaguePages = @(
    @("england/english-premier-league", "premier-league", "Premier League"),
    @("england/efl-championship", "efl-championship", "EFL Championship"),
    @("spain/la-liga", "la-liga", "La Liga"),
    @("spain/la-liga-2", "la-liga-2", "La Liga 2"),
    @("italy/serie-a", "serie-a", "Serie A"),
    @("italy/serie-b", "serie-b", "Serie B"),
    @("germany/bundesliga", "bundesliga", "Bundesliga"),
    @("germany/2-bundesliga", "2-bundesliga", "2. Bundesliga"),
    @("france/ligue-1", "ligue-1", "Ligue 1"),
    @("france/ligue-2", "ligue-2", "Ligue 2"),
    @("portugal/primeira-liga", "primeira-liga", "Primeira Liga"),
    @("portugal", "liga-portugal-2", "Liga Portugal 2")
)

$MainCountryPages = @("england", "spain", "italy", "germany", "france", "portugal")
$CountryPages = @(
    "netherlands", "turkey", "belgium", "scotland", "greece",
    "ukraine", "czech-republic", "austria", "switzerland", "serbia", "croatia", "denmark"
)

$TournamentTargets = @(
    @("ucl", "UEFA Champions League", @("uefa champions league"), "tournaments/uefa-champions-league"),
    @("uel", "UEFA Europa League", @("uefa europa league"), "tournaments/uefa-europa-league"),
    @("uecl", "UEFA Conference League", @("uefa conference league"), "tournaments/uefa-conference-league"),
    @("fa-cup", "FA Cup", @("fa cup"), "england/fa-cup"),
    @("copa-del-rey", "Copa del Rey", @("copa del rey"), "spain/copa-del-rey"),
    @("coppa-italia", "Coppa Italia", @("coppa italia"), "italy/coppa-italia"),
    @("dfb-pokal", "DFB-Pokal", @("dfb pokal"), "germany/dfb-pokal"),
    @("coupe-de-france", "Coupe de France", @("french cup", "coupe de france"), "france/french-cup"),
    @("taca-de-portugal", "Taca de Portugal", @("taca de portugal"), "portugal/taca-de-portugal")
)

Write-Host "=== ArtBola v26 — Auto Logo Downloader ($($Clubs.Count) Klub + Liga + Turnamen) ===" -ForegroundColor Cyan

$PoolByCountry = @{}
$AllItems = @()
$okLiga = 0; $okTour = 0; $okClub = 0

Write-Host "`n[1/3] Mengunduh logo 12 liga..." -ForegroundColor Yellow
foreach ($lp in $LeaguePages) {
    $url = "$BaseUrl/$($lp[0])/"
    $html = Get-HtmlText $url
    if (-not $html) { continue }
    $png = Get-BestPngUrl $html $Size $url
    if ($png -and (Save-Logo @($png) (Join-Path $LigaDir "$($lp[1]).png") $Force)) {
        $okLiga++
        Write-Host "  [OK] Liga: $($lp[2])" -ForegroundColor Green
    }
    $cKey = $lp[0].Split("/")[0]
    if (-not $PoolByCountry.ContainsKey($cKey)) { $PoolByCountry[$cKey] = @() }
    $items = Extract-CollectionItems $html
    $PoolByCountry[$cKey] += $items
    $AllItems += $items
}

Write-Host "`n[2/3] Memindai direktori lengkap negara & mengunduh logo turnamen..." -ForegroundColor Yellow
foreach ($cp in ($MainCountryPages + $CountryPages)) {
    $url = "$BaseUrl/$cp/"
    $html = Get-HtmlText $url
    if (-not $html) { continue }
    $cKey = if ($cp -eq "czech-republic") { "czechia" } else { $cp }
    if (-not $PoolByCountry.ContainsKey($cKey)) { $PoolByCountry[$cKey] = @() }
    $items = Extract-CollectionItems $html
    $PoolByCountry[$cKey] += $items
    $AllItems += $items
}

$tHtml = Get-HtmlText "$BaseUrl/tournaments/"
if ($tHtml) { $AllItems += Extract-CollectionItems $tHtml }

foreach ($tp in $TournamentTargets) {
    $tSlug = $tp[0]; $tName = $tp[1]; $aliases = $tp[2]; $fbPath = $tp[3]
    $dest = Join-Path $TurnamenDir "$tSlug.png"
    if ((Test-Path $dest) -and ((Get-Item $dest).Length -gt 100) -and (-not $Force)) {
        $okTour++
        Write-Host "  [OK] Turnamen: $tName" -ForegroundColor Green
        continue
    }
    $matchedT = $null
    foreach ($al in $aliases) {
        $na = Normalize-Text $al
        foreach ($it in $AllItems) {
            if ((Normalize-Text $it.Name) -eq $na -or (Normalize-Text $it.Slug) -eq $na) {
                $matchedT = $it; break
            }
        }
        if ($matchedT) { break }
    }
    $doneT = $false
    if ($matchedT) { $doneT = Download-FromItem $matchedT $dest $Size $Force }
    if (-not $doneT) {
        $fbUrl = "$BaseUrl/$fbPath/"
        $fbHtml = Get-HtmlText $fbUrl
        if ($fbHtml) {
            $png = Get-BestPngUrl $fbHtml $Size $fbUrl
            if ($png -and (Save-Logo @($png) $dest $Force)) { $doneT = $true }
        }
    }
    if ($doneT) {
        $okTour++
        Write-Host "  [OK] Turnamen: $tName" -ForegroundColor Green
    } else {
        Write-Host "  [MISS] Turnamen: $tName" -ForegroundColor DarkGray
    }
}

Write-Host "`n[3/3] Mengunduh logo $($Clubs.Count) klub..." -ForegroundColor Yellow
$idx = 0
$Missed = @()
foreach ($club in $Clubs) {
    $idx++
    $dest = Join-Path $LogosDir "$($club.id).png"
    if ((Test-Path $dest) -and ((Get-Item $dest).Length -gt 100) -and (-not $Force)) {
        $okClub++
        continue
    }
    $pool = $PoolByCountry[$club.country]
    $targetNorm = Normalize-Text $club.name
    $targetStripped = ([regex]::Replace($targetNorm, '\b(fc|cf|sc|ac|as|ss|ssc|rc|rcd|sd|ud|cd|sl|gd|losc|osc|vfl|vfb|tsg|sv|fsv|bsc|afc|kv|rsc)\b', ' ') -replace '\s+', ' ').Trim()
    $matched = $null
    if ($pool) {
        if ($ClubAliases.ContainsKey($club.id)) {
            foreach ($al in $ClubAliases[$club.id]) {
                $na = Normalize-Text $al
                foreach ($it in $pool) {
                    if ((Normalize-Text $it.Name) -eq $na -or (Normalize-Text $it.Slug) -eq $na) {
                        $matched = $it; break
                    }
                }
                if ($matched) { break }
            }
        }
        if (-not $matched) {
            foreach ($it in $pool) {
                $nName = Normalize-Text $it.Name
                $nSlug = Normalize-Text $it.Slug
                if ($nName -eq $targetNorm -or $nSlug -eq $targetNorm -or $nName -eq $targetStripped -or $nSlug -eq $targetStripped -or $nSlug.Replace(" ","") -eq $club.id) {
                    $matched = $it; break
                }
            }
        }
        if (-not $matched -and $targetStripped.Length -ge 4) {
            foreach ($it in $pool) {
                $nName = Normalize-Text $it.Name
                $nSlug = Normalize-Text $it.Slug
                if ($nName.Contains($targetStripped) -or $nSlug.Contains($targetStripped)) {
                    $matched = $it; break
                }
            }
        }
    }
    $done = $false
    if ($matched) { $done = Download-FromItem $matched $dest $Size $Force }
    if (-not $done -and $DirectClubUrls.ContainsKey($club.id)) {
        $done = Download-FromItem ([pscustomobject]@{ Href = $DirectClubUrls[$club.id]; Img = $null }) $dest $Size $Force
    }
    if ($done) {
        $okClub++
        Write-Host "  [$idx/$($Clubs.Count)] OK: $($club.name)" -ForegroundColor Green
    } else {
        $Missed += "$($club.name) ($($club.id))"
        Write-Host "  [$idx/$($Clubs.Count)] MISS: $($club.name)" -ForegroundColor DarkGray
    }
}

Write-Host "`n=== SELESAI ===" -ForegroundColor Cyan
Write-Host "Klub berhasil    : $okClub / $($Clubs.Count)"
Write-Host "Liga berhasil    : $okLiga / $($LeaguePages.Count)"
Write-Host "Turnamen berhasil: $okTour / $($TournamentTargets.Count)"
if ($Missed.Count -gt 0) {
    Write-Host "Belum ketemu ($($Missed.Count)): $($Missed -join ', ')" -ForegroundColor Yellow
}
Write-Host "Buka index.html di browser — semua logo otomatis tampil!"
