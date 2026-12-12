# Pull a file from PSP ms0 to PC over psplink (no USB mode switching).
param(
    [Parameter(Mandatory=$true)][string]$PspPath,
    [Parameter(Mandatory=$true)][string]$LocalPath,
    [string]$Pspsh = 'D:\ds工作区\psplink\pc\psplinkusb-windows\pspsh.exe',
    [string]$Port = '20000',
    [string]$BaseAddr = '0x09000000',
    [int]$TailBytes = 0
)
$ErrorActionPreference = 'Stop'

function Run($cmd) {
    return ((& $Pspsh -p $Port -e $cmd 2>&1) -join "`n")
}

function Get-Bytes([string]$text) {
    $bytes = New-Object System.Collections.Generic.List[byte]
    foreach ($line in ($text -split "`n")) {
        if ($line -match '^([0-9A-Fa-f]{8}) - ((?:[0-9A-Fa-f]{2} ){1,16})-') {
            $hexs = $matches[2].Trim().Split(' ', [System.StringSplitOptions]::RemoveEmptyEntries)
            foreach ($h in $hexs) { $bytes.Add([Convert]::ToByte($h, 16)) }
        }
    }
    return [byte[]]$bytes.ToArray()
}

$out = Run "loadmem $BaseAddr $PspPath"
if ($out -notmatch 'Read (\d+) bytes') {
    throw "loadmem failed: $out"
}
$total = [int]$matches[1]
$base = [Convert]::ToInt64($BaseAddr, 16)
if ($TailBytes -gt 0 -and $TailBytes -lt $total) {
    Write-Host "file bytes: $total (pulling last $TailBytes)"
    $base += ($total - $TailBytes)
    $total = $TailBytes
} else {
    Write-Host "file bytes: $total"
}
$chunk = 0x8000
$all = New-Object System.Collections.Generic.List[byte]
$done = 0
while ($done -lt $total) {
    $n = [Math]::Min($chunk, $total - $done)
    $addr = '0x{0:X8}' -f ($base + $done)
    $dump = Run "memdump $addr $n"
    $bytes = Get-Bytes $dump
    if ($bytes.Length -eq 0) { throw "memdump empty at $addr" }
    $all.AddRange([byte[]]$bytes)
    $done += $bytes.Length
}
$arr = [byte[]]$all.ToArray()
[System.IO.File]::WriteAllBytes($LocalPath, $arr)
Write-Host "saved $LocalPath ($($arr.Length) bytes)"
