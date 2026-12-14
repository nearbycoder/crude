# Exercise actual HWND controls. Locate only windows owned by this child.
param([Parameter(Mandatory=$true)][string]$App)
$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public static class CadenceTest {
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr FindWindowEx(IntPtr parent, IntPtr after, string type, string title);
    [DllImport("user32.dll")]
    static extern uint GetWindowThreadProcessId(IntPtr window, out uint pid);
    [DllImport("user32.dll")]
    public static extern IntPtr GetDlgItem(IntPtr window, int id);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr SendMessage(IntPtr window, int msg, IntPtr wp, StringBuilder text);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern IntPtr SendMessage(IntPtr window, int msg, IntPtr wp, IntPtr lp);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern bool PostMessage(IntPtr window, int msg, IntPtr wp, IntPtr lp);
    [DllImport("user32.dll")]
    public static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll")]
    public static extern bool MoveWindow(IntPtr hwnd, int x, int y, int w, int h, bool repaint);
    [DllImport("user32.dll")]
    static extern bool GetWindowRect(IntPtr hwnd, out Rect bounds);
    struct Rect { public int left, top, right, bottom; }
    public static int Width(IntPtr hwnd) {
        Rect rect;
        if (!GetWindowRect(hwnd, out rect)) throw new Exception("Missing bounds");
        return rect.right - rect.left;
    }
    public static IntPtr Window(int pid, string caption) {
        IntPtr current = IntPtr.Zero;
        while ((current = FindWindowEx(IntPtr.Zero, current, "Crude.Cadence", caption)) != IntPtr.Zero) {
            uint owner;
            GetWindowThreadProcessId(current, out owner);
            if (owner == pid) return current;
        }
        return IntPtr.Zero;
    }
    public static string Label(IntPtr window, int id) {
        var text = new StringBuilder(96);
        SendMessage(GetDlgItem(window, id), 13, new IntPtr(text.Capacity), text);
        return text.ToString();
    }
    public static void Click(IntPtr window, int id) {
        var control = GetDlgItem(window, id);
        if (control == IntPtr.Zero) throw new Exception("No control " + id);
        SendMessage(control, 245, IntPtr.Zero, IntPtr.Zero);
    }
}
'@
function Wait-Cadence([scriptblock]$Condition, [string]$Description) {
    $timer = [Diagnostics.Stopwatch]::StartNew()
    while (!(& $Condition)) {
        if ($process.HasExited -or $timer.Elapsed.TotalSeconds -gt 6) {
            throw "Cadence failed to $Description (exit $($process.ExitCode))"
        }
        Start-Sleep -Milliseconds 20
    }
}
function Assert-Caption([IntPtr]$Window, [int]$Id, [string]$Expected) {
    $text = [CadenceTest]::Label($Window, $Id)
    if ($text -cne $Expected) { throw "Control $Id read '$text', expected '$Expected'" }
}
# Give both launches a private profile. Never change a developer's timer.
$profileDir = Join-Path ([IO.Path]::GetTempPath()) ('cadence-test-' + [guid]::NewGuid())
$null = New-Item -ItemType Directory -Path $profileDir
$startInfo = New-Object Diagnostics.ProcessStartInfo
$startInfo.FileName = (Resolve-Path -LiteralPath $App).Path
$startInfo.UseShellExecute = $false
$startInfo.EnvironmentVariables['LOCALAPPDATA'] = $profileDir
$process = $null
try {
    $process = [Diagnostics.Process]::Start($startInfo)
    Wait-Cadence { [CadenceTest]::IsWindowVisible([CadenceTest]::Window($process.Id, 'Cadence')) } 'open the main window'
    $main = [CadenceTest]::Window($process.Id, 'Cadence')
    $mini = [CadenceTest]::Window($process.Id, 'Cadence mini')
    $menu = [CadenceTest]::Window($process.Id, 'Cadence menu')
    Wait-Cadence { [CadenceTest]::Label($main, 1) -eq '25:00' } 'show the initial time'
    Assert-Caption $main 2 'Start'
    $clock = [CadenceTest]::GetDlgItem($main, 1)
    $width = [CadenceTest]::Width($clock)
    if (![CadenceTest]::MoveWindow($main, 20, 20, 780, 530, $true)) { throw 'Resize failed' }
    Wait-Cadence { [CadenceTest]::Width($clock) -ne $width } 'relayout after resizing'
    [CadenceTest]::Click($main, 2)
    Assert-Caption $main 2 'Pause'
    Wait-Cadence { [CadenceTest]::Label($main, 1) -like '24:*' } 'tick'
    [CadenceTest]::Click($main, 6)
    Wait-Cadence { [CadenceTest]::IsWindowVisible($mini) } 'show mini'
    [CadenceTest]::Click($mini, 2)
    Assert-Caption $main 2 'Start'
    Assert-Caption $mini 1 ([CadenceTest]::Label($main, 1))
    [CadenceTest]::Click($main, 7)
    Wait-Cadence { [CadenceTest]::IsWindowVisible($menu) } 'show menu'
    [CadenceTest]::Click($menu, 3)
    [CadenceTest]::Click($mini, 4)
    foreach ($window in $main,$mini,$menu) {
        Assert-Caption $window 1 '25:00'
        Assert-Caption $window 4 'Tide'
    }
    $slider = [CadenceTest]::GetDlgItem($main, 5)
    $null = [CadenceTest]::SendMessage($slider, 1029, [IntPtr]1, [IntPtr]42)
    $null = [CadenceTest]::SendMessage($main, 276, [IntPtr]8, $slider)
    Assert-Caption $mini 1 '42:00'
    $play = [CadenceTest]::GetDlgItem($menu, 2)
    $null = [CadenceTest]::PostMessage($play, 256, [IntPtr]32, [IntPtr]1)
    $null = [CadenceTest]::PostMessage($play, 257, [IntPtr]32, [IntPtr]0)
    Wait-Cadence { [CadenceTest]::Label($main, 2) -eq 'Pause' } 'activate through Space'
    $null = [CadenceTest]::SendMessage($menu, 16, [IntPtr]0, [IntPtr]0)
    if ([CadenceTest]::IsWindowVisible($menu)) { throw 'Menu failed to close' }
    $null = [CadenceTest]::PostMessage($main, 16, [IntPtr]0, [IntPtr]0)
    if (!$process.WaitForExit(5000) -or $process.ExitCode -ne 0) { throw 'Failed to quit cleanly' }
    if (!(Test-Path -LiteralPath "$profileDir\Crude.Cadence.ini")) { throw 'No saved timer' }
    $process.Dispose()
    $process = $null
    $process = [Diagnostics.Process]::Start($startInfo)
    Wait-Cadence { [CadenceTest]::IsWindowVisible([CadenceTest]::Window($process.Id, 'Cadence')) } 'reopen'
    $main = [CadenceTest]::Window($process.Id, 'Cadence')
    Wait-Cadence { [CadenceTest]::Label($main, 2) -eq 'Pause' } 'resume the countdown'
    Assert-Caption $main 4 'Tide'
    Assert-Caption $main 9 '42 min'
    $null = [CadenceTest]::PostMessage($main, 16, [IntPtr]0, [IntPtr]0)
    if (!$process.WaitForExit(5000) -or $process.ExitCode -ne 0) { throw 'Failed to quit after restore' }
    Write-Host 'Verified native windows, resize, timer, controls, keyboard, shared state, clean exit and restore'
} finally {
    if ($process) {
        if (!$process.HasExited) { $process.Kill() }
        $process.Dispose()
    }
    Remove-Item -LiteralPath $profileDir -Recurse -Force
}
