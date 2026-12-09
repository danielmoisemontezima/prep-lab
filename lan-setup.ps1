# PrepITD - open the app to the classroom LAN (Windows host).
# Run once:  right-click > "Run with PowerShell", or:  powershell -ExecutionPolicy Bypass -File lan-setup.ps1 [-Port 8000]
param([int]$Port = 8000)

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
         ).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) {
    Start-Process powershell -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -Port $Port"
    exit
}

$name = "PrepITD (TCP $Port, LAN only)"
Get-NetFirewallRule -DisplayName $name -ErrorAction SilentlyContinue | Remove-NetFirewallRule
# LocalSubnet = only devices on the same network (lab Wi-Fi / LAN), never the internet.
New-NetFirewallRule -DisplayName $name -Direction Inbound -Protocol TCP -LocalPort $Port `
    -RemoteAddress LocalSubnet -Action Allow -Profile Any | Out-Null
Write-Host "Firewall rule added: $name" -ForegroundColor Green

Write-Host "`nStudents can open PrepITD at:" -ForegroundColor Cyan
Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq 'Up' } | ForEach-Object {
    Write-Host ("   http://{0}:{1}    ({2})" -f $_.IPv4Address.IPAddress, $Port, $_.InterfaceAlias) -ForegroundColor Yellow
}
Write-Host "`nTo remove later:  Remove-NetFirewallRule -DisplayName '$name'"
Read-Host "`nPress Enter to close"
