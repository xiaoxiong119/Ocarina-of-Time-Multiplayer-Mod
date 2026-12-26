param([Parameter(Mandatory=$true)][string]$OutputDir)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$exe=Join-Path $OutputDir 'Longshot-Duo-Setup-preview2.exe'
$files=@('SHA256SUMS')+@(Get-Content "$root/SHA256SUMS" | ForEach-Object {($_ -split '  ')[1]})
$res=foreach($file in $files){"/resource:$root\$file,$file"}
& "$env:windir\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /platform:x64 /optimize /codepage:65001 /r:System.Windows.Forms.dll "/out:$exe" $res "/resource:$PSScriptRoot\install.py,install.py" "$PSScriptRoot\Setup.cs"
if($LASTEXITCODE){throw 'Compile failed'}
(Get-FileHash $exe).Hash.ToLower()+'  '+(Split-Path $exe -Leaf) | Set-Content "$exe.sha256" -Encoding ascii
