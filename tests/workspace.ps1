param([Parameter(Mandatory=$true)][string]$App)
$ErrorActionPreference = 'Stop'
if (!$env:CRUDE_TEST_DIR) { throw 'Set CRUDE_TEST_DIR to a new, empty test folder before building.' }
foreach ($run in 1,2) {
    $p = Start-Process -FilePath $App -PassThru
    if (!$p.WaitForExit(30000)) { $p.Kill(); throw 'Window did not exit' }
    if ($p.ExitCode) {
        $report = Join-Path $env:CRUDE_TEST_DIR 'failure.txt'
        if (Test-Path -LiteralPath $report) { Get-Content -LiteralPath $report }
        throw "Failed native test $run with exit code $($p.ExitCode)"
    }
}
Get-Content "$env:CRUDE_TEST_DIR/restored.txt"
Get-Content "$env:CRUDE_TEST_DIR/memory.txt"
