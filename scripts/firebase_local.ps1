param(
    [ValidateSet('start', 'export', 'version')]
    [string]$Mode = 'start',
    [string]$ImportPath,
    [string]$ExportPath,
    [switch]$ConfirmFresh,
    [switch]$UseFirestoreFallback
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$cli = Join-Path $repo 'node_modules/firebase-tools/lib/bin/firebase.js'
$python = Join-Path $repo '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $cli)) { throw 'Install the pinned Firebase CLI with npm ci.' }
if (-not (Test-Path -LiteralPath $python)) { throw 'Create the local Python virtual environment first.' }
. (Join-Path $PSScriptRoot 'demo_env.ps1')
& $python (Join-Path $PSScriptRoot 'local_emulators.py')
if ($LASTEXITCODE -ne 0) { throw 'Unsafe local environment.' }

$toolDir = Join-Path $repo '.tools'
$env:XDG_CONFIG_HOME = Join-Path $toolDir 'config'
$env:FIREBASE_EMULATORS_PATH = Join-Path $toolDir 'firebase-emulators'
$env:CI = 'true'
$env:NO_PROXY = (@($env:NO_PROXY, '127.0.0.1', 'localhost', '::1') -ne '') -join ','
if ($Mode -eq 'version') {
    & node $cli --version
    exit $LASTEXITCODE
}

function Get-RepoExportPath([string]$RequestedPath) {
    $exportRoot = [IO.Path]::GetFullPath((Join-Path $repo 'emulator-data'))
    $target = [IO.Path]::GetFullPath((Join-Path $repo $RequestedPath))
    if (-not $target.StartsWith($exportRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Use a child path of emulator-data/ for import or export.'
    }
    for ($parent = $target; $parent.Length -ge $exportRoot.Length; $parent = [IO.Path]::GetDirectoryName($parent)) {
        $item = Get-Item -LiteralPath $parent -Force -ErrorAction SilentlyContinue
        if ($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Use a regular directory path. Reparse point: $parent"
        }
    }
    return $target
}

$previousBinary = $env:FIRESTORE_EMULATOR_BINARY_PATH
$previousJavaHome = $env:JAVA_HOME
$previousPath = $env:Path
Push-Location -LiteralPath $repo
try {
    $common = @('--project', 'demo-bhashakarya', '--config', (Join-Path $repo 'firebase.json'))
    if ($Mode -eq 'export') {
        if (-not $ExportPath -or $ImportPath -or $ConfirmFresh -or $UseFirestoreFallback) { throw 'Export requires only -ExportPath.' }
        $target = Get-RepoExportPath $ExportPath
        if (Test-Path -LiteralPath $target) { throw 'Choose a new export directory to preserve existing data.' }
        & node $cli emulators:export $target @common
        exit $LASTEXITCODE
    }

    if ($ExportPath) { throw 'Use -Mode export for an explicit export.' }
    if ($ImportPath -and $ConfirmFresh) { throw 'Choose import or a fresh emulator session.' }
    if (-not $ImportPath -and -not $ConfirmFresh -and (Test-Path -LiteralPath 'emulator-data')) {
        throw 'Saved local exports exist. Use -ImportPath or explicitly opt into an empty session with -ConfirmFresh.'
    }
    if ($ImportPath) {
        $target = Get-RepoExportPath $ImportPath
        if (-not (Test-Path -LiteralPath (Join-Path $target 'firebase-export-metadata.json') -PathType Leaf)) {
            throw 'Firebase export metadata missing at the selected path.'
        }
        $importArg = @('--import', $target)
    } else {
        $importArg = @()
    }

    $cfg = Get-Content -LiteralPath 'firebase.json' -Raw | ConvertFrom-Json
    $rc = Get-Content -LiteralPath '.firebaserc' -Raw | ConvertFrom-Json
    if ($rc.projects.default -cne 'demo-bhashakarya' -or $cfg.emulators.singleProjectMode -ne $true) {
        throw 'Local Firebase configuration must use demo-bhashakarya in single-project mode.'
    }
    foreach ($pair in @(@('firestore', 8080), @('auth', 9099), @('ui', 4000), @('hub', 4400))) {
        $entry = $cfg.emulators.($pair[0])
        if ($entry.host -cne '127.0.0.1' -or $entry.port -ne [int]$pair[1]) {
            throw "Unexpected emulator host or port: $($pair[0])."
        }
    }
    $ports = @(4400, 4500, 8080, 9099, 9150)
    if (-not $UseFirestoreFallback) { $ports += 4000 }
    foreach ($port in $ports) {
        $probe = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $port)
        $probe.ExclusiveAddressUse = $true
        try { $probe.Start() } catch { throw "Local port $port is already in use or unavailable." } finally { $probe.Stop() }
    }

    $workspaceJdk = Get-ChildItem -LiteralPath (Join-Path $toolDir 'java') -Directory -ErrorAction SilentlyContinue |
        Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'bin/javac.exe') } |
        Sort-Object Name -Descending | Select-Object -First 1
    if ($workspaceJdk -and -not $UseFirestoreFallback) { $env:JAVA_HOME = $workspaceJdk.FullName }
    $minimumJava = 21
    if ($env:FIRESTORE_EMULATOR_BINARY_PATH) {
        throw 'Unset FIRESTORE_EMULATOR_BINARY_PATH. This wrapper sets its own verified override when requested.'
    }
    if ($UseFirestoreFallback) {
        $minimumJava = 25
        $java25 = Get-ChildItem -LiteralPath (Join-Path $toolDir 'java25') -Directory -ErrorAction SilentlyContinue |
            Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'bin/java.exe') } |
            Sort-Object Name -Descending | Select-Object -First 1
        if ($java25) { $env:JAVA_HOME = $java25.FullName }
        $componentDir = Join-Path $toolDir 'cloud-sdk-firestore/platform/cloud-firestore-emulator'
        $component = Join-Path $componentDir 'cloud-firestore-emulator.jar'
        $expected = 'B78D94625C055F3598A0117F1151487366E74EB9CE27D69068A78E8871012F99'
        if (-not (Test-Path -LiteralPath $component -PathType Leaf) -or (Get-FileHash -LiteralPath $component).Hash -ne $expected) {
            throw 'The fallback requires the pinned Google Cloud SDK Firestore 1.23.0 component. See docs/LOCAL_SETUP.md.'
        }
        # The official SDK JAR has a classpath entry point. Firebase CLI invokes java -jar.
        $launcher = Join-Path $componentDir 'firebase-local-launcher.jar'
        & $python -c "import sys; from zipfile import ZipFile; z=ZipFile(sys.argv[1],'w'); z.writestr('META-INF/MANIFEST.MF','Manifest-Version: 1.0\nMain-Class: com.google.cloud.datastore.emulator.firestore.CloudFirestore\nClass-Path: cloud-firestore-emulator.jar\n\n'); z.close()" $launcher
        if ($LASTEXITCODE -ne 0) { throw 'Unable to create the local Firestore launcher.' }
        $env:FIRESTORE_EMULATOR_BINARY_PATH = $launcher
        $fallbackConfig = (New-Item -ItemType Directory -Force (Join-Path $toolDir 'firebase-fallback-config')).FullName
        Copy-Item -LiteralPath @('firestore.rules','firestore.indexes.json') -Destination $fallbackConfig
        $cfg.emulators.ui.enabled = $false
        $configPath = Join-Path $fallbackConfig 'firebase.json'
        [IO.File]::WriteAllText($configPath, ($cfg | ConvertTo-Json -Depth 12))
        $common = @('--project', 'demo-bhashakarya', '--config', $configPath)
    }
    if ($env:JAVA_HOME -and (Test-Path -LiteralPath (Join-Path $env:JAVA_HOME 'bin/java.exe'))) {
        $env:Path = (Join-Path $env:JAVA_HOME 'bin') + [IO.Path]::PathSeparator + $env:Path
    }
    $javaVersion = (& cmd.exe /d /c 'java -version 2>&1' | Out-String)
    if ($LASTEXITCODE -ne 0 -or $javaVersion -notmatch 'version "(\d+)' -or [int]$Matches[1] -lt $minimumJava) {
        throw "Java $minimumJava or later is required. See docs/LOCAL_SETUP.md."
    }

    & node $cli emulators:start --only firestore,auth @common @importArg
    exit $LASTEXITCODE
} finally {
    [Environment]::SetEnvironmentVariable('FIRESTORE_EMULATOR_BINARY_PATH', $previousBinary, 'Process')
    [Environment]::SetEnvironmentVariable('JAVA_HOME', $previousJavaHome, 'Process')
    [Environment]::SetEnvironmentVariable('Path', $previousPath, 'Process')
    Pop-Location
}
