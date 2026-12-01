# Reinstall a pilot .ttf for Word (per-user font in %LOCALAPPDATA%\Microsoft\Windows\Fonts, registered
# in HKCU). Run after every rebuild + make_ttf, then the Word tests:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\install_word.ps1
#     (default: the 1524 pilot, "Arrighi 1524 Italic (TrueType)", registered since Nov 5)
#   ... install_word.ps1 -Ttf fonts\ttf\Arrighi1526-Italic.ttf -Reg "Arrighi 1526 Italic (TrueType)"
#     (Nov 20: the later italic; the registry value is written if missing)
# Fails (and says so) if Word holds the font open: close Word and rerun.
param(
  [string]$Ttf = (Join-Path $PSScriptRoot '..\fonts\ttf\Arrighi1524-Italic.ttf'),
  [string]$Reg = 'Arrighi 1524 Italic (TrueType)'
)
$src = $Ttf
$dst = Join-Path $env:LOCALAPPDATA ('Microsoft\Windows\Fonts\' + (Split-Path $Ttf -Leaf))
Add-Type -Namespace W -Name F -MemberDefinition @'
[DllImport("gdi32.dll", CharSet=CharSet.Unicode)] public static extern int AddFontResourceW(string f);
[DllImport("gdi32.dll", CharSet=CharSet.Unicode)] public static extern bool RemoveFontResourceW(string f);
[DllImport("user32.dll")] public static extern IntPtr SendMessageTimeout(IntPtr h, uint m, UIntPtr w, IntPtr l, uint fl, uint t, out UIntPtr r);
'@
while ([W.F]::RemoveFontResourceW($dst)) { }
try { Copy-Item $src $dst -Force -ErrorAction Stop } catch { "COPY FAILED (is Word open?): $_"; exit 1 }
$key = 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts'
if (-not (Get-ItemProperty $key -Name $Reg -ErrorAction SilentlyContinue)) {
  New-ItemProperty $key -Name $Reg -Value $dst -PropertyType String | Out-Null; "registry value added: $Reg"
}
$n = [W.F]::AddFontResourceW($dst)
$r = [UIntPtr]::Zero
[void][W.F]::SendMessageTimeout([IntPtr]0xffff, 0x001D, [UIntPtr]::Zero, [IntPtr]::Zero, 2, 5000, [ref]$r)
$ok = Get-ItemProperty $key -Name $Reg -ErrorAction SilentlyContinue
"installed $dst $((Get-Item $dst).Length) bytes, $((Get-Item $dst).LastWriteTime); AddFontResource -> $n; registry: $(if ($ok) {'ok'} else {'MISSING'})"
