# Native x64 build with the official Windows Oil compiler. No SDK required.
[CmdletBinding()]
param(
    [Parameter(Position=0)][string]$Output = 'out\Cadence.exe',
    [switch]$Workspace,
    [string]$Compiler,
    [string]$OilHome = $env:OIL_HOME
)
$ErrorActionPreference = 'Stop'
if (-not [Environment]::Is64BitOperatingSystem -or $env:OS -ne 'Windows_NT') {
    throw 'Use Windows x64 or cross-build with tools/build-windows.sh.'
}
function Invoke-OilStep([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed with status $LASTEXITCODE" }
}

$destination = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Output)
if ($destination -notlike '*.exe' -or (Test-Path -LiteralPath $destination)) {
    throw 'Supply a fresh .exe output path.'
}
if ($Compiler) { $Compiler = (Resolve-Path -LiteralPath $Compiler).Path }
if ($OilHome) { $OilHome = (Resolve-Path -LiteralPath $OilHome).Path }
$work = Join-Path ([IO.Path]::GetTempPath()) ('crude-' + [guid]::NewGuid())
$null = New-Item -ItemType Directory -Path $work
Push-Location (Join-Path $PSScriptRoot '..')
try {
    if (!$OilHome) { $OilHome = (Resolve-Path ..\oil).Path }
    $pin = (Get-Content -LiteralPath oil.lock -Raw).Trim()
    if ($pin -cnotmatch '^[0-9a-f]{40}$') { throw 'Invalid oil.lock' }
    $archive = Join-Path $work 'oil.tar'
    Invoke-OilStep git @('-C', $OilHome, 'archive', '-o', $archive, $pin,
        'bootstrap/README.md', 'bootstrap/targets/windows', 'docs/releases')
    Invoke-OilStep tar.exe @('-xf', $archive, '-C', $work)
    $header = Get-Content "$work\bootstrap\README.md" -TotalCount 1
    if ($header -notmatch '^# Freestanding Oil (\d+\.\d+\.\d+)$') { throw 'Expected a locked Oil release' }
    $version = $Matches[1]
    $release = Get-Content "$work\docs\releases\v$version.md" -Raw
    if ($release -notmatch 'oil-windows-x64\.exe`\s*\|\s*(\d+)\s*\|\s*`([a-f0-9]{64})`') {
        throw 'Missing Windows compiler checksum in the locked release notes'
    }
    $size = [long]$Matches[1]
    $hash = $Matches[2]
    if (!$Compiler) {
        $Compiler = Join-Path $work 'oil-windows-x64.exe'
        $url = 'https://nearbycoder.github.io/oil/oil-windows-x64.exe?v=' + $hash.Substring(0,12)
        Invoke-WebRequest -Uri $url -OutFile $Compiler -UseBasicParsing
    }
    if ((Get-Item -LiteralPath $Compiler).Length -ne $size -or (Get-FileHash -LiteralPath $Compiler).Hash -ne $hash) {
        throw "Expected the Windows compiler from Oil $version. Pass -Compiler with a matching local copy."
    }
    $target = "$work\bootstrap\targets\windows"
    $common = @("$target\source.oil", "$target\expressions.oil", "$target\statements.oil")
    $rebuilt = "$work\rebuilt.exe"
    Invoke-OilStep $Compiler (@('build') + $common + @("$target\pe.oil", "$target\x64.oil", "$target\main.oil", '-o', $rebuilt))
    if ((Get-FileHash $rebuilt).Hash -ne $hash) { throw 'Windows compiler did not reproduce' }
    Write-Host "Reproduced Oil $version Windows x64 from $pin"
    if ($Workspace) {
        $directory = [IO.Path]::GetDirectoryName($destination)
        $base = [IO.Path]::GetFileNameWithoutExtension($destination)
        $core = Join-Path $directory ($base + 'Core.exe')
        if (Test-Path -LiteralPath $core) { throw "Output exists at $core" }
        $sources = Get-Content examples/workspace/sources.txt
        Invoke-OilStep $rebuilt (@('build') + $sources + @('-o', "$work/ShoalCore.exe"))
        $framework = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
        $refs = @('PresentationFramework','PresentationCore','WindowsBase','UIAutomationProvider','UIAutomationTypes') |
            ForEach-Object { "/reference:$framework\WPF\$_.dll" }
        $checks = @()
        if ($env:CRUDE_TEST_DIR) { $checks = @('/define:CRUDE_DESKTOP_TEST','tests\workspace-win.cs') }
        Invoke-OilStep "$framework\csc.exe" (@('/nologo','/target:winexe','/platform:x64','/optimize+',
            '/win32manifest:tools\desktop\Shoal.manifest',"/out:$work/Shoal.exe",'/reference:System.Web.Extensions.dll','/reference:System.Xaml.dll') +
            $refs + 'tools\desktop\Presenter.cs' + $checks)
        $null = [IO.Directory]::CreateDirectory($directory)
        [IO.File]::Copy("$work/ShoalCore.exe", $core)
        [IO.File]::Copy("$work/Shoal.exe", $destination)
        Write-Host "Built $destination and $core"
        return
    }
    $model = @('src/surface.oil', 'src/semantics.oil', 'src/flex.oil', 'examples/macos/model.oil')
    Invoke-OilStep $rebuilt (@('build') + $model + @('tests/macos.oil', '-o', "$work\model.exe"))
    $tree = Invoke-OilStep "$work\model.exe" @() | ConvertFrom-Json
    if ($tree.children.Count -ne 11 -or $tree.children[4].role -ne 'slider') { throw 'Cadence model mismatch' }
    Invoke-OilStep $rebuilt @('build', 'tools/windows/prepare.oil', '-o', "$work\prepare.exe")
    foreach ($kind in 'pe','x64') {
        Invoke-OilStep "$work\prepare.exe" @($kind, "$target\$kind.oil", "$work\$kind.oil")
    }
    $gui = "$work\crude-win.exe"
    Invoke-OilStep $rebuilt (@('build') + $common + @("$work\pe.oil", "$work\x64.oil",
        'tools/windows/target.oil', "$target\main.oil", '-o', $gui))
    $app = @('tools/windows/api.oil') + $model + @('src/win32.oil', 'examples/windows/views.oil',
        'examples/windows/host.oil', 'examples/windows/preferences.oil', 'examples/windows/main.oil')
    Invoke-OilStep $gui (@('check', '--json') + $app)
    $null = [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($destination))
    Invoke-OilStep $gui (@('build') + $app + @('-o', $destination))
    Write-Host "Built $destination"
} finally {
    Pop-Location
    Remove-Item -LiteralPath $work -Recurse -Force
}
