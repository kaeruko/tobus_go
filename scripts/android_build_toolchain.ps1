function Get-AndroidJavaRuntime {
    param([Parameter(Mandatory = $true)][string]$JavaCommand)

    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = $JavaCommand
    $start.Arguments = '-XshowSettings:properties -version'
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $start
    try {
        [void]$process.Start()
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        if (-not $process.WaitForExit(15000)) {
            $process.Kill()
            throw "Java version inspection timed out: $JavaCommand"
        }
        if ($process.ExitCode -ne 0) {
            throw "Java version inspection failed with exit code $($process.ExitCode): $JavaCommand"
        }
        $text = $stdout.GetAwaiter().GetResult() + "`n" + $stderr.GetAwaiter().GetResult()
        $version = [regex]::Match($text, '(?m)^\s*java[.]version\s*=\s*(\S+)')
        if (-not $version.Success) {
            throw "Java version inspection did not report java.version: $JavaCommand"
        }
        return [pscustomobject]@{ Version = $version.Groups[1].Value; Command = $JavaCommand }
    }
    finally {
        $process.Dispose()
    }
}

function Assert-AndroidBuildToolchain {
    param(
        [string]$ExpectedFlutterVersion = '3.47.9',
        [int]$ExpectedJavaMajor = 17
    )

    $flutter = Get-Command flutter -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($null -eq $flutter) {
        throw "Flutter $ExpectedFlutterVersion is required on PATH. No clean/pub get/build was run."
    }
    $versionOutput = & $flutter.Source --version --machine 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Flutter SDK inspection failed: $($flutter.Source). No clean/pub get/build was run."
    }
    try {
        $sdk = ($versionOutput -join "`n") | ConvertFrom-Json -ErrorAction Stop
    }
    catch {
        throw "Flutter SDK inspection did not return valid JSON: $($flutter.Source)"
    }
    $versionProperty = $sdk.PSObject.Properties['frameworkVersion']
    if ($null -eq $versionProperty -or $versionProperty.Value -ne $ExpectedFlutterVersion) {
        $found = if ($null -eq $versionProperty) { 'unknown' } else { $versionProperty.Value }
        throw "Flutter $ExpectedFlutterVersion is required; found $found at $($flutter.Source). No clean/pub get/build was run."
    }

    $java = Get-Command java -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($null -eq $java) {
        throw "Java $ExpectedJavaMajor is required on PATH. No clean/pub get/build was run."
    }
    $pathJava = Get-AndroidJavaRuntime -JavaCommand $java.Source
    if (($pathJava.Version -split '[.]')[0] -ne [string]$ExpectedJavaMajor) {
        throw "Java $ExpectedJavaMajor is required on PATH; found $($pathJava.Version) at $($java.Source). No clean/pub get/build was run."
    }
    if ([string]::IsNullOrWhiteSpace($env:JAVA_HOME)) {
        throw "JAVA_HOME must point to Java $ExpectedJavaMajor. No clean/pub get/build was run."
    }
    $javaName = if ([Environment]::OSVersion.Platform -eq 'Win32NT') { 'java.exe' } else { 'java' }
    $homeJavaPath = Join-Path $env:JAVA_HOME "bin/$javaName"
    if (-not (Test-Path -LiteralPath $homeJavaPath -PathType Leaf)) {
        throw "JAVA_HOME does not contain bin/$javaName. No clean/pub get/build was run."
    }
    $homeJava = Get-AndroidJavaRuntime -JavaCommand $homeJavaPath
    if (($homeJava.Version -split '[.]')[0] -ne [string]$ExpectedJavaMajor) {
        throw "JAVA_HOME must point to Java $ExpectedJavaMajor; found $($homeJava.Version). No clean/pub get/build was run."
    }

    # JAVA_HOME alone is insufficient: Flutter can prefer Android Studio's JDK.
    # config --machine reports the JDK actually selected by this Flutter SDK.
    $configOutput = & $flutter.Source config --machine 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Flutter Java selection inspection failed: $($flutter.Source)"
    }
    try {
        $config = ($configOutput -join "`n") | ConvertFrom-Json -ErrorAction Stop
    }
    catch {
        throw 'Flutter Java selection inspection did not return valid JSON.'
    }
    $jdkProperty = $config.PSObject.Properties['jdk-dir']
    if ($null -eq $jdkProperty -or [string]::IsNullOrWhiteSpace($jdkProperty.Value)) {
        throw "Flutter did not report its selected JDK. Configure Flutter to use Java $ExpectedJavaMajor before building."
    }
    $flutterJavaPath = Join-Path $jdkProperty.Value "bin/$javaName"
    if (-not (Test-Path -LiteralPath $flutterJavaPath -PathType Leaf)) {
        throw "Flutter's selected JDK does not contain bin/$javaName."
    }
    $flutterJava = Get-AndroidJavaRuntime -JavaCommand $flutterJavaPath
    if (($flutterJava.Version -split '[.]')[0] -ne [string]$ExpectedJavaMajor) {
        throw "Flutter must use Java $ExpectedJavaMajor; selected $($flutterJava.Version) at $flutterJavaPath. No clean/pub get/build was run."
    }

    Write-Host "Flutter SDK: $($sdk.frameworkVersion) ($($flutter.Source))"
    Write-Host "Java PATH  : $($pathJava.Version) ($($java.Source))"
    Write-Host "Flutter JDK: $($flutterJava.Version) ($flutterJavaPath)"
    return [pscustomobject]@{
        FlutterCommand = $flutter.Source
        FlutterVersion = $sdk.frameworkVersion
        JavaCommand = $java.Source
        JavaVersion = $pathJava.Version
        FlutterJavaCommand = $flutterJavaPath
    }
}
