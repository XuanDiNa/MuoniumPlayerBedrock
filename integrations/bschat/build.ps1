param(
  [ValidateSet('client','server')][string]$Target='client',
  [Parameter(Mandatory=$true)][string]$SdkRoot,
  [Parameter(Mandatory=$true)][string]$LlvmBin,
  [string]$Xmake='xmake',
  [switch]$Tests
)
$ErrorActionPreference='Stop'
$project=Join-Path $PSScriptRoot 'upstream'
Push-Location -LiteralPath $project
try {
$vsDev='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\Tools\VsDevCmd.bat'
$environment=& cmd.exe /c ('"'+$vsDev+'" -arch=x64 -host_arch=x64 >nul && set')
if($LASTEXITCODE -ne 0){throw 'Visual Studio environment setup failed'}
foreach($line in $environment){if($line -match '^([^=]+)=(.*)$'){[Environment]::SetEnvironmentVariable($matches[1],$matches[2],'Process')}}
$env:PATH=$LlvmBin+';'+$env:PATH
& $Xmake f -P $project -y -p windows -a x64 -m release ('--target_type='+$Target) ('--ll_sdk_root='+$SdkRoot)
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
if($Tests){
  & $Xmake build -P $project -j 4 bschat-tests
  if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
  & $Xmake run -P $project bschat-tests
}else{& $Xmake build -P $project -j 4 bschat}
exit $LASTEXITCODE
} finally { Pop-Location }
