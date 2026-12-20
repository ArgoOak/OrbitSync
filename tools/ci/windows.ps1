param([Parameter(Mandatory)][ValidateSet('debug', 'release')][string]$Configuration)
$ErrorActionPreference = 'Stop'
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (!$vs) { throw 'MSVC x64 developer tools are missing' }
Import-Module "$vs\Common7\Tools\Microsoft.VisualStudio.DevShell.dll"
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64'
$preset = "windows-msvc-$Configuration"
$build = "build/$preset"
function Invoke-Checked {
    param([string]$Tool, [string[]]$Arguments)
    & $Tool @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Tool failed ($LASTEXITCODE)" }
}
Write-Host "Commit $env:GITHUB_SHA image $env:ImageOS $env:ImageVersion MSVC $env:VCToolsVersion preset $preset"
Invoke-Checked cmake @('--version')
Invoke-Checked ninja @('--version')
Invoke-Checked cmake @('--fresh','--preset',$preset,'-DCMAKE_COMPILE_WARNING_AS_ERROR=ON')
Invoke-Checked cmake @('--build','--preset',$preset)
Invoke-Checked ctest @('--preset',$preset,'--no-tests=error','-V','--output-junit',"$PWD/$build/ctest.xml")
if ($Configuration -eq 'debug') {
    $tidy = "$vs\VC\Tools\Llvm\x64\bin\clang-tidy.exe"
    if (!(Test-Path -LiteralPath $tidy)) { $tidy = (Get-Command clang-tidy.exe).Source }
    Invoke-Checked $tidy @('--version')
    $root = (Get-Location).Path + '\'
    $units = @(Get-Content -Raw "$build/compile_commands.json" | ConvertFrom-Json |
        ForEach-Object { $_.file } | Where-Object { $_ -and [IO.Path]::GetFullPath($_).StartsWith($root, [StringComparison]::OrdinalIgnoreCase) -and $_ -notmatch '[/\\](third_party|build|vcpkg_installed)[/\\]' })
    if (!$units.Count) { throw 'No maintained C++ translation unit to analyze' }
    # LLVM 22's cl driver does not understand MSVC's -std:c++23 spelling.
    foreach ($unit in $units) {
        Invoke-Checked $tidy @('-p', $build, '--extra-arg=/std:c++latest', $unit)
    }
}
