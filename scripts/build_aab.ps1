<#
.SYNOPSIS
  都市別Google Play向けrelease AABを作成します。

.DESCRIPTION
  Tokyo / Sendai を同じコードベースから別applicationIdでビルドします。
  flavorとAPP_CITYは必ず同じ値を渡し、アプリ起動時にも不一致をfail-fastします。
  Tokyo / Sendai releaseはGoogle Drive上の都市別API endpointファイルを
  起動時に必ず読み込みます。
  Android Maps API key は環境変数 GOOGLE_MAPS_ANDROID_API_KEY からのみ受け取り、
  release AABでは未設定を許可しません。
  pubspec.yaml の build number を読み、次の番号 (+1) でAABを作成します。
  AAB生成成功後にのみ pubspec.yaml の build number をその番号へ更新します。

.EXAMPLE
  $env:GOOGLE_MAPS_ANDROID_API_KEY='AIza...'
  .\scripts\build_aab.ps1 -City tokyo

.EXAMPLE
  $env:GOOGLE_MAPS_ANDROID_API_KEY='AIza...'
  .\scripts\build_aab.ps1 -City sendai
#>

[CmdletBinding()]
param(
    [Parameter()]
    [ValidateSet('tokyo', 'sendai')]
    [string]$City = 'tokyo',

    [switch]$ValidationOnly,

    [switch]$GitHubRelease
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

. (Join-Path $PSScriptRoot 'android_build_toolchain.ps1')
$toolchain = Assert-AndroidBuildToolchain -ExpectedFlutterVersion '3.47.9' -ExpectedJavaMajor 17
$flutterExecutable = $toolchain.FlutterCommand

# Validation artifacts are CI-only and must never request production ads.
if ($ValidationOnly -and $GitHubRelease) {
    throw 'ValidationOnly and GitHubRelease are mutually exclusive.'
}
if ($ValidationOnly) {
    if ($env:GITHUB_ACTIONS -ne 'true' -or $env:GOOGLE_MAPS_ANDROID_API_KEY -ne 'ci-build-check-only') {
        throw 'ValidationOnly is restricted to CI with the validation Maps key.'
    }
    $productionAds = 'false'
}
elseif ($GitHubRelease) {
    if ($env:GITHUB_ACTIONS -ne 'true' -or
        $env:GITHUB_EVENT_NAME -ne 'workflow_dispatch' -or
        $env:GITHUB_REF -ne 'refs/heads/main' -or
        $env:GITHUB_WORKFLOW_REF -ne "$env:GITHUB_REPOSITORY/.github/workflows/android_release_aab.yml@refs/heads/main") {
        throw 'GitHubRelease is restricted to the dedicated manual Android release workflow on main.'
    }
    if ($env:GOOGLE_MAPS_ANDROID_API_KEY -eq 'ci-build-check-only') {
        throw 'GitHubRelease requires a real restricted Maps key.'
    }
    $productionAds = 'true'
}
else {
    if ($env:GOOGLE_MAPS_ANDROID_API_KEY -eq 'ci-build-check-only' -or $env:GITHUB_ACTIONS -eq 'true') {
        throw 'Store AAB builds require a real restricted Maps key and must not use the CI validation environment.'
    }
    $productionAds = 'true'
}

if ($City -eq 'sendai') {
    throw 'Sendai is pending. See docs/sendai-pending.md before resuming builds.'
}

function Assert-LastExitCode {
    param(
        [Parameter(Mandatory = $true)]
        [string]$CommandName
    )

    if ($LASTEXITCODE -ne 0) {
        throw "$CommandName failed with exit code $LASTEXITCODE."
    }
}

if ([string]::IsNullOrWhiteSpace($env:GOOGLE_MAPS_ANDROID_API_KEY)) {
    throw 'GOOGLE_MAPS_ANDROID_API_KEY is required. Create a restricted Android Maps key in your personal Google Cloud project and set it in this shell.'
}

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$pubspec = Join-Path $repoRoot 'pubspec.yaml'
$keyProperties = Join-Path $repoRoot 'android\key.properties'
$variantName = "${City}Release"
$aabName = "app-${City}-release.aab"
$aabPath = Join-Path $repoRoot "build\app\outputs\bundle\$variantName\$aabName"

if (-not (Test-Path -LiteralPath $pubspec -PathType Leaf)) {
    throw "pubspec.yaml was not found: $pubspec"
}

if (-not (Test-Path -LiteralPath $keyProperties -PathType Leaf)) {
    throw "Android release signing file was not found: $keyProperties"
}

$pubspecContent = [System.IO.File]::ReadAllText($pubspec)
$versionPattern = '(?m)^version:[ \t]*([0-9]+[.][0-9]+[.][0-9]+)[+]([1-9][0-9]*)[ \t]*(\r?)$'
$versionMatches = [regex]::Matches($pubspecContent, $versionPattern)
if ($versionMatches.Count -ne 1) {
    throw "Expected exactly one pubspec version line in MAJOR.MINOR.PATCH+BUILD format, found $($versionMatches.Count)."
}

$versionMatch = $versionMatches[0]
$appVersion = $versionMatch.Groups[1].Value
$currentBuildNumberText = $versionMatch.Groups[2].Value
$currentBuildNumber = [Int64]0
if (-not [Int64]::TryParse($currentBuildNumberText, [ref]$currentBuildNumber)) {
    throw "pubspec build number is not a valid Int64: $currentBuildNumberText"
}
if ($currentBuildNumber -eq [Int64]::MaxValue) {
    throw 'pubspec build number cannot be incremented because it is already Int64.MaxValue.'
}
$nextBuildNumber = $currentBuildNumber + 1

Write-Host "Repository : $repoRoot"
Write-Host "City       : $City"
Write-Host 'API source : Google Drive runtime config'
Write-Host "Maps key   : configured"
Write-Host "Version    : $appVersion+$currentBuildNumber -> $appVersion+$nextBuildNumber"
Write-Host "Output     : $aabPath"

Push-Location $repoRoot
try {
    & $flutterExecutable clean
    Assert-LastExitCode 'flutter clean'

    & $flutterExecutable pub get
    Assert-LastExitCode 'flutter pub get'

    & $flutterExecutable analyze --no-fatal-infos --no-fatal-warnings
    Assert-LastExitCode 'flutter analyze'

    & $flutterExecutable build appbundle `
        --release `
        --flavor $City `
        --dart-define="APP_CITY=$City" `
        --dart-define="TOEIGO_PRODUCTION_ADS=$productionAds" `
        --dart-define=OSM_AUTO_STATION_ENTRANCES=true `
        --build-name $appVersion `
        --build-number $nextBuildNumber
    Assert-LastExitCode 'flutter build appbundle'

    if (-not (Test-Path -LiteralPath $aabPath -PathType Leaf)) {
        throw "AAB build reported success but output was not found: $aabPath"
    }

    $aab = Get-Item -LiteralPath $aabPath
    $sizeMb = [Math]::Round($aab.Length / 1MB, 2)

    $pubspecAfterBuild = [System.IO.File]::ReadAllText($pubspec)
    $afterMatches = [regex]::Matches($pubspecAfterBuild, $versionPattern)
    if ($afterMatches.Count -ne 1) {
        throw "pubspec version line changed during the build; expected exactly one valid version line, found $($afterMatches.Count)."
    }

    $afterMatch = $afterMatches[0]
    $afterAppVersion = $afterMatch.Groups[1].Value
    $afterBuildNumber = $afterMatch.Groups[2].Value
    if ($afterAppVersion -ne $appVersion -or $afterBuildNumber -ne $currentBuildNumberText) {
        throw "pubspec version changed during the build. Expected $appVersion+$currentBuildNumberText, found $afterAppVersion+$afterBuildNumber. Refusing to overwrite it."
    }

    $lineEndingPrefix = $afterMatch.Groups[3].Value
    $nextVersionLine = "version: $appVersion+$nextBuildNumber$lineEndingPrefix"
    $updatedPubspec = $pubspecAfterBuild.Substring(0, $afterMatch.Index) +
        $nextVersionLine +
        $pubspecAfterBuild.Substring($afterMatch.Index + $afterMatch.Length)

    $tempPubspec = Join-Path $repoRoot ("pubspec.yaml.tmp.{0}" -f [Guid]::NewGuid().ToString('N'))
    try {
        $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
        [System.IO.File]::WriteAllText($tempPubspec, $updatedPubspec, $utf8NoBom)
        Move-Item -LiteralPath $tempPubspec -Destination $pubspec -Force
    }
    finally {
        if (Test-Path -LiteralPath $tempPubspec) {
            Remove-Item -LiteralPath $tempPubspec -Force
        }
    }

    Write-Host ''
    Write-Host 'AAB build completed.'
    Write-Host "City    : $City"
    Write-Host "Version : $appVersion+$nextBuildNumber"
    Write-Host "Path    : $($aab.FullName)"
    Write-Host "Size    : $sizeMb MB"
}
finally {
    Pop-Location
}
