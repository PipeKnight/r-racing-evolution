[CmdletBinding()]
param(
    [string]$LauncherAssembly,
    [Parameter(Mandatory)][string]$Disc,
    [ValidateSet('Inspect', 'Prepare', 'Play')][string]$Mode = 'Play',
    [string]$DataDirectory,
    [string]$SetupDirectory,
    [string]$BackendArchive,
    [ValidateRange(1, 16)][int]$Jobs = 8,
    [ValidateRange(0, 100000)][int]$FrameLimit = 0,
    # Settings as "id=value;id=value". The names and values are listed in options.json.
    [string]$Options = '',
    [int[]]$CaptureFrame,
    [string[]]$Press,
    [switch]$Direct,
    [switch]$Headless,
    [switch]$NoSave
)

$ErrorActionPreference = 'Stop'
if ([Environment]::ProcessorCount -le 2 -and !$PSBoundParameters.ContainsKey('Jobs')) {
    $Jobs = [Math]::Min(2, $Jobs)
} elseif (!$PSBoundParameters.ContainsKey('Jobs')) {
    # One compiler for each thread of the processor, and never more than the memory can hold: 2 GB for each.
    $Jobs = [Math]::Min($Jobs, [Environment]::ProcessorCount)
    try {
        $memory = (Get-WmiObject Win32_ComputerSystem -ErrorAction Stop).TotalPhysicalMemory
        $Jobs = [Math]::Max(1, [Math]::Min($Jobs, [int][Math]::Round($memory / 2GB)))
    } catch { $Jobs = [Math]::Min(4, $Jobs) }
}
$root = Split-Path -Parent $PSScriptRoot
$local = Join-Path $root 'local'
$setup = if ($SetupDirectory) { [IO.Path]::GetFullPath($SetupDirectory) } else { Join-Path $local 'setup' }
$backendRevision = '157e1781de61c1b338986a8f6350024838c048f1'
$runnerRevision = 'setup-30'
$toolchain = Join-Path $setup 'portable'
$archive = if ($BackendArchive) { (Resolve-Path -LiteralPath $BackendArchive).Path } else {
    Join-Path $setup "ps2-native-recomp-$backendRevision.zip"
}
$archiveHash = '4548F2B3354BB7CD10A42E93B1769AC4D21F69A1F22037F41A8B12A3C146DC4E'
$discPath = (Resolve-Path -LiteralPath $Disc).Path
if (![IO.File]::Exists($discPath) -or [IO.Path]::GetExtension($discPath) -ine '.iso') {
    throw 'Choose an extracted PS2 DVD ISO.'
}

$priorEnvironment = @{}
foreach ($entry in [Environment]::GetEnvironmentVariables('Process').GetEnumerator()) {
    $priorEnvironment[$entry.Key] = $entry.Value
}

[void][IO.Directory]::CreateDirectory($setup)
try { $lock = [IO.File]::Open((Join-Path $setup '.setup.lock'), 'OpenOrCreate', 'ReadWrite', 'None') }
catch [IO.IOException] { throw 'Another start is preparing the game. Wait until it is done.' }
$discHandle = $null
$backendStage = $null
try {
    $discHandle = [IO.File]::OpenRead($discPath)
    if ($Mode -eq 'Prepare') { Write-Output 'progress 0.05 Checking the build tools' }
    $env:TEMP = [IO.Directory]::CreateDirectory((Join-Path $setup 'temp')).FullName
    $env:TMP = $env:TEMP
    $helperPath = Join-Path $PSScriptRoot 'Backend.ps1'
    if ($PSVersionTable.PSVersion.Major -le 5) { $helperPath = [Management.Automation.WildcardPattern]::Escape($helperPath) }
    . $helperPath
    $patchFolder = Join-Path $root 'patches'
    $backend = Join-Path $setup (Get-BackendName $archiveHash $patchFolder)
    $sources = $backend
    if (!(Test-BackendFiles $backend)) {
        if ($Direct) { throw 'Run Prepare before launching this disc.' }
        if (!(Test-Path -LiteralPath $archive -PathType Leaf)) {
            $ProgressPreference = 'SilentlyContinue'
            Invoke-WebRequest -Uri "https://codeload.github.com/exoteric33/ps2-native-recomp/zip/$backendRevision" -OutFile "$archive.partial" -TimeoutSec 120
            if ((Get-FileHash -LiteralPath "$archive.partial").Hash -ne $archiveHash) {
                throw 'The downloaded backend archive does not match the pinned snapshot.'
            }
            Move-Item -LiteralPath "$archive.partial" -Destination $archive
        }
        if ((Get-FileHash -LiteralPath $archive).Hash -ne $archiveHash) {
            throw 'The local backend archive does not match the pinned snapshot.'
        }
        # Never publish partly unpacked or partly patched sources.
        $backendStage = Join-Path $setup ('.stage-' + [IO.Path]::GetRandomFileName())
        $sources = Expand-Backend $archive "ps2-native-recomp-$backendRevision" $backendStage
    }
    $helperPath = Join-Path $PSScriptRoot 'VerifiedTools.ps1'
    if ($PSVersionTable.PSVersion.Major -le 5) { $helperPath = [Management.Automation.WildcardPattern]::Escape($helperPath) }
    . $helperPath
    $environment = Join-Path $toolchain 'env.ps1'
    Initialize-VerifiedTools $toolchain (Join-Path $sources 'scripts/portable.ps1') $LauncherAssembly -ReadOnly:$Direct -Progress:($Mode -eq 'Prepare') -Play:(!$backendStage)
    $env:GIT_CEILING_DIRECTORIES = $setup
    if ($backendStage -and $Mode -eq 'Prepare') { Write-Output 'progress 0.15 Preparing the source code' }
    if ($backendStage) { Install-PatchedBackend (Join-Path $toolchain 'mingit/cmd/git.exe') $sources $patchFolder $backend }
    $python = Join-Path $toolchain 'python/python.exe'
    $identityJson = & $python -B -I (Join-Path $PSScriptRoot 'Inspect-Disc.py') $backend $discPath
    if ($LASTEXITCODE) { throw 'Disc inspection failed.' }
    if ($Mode -eq 'Inspect') {
        Write-Output $identityJson
        return
    }
    $identity = $identityJson | ConvertFrom-Json
    $game = $identity.runner_slot
    Write-Host "R: Racing Evolution $($identity.serial) $($identity.version) ($($identity.video))"

    $runnerDirectory = Join-Path $backend "build/native-$game"
    $runner = Join-Path $runnerDirectory 'ps2run.exe'
    $ready = Join-Path $runnerDirectory '.rre-ready'
    $built = (Test-Path -LiteralPath $ready -PathType Leaf) -and [IO.File]::ReadAllText($ready) -eq $runnerRevision -and
        (Test-Path -LiteralPath $runner -PathType Leaf) -and (Test-Path -LiteralPath (Join-Path $runnerDirectory 'SDL2.dll') -PathType Leaf)

    if (!$DataDirectory) { $DataDirectory = Join-Path $local 'player' }
    if (!$NoSave -and $Mode -ne 'Prepare') {
        # The running game holds this lock. A second game would get no memory card and could not save.
        $cardLock = Join-Path ([IO.Path]::GetFullPath($DataDirectory)) ('rre-' + $identity.serial.ToLowerInvariant() + '.ps2.lock')
        if ([IO.File]::Exists($cardLock)) {
            try { [IO.File]::Open($cardLock, 'Open', 'ReadWrite', 'None').Dispose() }
            catch [IO.FileNotFoundException] { }
            catch [IO.IOException] { throw 'The game is already running. Close it before you start it again.' }
        }
    }
    # One place turns the settings into the runner's switches: options.py, for every platform.
    $settingArguments = @((Join-Path $PSScriptRoot 'options.py'), 'environment', '--data', [IO.Path]::GetFullPath($DataDirectory), "--given=$Options",
        '--disc', "$($identity.serial) $($identity.version)")
    if ($Headless) { $settingArguments += '--headless' }
    $settingsJson = & $python -B -I @settingArguments
    if ($LASTEXITCODE) { throw 'The launch options could not be read.' }
    $settings = $settingsJson | ConvertFrom-Json
    if ($settings.set.PSObject.Properties['PS2_NO_VU_THREAD']) { $Jobs = [Math]::Min(2, $Jobs) }  # Low Spec

    if (!$Direct -and !$built) {
        # The tidied tools are not enough for a build: the full check, which fetches what is missing.
        Initialize-VerifiedTools $toolchain (Join-Path $backend 'scripts/portable.ps1') $LauncherAssembly -Progress:($Mode -eq 'Prepare')
        Repair-CompilerSearch (Join-Path $toolchain 'cmake')
    }

    $env:MSYSTEM = 'MINGW64'
    $env:PS2_JOBS = [string]$Jobs
    $env:PS2_KEEP_DOWNLOADS = '1'
    if ($Mode -eq 'Prepare') { $env:PS2_PROGRESS = '1' }
    # PowerShell notes in the first one that this process may run scripts. Windows refuses them as it comes.
    & $environment -Quiet -Keep 'PSExecutionPolicyPreference', 'MSYSTEM', 'PS2_KEEP_DOWNLOADS', 'PS2_PROGRESS', 'PS2_JOBS', 'PS2_GS', 'PS2_GPU_BACKEND', 'PS2_EE_LIVE_BG', 'PS2_LANGUAGE',
        'PS2_SCALE', 'PS2_ROAD_AF', 'PS2_MIP_FILTER', 'PS2_PREWARM_ULTRA', 'PS2_INTERP_RANGE', 'PS2_TILE_THREAD', 'PS2_GPU_SUBMIT_THREAD', 'PS2_GPU_LOW_POWER', 'PS2_PAD_PROFILE',
        'PS2_WHEEL_FFB', 'PS2_WHEEL_FFB_INVERT', 'PS2_START_HINT',
        'PS2_GS_NATIVE32', 'PS2_GS_NATIVE_TRIANGLES', 'PS2_GS_DECODE_SPRITE', 'PS2_GS_TILE_BOUNDS'
    $discUnix = $discPath.Replace('\', '/')
    if (!$built) {
        if ($Direct) { throw 'Run Prepare before launching this disc.' }
        Push-Location -LiteralPath $backend
        try {
            # Some launchers keep only the last lines of setup output.
            $buildTail = New-Object 'System.Collections.Generic.Queue[string]'
            $firstError = $null
            $buildExit = $null
            try {
                # Windows PowerShell tags native stderr as non-terminating errors.
                $ErrorActionPreference = 'Continue'
                $global:LASTEXITCODE = $null
                & (Join-Path $toolchain 'mingit/usr/bin/bash.exe') scripts/port.sh $game $discUnix --native-only --no-explore 2>&1 | ForEach-Object {
                    $line = $_.ToString()
                    Write-Host $line
                    $line = $line.Substring(0, [Math]::Min(2048, $line.Length))
                    if (!$firstError -and $line -match '(?i)error:|cmake error|^failed:|permission denied|no such file') {
                        $firstError = $line
                    }
                    if ($buildTail.Count -eq 100) { [void]$buildTail.Dequeue() }
                    $buildTail.Enqueue($line)
                }
                $buildExit = $LASTEXITCODE
            } finally { $ErrorActionPreference = 'Stop' }
            if ($buildExit -ne 0 -or !(Test-Path -LiteralPath $runner -PathType Leaf)) {
                if ($DataDirectory) {
                    try {
                        $logs = [IO.Directory]::CreateDirectory((Join-Path $DataDirectory 'logs')).FullName
                        $details = @("Build exit code $buildExit", $firstError) + $buildTail.ToArray()
                        [IO.File]::WriteAllLines((Join-Path $logs 'last-build-error.txt'), [string[]]$details)
                        Write-Host 'Build details saved to logs/last-build-error.txt. Remove personal paths before sharing.'
                    } catch { Write-Warning 'Could not save the build log.' }
                }
                throw 'Native runner build failed.'
            }
            [IO.File]::WriteAllText($ready, $runnerRevision)
        } finally {
            Pop-Location
        }
    }
    $player = [IO.Directory]::CreateDirectory([IO.Path]::GetFullPath($DataDirectory)).FullName
    $runtime = Join-Path $player "cache/$backendRevision/$game"
    $compiler = Join-Path $toolchain 'llvm-mingw/bin/clang++.exe'
    & (Join-Path $toolchain 'python/python.exe') -B -I (Join-Path $PSScriptRoot 'Run-PreparedWindows.py') --stage-runtime $compiler $runner
    if ($LASTEXITCODE) { throw 'Could not stage the Windows runner dependencies. Run setup again.' }
    $readyMessage = 'progress 1.0 Ready to play'
    if (!$Direct) {
        $warmOptions = @('--disc', $discPath, '--runner', $runner, '--compiler', $compiler,
            '--cache', $runtime, '--serial', $identity.serial, '--version', $identity.version)
        if ($Mode -eq 'Prepare') { $warmOptions += '--progress' }
        & $python -B -I (Join-Path $PSScriptRoot 'Warm-Stage.py') @warmOptions
        if ($LASTEXITCODE) {
            $readyMessage = 'progress 1.0 Setup complete. Cache preparation failed. First launch will compile during play.'
            Write-Warning 'RRE warm-up did not finish. Live compilation remains available.'
            $global:LASTEXITCODE = 0
        }
        # The preparation can link the game once more. Killed at the wrong moment, it leaves none.
        if (![IO.File]::Exists($runner)) { throw 'The game was not built completely. Run setup again.' }
        Remove-OldBackends $setup $backend
        # The game is ready. Its result never stops the setup.
        $tidyOptions = @('--backend', $backend, '--game', $game, '--runner', $runner, '--compiler', $compiler, '--cache', $runtime,
            '--disc', $discPath, '--video', $identity.video, '--tools', $toolchain)
        if ($Mode -eq 'Prepare') { $tidyOptions += '--progress' }
        & $python -B -I (Join-Path $PSScriptRoot 'Tidy-Build.py') @tidyOptions
        $global:LASTEXITCODE = 0
    }
    if ($Mode -eq 'Prepare') {
        Write-Output $readyMessage
        Write-Output $runner
        return
    }

    $lock.Dispose()
    $lock = $null
    $logs = [IO.Directory]::CreateDirectory((Join-Path $player 'logs')).FullName
    $env:PS2_EE_LIVE = Join-Path $runtime 'ee'
    $env:PS2_VU_LIVE = Join-Path $runtime 'vu'
    $env:PS2_VU_CXX = $compiler
    $env:PS2_EE_CXX = $compiler
    $env:PS2_EE_LIVE_REPEATED_INTERPRET = '1'
    if (!$env:PS2_LANGUAGE) { $env:PS2_LANGUAGE = '1' }
    # This game does not pause when controller 1 is lost, so it need not see an empty port.
    if (!$env:PS2_PAD_EMPTY) { $env:PS2_PAD_EMPTY = '0' }
    # button layouts of controllers that SDL does not know
    if (!$env:PS2_PAD_LIST) { $env:PS2_PAD_LIST = Join-Path $root 'third_party/gamecontrollerdb/gamecontrollerdb.txt' }
    foreach ($name in $settings.remove) { [Environment]::SetEnvironmentVariable($name, $null, 'Process') }
    foreach ($entry in $settings.set.PSObject.Properties) { [Environment]::SetEnvironmentVariable($entry.Name, $entry.Value, 'Process') }
    $runnerArgs = @('--disc', $discUnix, '--game-dir', $player, '--no-record')
    if (!$Headless) { $runnerArgs += '--window' }
    $runnerArgs += @($settings.arguments)
    $runnerArgs += if ($identity.video -eq 'PAL') { '--pal' } else { '--ntsc' }
    if (!$NoSave) { $runnerArgs += '--memcard', (Join-Path $player ("rre-" + $identity.serial.ToLowerInvariant() + '.ps2')) }
    if ($FrameLimit) { $runnerArgs += '--frames', $FrameLimit.ToString() }
    if ($CaptureFrame) {
        $frames = [IO.Directory]::CreateDirectory((Join-Path $player 'frames')).FullName
        $runnerArgs += '--frames-dir', $frames, '--frame-every', '0'
        foreach ($frame in $CaptureFrame) { $runnerArgs += '--frame-at', $frame.ToString() }
    }
    foreach ($inputPress in $Press) { $runnerArgs += '--press', $inputPress }
    $started = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
    $log = Join-Path $logs "runner-$started.stderr.log"
    $argLine = $runnerArgs | ForEach-Object { '"' + ($_ -replace '(\\+)$', '$1$1') + '"' }
    Write-Host "Runner log: $log"
    # Start-Process interprets bracketed player and log paths as wildcards on Windows PowerShell.
    # Drain both pipes concurrently and keep the original UTF-8 bytes for diagnostics.
    $process = [Diagnostics.Process]::new()
    $stderr = $stdout = $null
    try {
        $info = $process.StartInfo
        $info.FileName = $runner
        $info.Arguments = $argLine -join ' '
        $info.WorkingDirectory = $player
        $info.UseShellExecute = $false
        $info.CreateNoWindow = $true
        $info.RedirectStandardError = $true
        $info.RedirectStandardOutput = $true
        $stderr = [IO.File]::Open($log, 'CreateNew', 'Write', 'ReadWrite')
        $stdout = [IO.File]::Open((Join-Path $logs "runner-$started.stdout.log"), 'CreateNew', 'Write', 'ReadWrite')
        [void]$process.Start()
        $errors = $process.StandardError.BaseStream.CopyToAsync($stderr)
        $output = $process.StandardOutput.BaseStream.CopyToAsync($stdout)
        $process.WaitForExit()
        [Threading.Tasks.Task]::WaitAll([Threading.Tasks.Task[]]@($errors, $output))
        $code = $process.ExitCode
    } finally {
        if ($stderr) { $stderr.Dispose() }
        if ($stdout) { $stdout.Dispose() }
        $process.Dispose()
    }
    if ($code) {
        Get-Content -LiteralPath $log -Tail 30 | Write-Host
        throw "The runner stopped with exit code $code."
    }
} finally {
    if ($backendStage -and [IO.Directory]::Exists($backendStage)) {
        try { [IO.Directory]::Delete($backendStage, $true) } catch { Write-Warning 'Could not remove the temporary sources. The next setup does.' }
    }
    if ($discHandle) { $discHandle.Dispose() }
    if ($lock) { $lock.Dispose() }
    foreach ($key in [Environment]::GetEnvironmentVariables('Process').Keys) {
        if (!$priorEnvironment.ContainsKey($key)) { [Environment]::SetEnvironmentVariable($key, $null, 'Process') }
    }
    foreach ($key in $priorEnvironment.Keys) {
        [Environment]::SetEnvironmentVariable($key, $priorEnvironment[$key], 'Process')
    }
}
