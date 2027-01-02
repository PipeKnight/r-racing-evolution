# Builds the EXE for check_marked_setup.py --built: the setup in folders with square brackets and letters of several languages, up to the compiled game.
# WITHOUT BUSYBOX: its site refuses GitHub's machines, and this test respects that. In a copy of the sources BusyBox is taken off the list of tools, not
# replaced and not looked for elsewhere. The backend's own switch PS2_SHARED_RUNTIME=0 builds the runtime inside the game's folder, which needs no cksum, and
# one line of cxx.sh may go without stat. Everything else is the player's way. The idea is from wrc-rally-evolved a1a8840.
# NOT TESTED WITH IT: the download and check of BusyBox, the hard link to the disc image (ln), the shared runtime, the remembered choice of the compiler (stat).
param([Parameter(Mandatory)][string]$BackendArchive, [Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$BackendArchive = (Resolve-Path -LiteralPath $BackendArchive).Path
$output = [IO.Directory]::CreateDirectory($Destination).FullName
$copy = [IO.Directory]::CreateDirectory((Join-Path $output 'sources')).FullName
foreach ($name in 'scripts', 'patches', 'third_party', 'store-art', 'recomplauncher.json', 'LICENSE') {
    Copy-Item -Recurse -LiteralPath (Join-Path $root $name) -Destination $copy
}

function Edit-Copy([string]$Name, [string]$Old, [string]$New) {
    $path = Join-Path $copy "scripts/$Name"
    $bytes = [IO.File]::ReadAllBytes($path)
    $mark = $bytes.Length -gt 2 -and $bytes[0] -eq 0xEF
    $text = [IO.File]::ReadAllText($path)
    if ($text.Split([string[]]@($Old), 'None').Count -ne 2) { throw "$Name has changed, this test does not find its place: $Old" }
    [IO.File]::WriteAllText($path, $text.Replace($Old, $New), (New-Object Text.UTF8Encoding $mark))
}
Edit-Copy 'VerifiedTools.ps1' '$pending = @($tools | Where-Object { ![ToolIntegrity]' '$pending = @($tools | Where-Object { $_.Name -ne ''busybox'' -and ![ToolIntegrity]'
Edit-Copy 'Run-Windows.ps1' '$env:MSYSTEM = ''MINGW64''' '$env:MSYSTEM = ''MINGW64''; $env:PS2_SHARED_RUNTIME = ''0'''
Edit-Copy 'Run-Windows.ps1' "-Keep 'PSExecutionPolicyPreference', 'MSYSTEM'," "-Keep 'PS2_SHARED_RUNTIME', 'PSExecutionPolicyPreference', 'MSYSTEM',"
$patch = @'
diff --git a/scripts/cxx.sh b/scripts/cxx.sh
--- a/scripts/cxx.sh
+++ b/scripts/cxx.sh
@@ -57,7 +57,7 @@
     echo "no clang C++ compiler with <format> found: install clang 17+ with libc++ (e.g. clang-19 libc++-19-dev; macOS: Xcode's clang), or point CXX at one" >&2
     exit 1
   fi
-  cxx_stamp=$(cxx_stat "$cxx")
+  cxx_stamp=$(cxx_stat "$cxx") || true  # this test has no stat
   if [ -n "$cxx_stamp" ] && mkdir -p "$(dirname "$cxx_cache")" 2> /dev/null; then
     printf '%s\n%s\n%s\n%s\nclang-vector\n' "${CXX:-}" "$cxx" "$cxx_stamp" "$stdlib" > "$cxx_cache.$$" 2> /dev/null && mv -f "$cxx_cache.$$" "$cxx_cache" 2> /dev/null || rm -f "$cxx_cache.$$"
   fi
'@
[IO.File]::WriteAllText((Join-Path $copy 'patches/zzz-test-without-stat.patch'), $patch.Replace("`r`n", "`n") + "`n")
& (Join-Path $copy 'scripts/New-WindowsPreview.ps1') -BackendArchive $BackendArchive -Destination $output
Write-Output 'THIS EXE LEAVES BUSYBOX OUT: not downloaded, not replaced. It is only for the test and never released.'
