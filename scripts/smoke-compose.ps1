docker compose up --build -d

$deadline = (Get-Date).AddMinutes(3)
do {
    Start-Sleep -Seconds 5
    try {
        $health = Invoke-RestMethod -Uri "http://127.0.0.1:8080/api/health" -Method Get
        if ($health.status -eq "ok") {
            break
        }
    } catch {
    }
} while ((Get-Date) -lt $deadline)

if ($health.status -ne "ok") {
    throw "API health check failed."
}

$session = New-Object Microsoft.PowerShell.Commands.WebRequestSession
$loginBody = @{ email = "operator@theta.local"; password = "theta-operator" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://127.0.0.1:8080/api/auth/login" -Method Post -WebSession $session -ContentType "application/json" -Body $loginBody | Out-Null

$analysisBody = @{
    project_name = "Smoke Deployment Run"
    throughput_target_pph = 2400
    payload = @{
        mass_kg_range = @(0.1, 0.25)
        dimensions_mm_max = @(90, 70, 60)
    }
    workspace = @{
        pick_zone_m = @(1.0, 0.8, 0.3)
        place_zone_m = @(0.5, 0.8, 0.25)
    }
    max_capex_usd = 120000
    max_footprint_m2 = 5
    allowed_families = @("cartesian", "gantry", "rod_link")
    throughput_importance = 0.5
    cost_importance = 0.3
    footprint_importance = 0.2
    seed = 42
    total_candidates = 18
    simulation = @{
        time_horizon_s = 3600
        contention_model = "kinodynamic_replanning"
    }
    sensitivity_analysis = @{
        payload_variance_pct = 15
    }
} | ConvertTo-Json -Depth 5

$analysis = Invoke-RestMethod -Uri "http://127.0.0.1:8080/api/analyse" -Method Post -WebSession $session -ContentType "application/json" -Body $analysisBody
if (-not $analysis.run_id) {
    throw "Analysis request did not return a run_id."
}

$ui = Invoke-WebRequest -Uri "http://127.0.0.1:8080/" -Method Get
if ($ui.Content -notmatch "Theta Deploy") {
    throw "Frontend shell did not load."
}

Write-Host "Compose smoke test passed for run $($analysis.run_id)."
