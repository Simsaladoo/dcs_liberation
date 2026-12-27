#===============================================================================
# setup_dcs_server_firewall.ps1
#
# Ensures the DCS dedicated server ports (10308 and 10309, TCP and UDP) are
# open in Windows Firewall so clients can connect to the server.
#
# Run as Administrator on the dedicated server machine.
#
# Example:
#   powershell -ExecutionPolicy Bypass -File .\scripts\setup_dcs_server_firewall.ps1
#===============================================================================
param(
    # Path to DCS.exe on the server machine. If omitted, common local install
    # locations are tried automatically.
    [string]$DcsExe = "",

    # Ports to open (DCS dedicated server uses 10308 and 10309).
    [int[]]$Ports = @(10308, 10309),

    # Protocols to open for each port.
    [string[]]$Protocols = @("TCP", "UDP")
)

#-------------------------------------------------------------------------------
# Require administrator elevation
#-------------------------------------------------------------------------------
if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Error "This script must be run as Administrator. Re-run with 'Run as administrator'."
    exit 1
}

#-------------------------------------------------------------------------------
# Validate DCS.exe exists. If no path was given, try common local install
# locations (works whether DCS is on a local drive or a mapped network drive).
#-------------------------------------------------------------------------------
$candidatePaths = @()
if ($DcsExe) {
    $candidatePaths += $DcsExe
}
else {
    $candidatePaths += @(
        "C:\Program Files\Eagle Dynamics\DCSWorld\bin\DCS.exe",
        "C:\Program Files (x86)\Eagle Dynamics\DCSWorld\bin\DCS.exe",
        "C:\Program Files\Eagle Dynamics\DCS World Server\bin\DCS_server.exe",
        "C:\Program Files (x86)\Eagle Dynamics\DCS World Server\bin\DCS_server.exe",
        "D:\DCSWorld\bin\DCS.exe",
        "E:\DCSWorld\bin\DCS.exe",
        "Y:\SteamLibrary\steamapps\common\DCSWorld\bin\DCS.exe",
        "Y:\Games\DCSWorld\bin\DCS.exe"
    )
}

$DcsExe = $null
foreach ($candidate in $candidatePaths) {
    if (Test-Path $candidate) {
        $DcsExe = (Resolve-Path $candidate).Path
        break
    }
}

if (-not $DcsExe) {
    Write-Error "DCS.exe not found. Specify the path with -DcsExe, e.g.:"
    Write-Host "  .\scripts\setup_dcs_server_firewall.ps1 -DcsExe 'C:\Program Files\Eagle Dynamics\DCSWorld\bin\DCS.exe'"
    Write-Host "  .\setup_dcs_server_firewall.bat -DcsExe 'Y:\SteamLibrary\steamapps\common\DCSWorld\bin\DCS.exe'"
    exit 1
}

Write-Host "Using DCS.exe: $DcsExe"

#-------------------------------------------------------------------------------
# Create firewall rules for each port/protocol combination
#-------------------------------------------------------------------------------
$success = $true
foreach ($port in $Ports) {
    foreach ($proto in $Protocols) {
        $ruleName = "DCS Liberation Server - Port $port/$proto"

        # Remove any existing rule with the same name so we can recreate it cleanly.
        $existing = Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue
        if ($existing) {
            Write-Host "Removing existing rule: $ruleName"
            $existing | Remove-NetFirewallRule
        }

        $params = @{
            DisplayName        = $ruleName
            Name               = "DCS_Liberation_Server_Port_${port}_$proto"
            Description        = "DCS dedicated server port $port/$proto for Liberation campaign multiplayer"
            Direction          = "Inbound"
            Action             = "Allow"
            Protocol           = $proto
            LocalPort          = $port
            Program            = $DcsExe
            Profile            = @("Domain", "Private", "Public")
        }

        try {
            New-NetFirewallRule @params
            Write-Host "  Opened $ruleName"
        }
        catch {
            Write-Warning "Failed to create firewall rule ${ruleName}: $_"
            $success = $false
        }
    }
}

#-------------------------------------------------------------------------------
# Verification: report which ports are listening
#-------------------------------------------------------------------------------
Write-Host ""
Write-Host "=== Verification ==="
$allListening = $true
foreach ($port in $Ports) {
    $listeners = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($listeners) {
        Write-Host "  TCP ${port}: LISTENING"
    }
    else {
        Write-Host "  TCP ${port}: NOT LISTENING - dedicated server may not be running"
        $allListening = $false
    }
}

if (-not $success) {
    Write-Host ""
    Write-Warning "Some firewall rules could not be created. Run as Administrator and try again."
    exit 1
}

if (-not $allListening) {
    Write-Host ""
    Write-Warning "Not all ports are listening. Start the DCS dedicated server (`DCS.exe --server --norender`) and re-run this check."
    exit 0
}

Write-Host ""
Write-Host "All firewall rules are in place and ports are listening. Clients should now be able to connect."
