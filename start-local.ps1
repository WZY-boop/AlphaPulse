[CmdletBinding()]
param(
    [switch]$WithConsul,
    [switch]$WithApiGateway,
    [switch]$SkipPythonInstall,
    [switch]$SkipFrontendInstall,
    [switch]$SkipJavaCompile,
    [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = $PSScriptRoot
$logRoot = Join-Path $repoRoot "logs\local-startup"
$results = New-Object System.Collections.Generic.List[object]

function Write-Step {
    param([string]$Message)
    Write-Host "[STEP] $Message" -ForegroundColor Cyan
}

function Write-Ok {
    param([string]$Message)
    Write-Host "[ OK ] $Message" -ForegroundColor Green
}

function Write-WarnMsg {
    param([string]$Message)
    Write-Host "[WARN] $Message" -ForegroundColor Yellow
}

function Write-ErrMsg {
    param([string]$Message)
    Write-Host "[FAIL] $Message" -ForegroundColor Red
}

function Add-Result {
    param(
        [string]$Service,
        [string]$Status,
        [string]$Detail
    )
    $script:results.Add([PSCustomObject]@{
        Service = $Service
        Status  = $Status
        Detail  = $Detail
    }) | Out-Null
}

function Test-CommandExists {
    param([string]$Name)
    return $null -ne (Get-Command $Name -ErrorAction SilentlyContinue)
}

function Invoke-StepCommand {
    param(
        [string]$Description,
        [scriptblock]$Command
    )
    Write-Step $Description
    if ($DryRun) {
        Write-Host "[DRYRUN] $Description"
        return 0
    }
    & $Command | Out-Host
    if ($LASTEXITCODE -is [int]) {
        return $LASTEXITCODE
    }
    if ($?) {
        return 0
    }
    return 1
}

function Wait-ContainerHealthy {
    param(
        [string]$ContainerName,
        [int]$TimeoutSec = 150
    )
    if ($DryRun) {
        Write-Host "[DRYRUN] Wait container healthy: $ContainerName"
        return $true
    }

    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while ((Get-Date) -lt $deadline) {
        $status = & docker inspect --format "{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}" $ContainerName 2>$null
        if ($LASTEXITCODE -eq 0 -and ($status -eq "healthy" -or $status -eq "running")) {
            Write-Ok "$ContainerName status: $status"
            return $true
        }
        Start-Sleep -Seconds 3
    }

    Write-WarnMsg "$ContainerName did not become healthy in ${TimeoutSec}s."
    return $false
}

function Wait-HttpReady {
    param(
        [string]$Name,
        [string]$Url,
        [int]$TimeoutSec = 120
    )
    if ($DryRun) {
        Write-Host "[DRYRUN] Check URL: $Url"
        return $true
    }

    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while ((Get-Date) -lt $deadline) {
        try {
            Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 4 | Out-Null
            Write-Ok "$Name is reachable: $Url"
            return $true
        } catch {
            Start-Sleep -Seconds 3
        }
    }

    Write-WarnMsg "$Name did not become reachable in ${TimeoutSec}s: $Url"
    return $false
}

function New-EncodedCommand {
    param(
        [string]$WorkingDirectory,
        [string]$Body
    )
    $safeDir = $WorkingDirectory.Replace("'", "''")
    $scriptText = @"
`$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath '$safeDir'
$Body
if (`$LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "Command exited with code `$LASTEXITCODE." -ForegroundColor Red
}
"@
    return [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($scriptText))
}

function Start-ServiceWindow {
    param(
        [string]$ServiceName,
        [string]$WorkingDirectory,
        [string]$Body
    )

    Write-Step "Starting $ServiceName"
    if ($DryRun) {
        Write-Host "[DRYRUN] Start $ServiceName in new PowerShell window."
        Add-Result -Service $ServiceName -Status "dryrun" -Detail "No process started."
        return $null
    }

    if (-not (Test-Path -LiteralPath $logRoot)) {
        New-Item -ItemType Directory -Path $logRoot -Force | Out-Null
    }

    $encoded = New-EncodedCommand -WorkingDirectory $WorkingDirectory -Body $Body
    $psExe = (Get-Command powershell.exe -ErrorAction Stop).Source
    $process = Start-Process -FilePath $psExe -ArgumentList @("-NoLogo", "-NoExit", "-EncodedCommand", $encoded) -PassThru
    Write-Ok "$ServiceName started (PID $($process.Id))."
    Add-Result -Service $ServiceName -Status "started" -Detail "PID $($process.Id)"
    return $process
}

function Get-PortInUse {
    param([int]$Port)
    try {
        $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction Stop | Select-Object -First 1
        return $null -ne $conn
    } catch {
        return $false
    }
}

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "AlphaPulse Local Startup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Repo: $repoRoot"
Write-Host ""

Write-Step "Preflight checks"
$hasDocker = Test-CommandExists -Name "docker"
$hasMaven = Test-CommandExists -Name "mvn"
$hasNode = Test-CommandExists -Name "node"
$hasNpmCmd = Test-CommandExists -Name "npm.cmd"
$hasPoetry = Test-CommandExists -Name "poetry"
$hasPython = Test-CommandExists -Name "python"

if (-not $hasDocker) {
    Write-ErrMsg "docker not found in PATH."
    Add-Result -Service "infra" -Status "failed" -Detail "docker missing"
    throw "Cannot continue without Docker."
}

$composeVersion = Invoke-StepCommand -Description "Checking docker compose" -Command { docker compose version }
if ($composeVersion -ne 0) {
    throw "docker compose is not available."
}

$dockerEngineReady = $false
$dockerInfoCode = Invoke-StepCommand -Description "Checking docker engine connection" -Command {
    docker info --format "{{.ServerVersion}}"
}
if ($dockerInfoCode -eq 0) {
    $dockerEngineReady = $true
} else {
    Write-WarnMsg "Docker engine is not reachable. Infrastructure startup will be skipped."
    Add-Result -Service "infra" -Status "failed" -Detail "docker engine unavailable"
}

$infraServices = @("mysql", "redis")
if ($WithConsul) {
    $infraServices += "consul"
}

$infraStarted = $false
if ($dockerEngineReady) {
    $infraStartCode = Invoke-StepCommand -Description "Starting infrastructure: $($infraServices -join ', ')" -Command {
        docker compose up -d @infraServices
    }
    if ($infraStartCode -ne 0) {
        Add-Result -Service "infra" -Status "failed" -Detail "docker compose up failed"
        Write-WarnMsg "Failed to start infrastructure containers. Continue with remaining services."
    } else {
        $infraStarted = $true
        Add-Result -Service "infra" -Status "started" -Detail ($infraServices -join ", ")
    }
}

$healthTargets = @(
    @{ Name = "alphapulse-mysql"; Timeout = 180 },
    @{ Name = "alphapulse-redis"; Timeout = 120 }
)
if ($WithConsul) {
    $healthTargets += @{ Name = "alphapulse-consul"; Timeout = 120 }
}
if ($infraStarted) {
    foreach ($target in $healthTargets) {
        $healthy = Wait-ContainerHealthy -ContainerName $target.Name -TimeoutSec $target.Timeout
        if (-not $healthy) {
            Add-Result -Service $target.Name -Status "warning" -Detail "health timeout"
        }
    }
} else {
    Write-WarnMsg "Skip container health checks because infrastructure is not started."
}

$pythonDir = Join-Path $repoRoot "python-engine"
$javaDir = Join-Path $repoRoot "java-backend"
$gatewayDir = Join-Path $repoRoot "api-gateway"
$frontendDir = Join-Path $repoRoot "vue-frontend"

if (Test-Path -LiteralPath $pythonDir) {
    if (-not $hasPoetry -and -not $hasPython) {
        Write-WarnMsg "Skipping python-engine: neither poetry nor python found."
        Add-Result -Service "python-engine" -Status "skipped" -Detail "poetry/python missing"
    } elseif (Get-PortInUse -Port 8000) {
        Write-WarnMsg "Port 8000 is already in use; skipping python-engine startup."
        Add-Result -Service "python-engine" -Status "skipped" -Detail "port 8000 in use"
    } else {
        $consulEnabledValue = if ($WithConsul) { "true" } else { "false" }
        if ($hasPoetry) {
            $installLine = if ($SkipPythonInstall) {
                'Write-Host "Skip poetry install."'
            } else {
                'poetry install --no-interaction; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }'
            }
            $pythonBody = @"
`$env:CONSUL_ENABLED = "$consulEnabledValue"
$installLine
poetry run uvicorn alphapulse.api.main:app --host 0.0.0.0 --port 8000 --reload
"@
        } elseif (Test-Path -LiteralPath (Join-Path $pythonDir ".venv\Scripts\python.exe")) {
            $venvPy = ".\.venv\Scripts\python.exe"
            $installLine = if ($SkipPythonInstall) {
                'Write-Host "Skip pip install for .venv."'
            } else {
                "$venvPy -m pip install -e .; if (`$LASTEXITCODE -ne 0) { exit `$LASTEXITCODE }"
            }
            $pythonBody = @"
`$env:CONSUL_ENABLED = "$consulEnabledValue"
$installLine
$venvPy -m uvicorn alphapulse.api.main:app --host 0.0.0.0 --port 8000 --reload
"@
        } else {
            $installLine = if ($SkipPythonInstall) {
                'Write-Host "Skip pip install."'
            } else {
                'python -m pip install -e .; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }'
            }
            $pythonBody = @"
`$env:CONSUL_ENABLED = "$consulEnabledValue"
$installLine
python -m uvicorn alphapulse.api.main:app --host 0.0.0.0 --port 8000 --reload
"@
        }
        Start-ServiceWindow -ServiceName "python-engine" -WorkingDirectory $pythonDir -Body $pythonBody | Out-Null
    }
} else {
    Add-Result -Service "python-engine" -Status "skipped" -Detail "directory not found"
}

if (Test-Path -LiteralPath $javaDir) {
    if (-not $hasMaven) {
        Write-WarnMsg "Skipping java-backend: mvn not found."
        Add-Result -Service "java-backend" -Status "skipped" -Detail "mvn missing"
    } elseif (Get-PortInUse -Port 8080) {
        Write-WarnMsg "Port 8080 is already in use; skipping java-backend startup."
        Add-Result -Service "java-backend" -Status "skipped" -Detail "port 8080 in use"
    } else {
        if (-not $SkipJavaCompile) {
            $compileCode = Invoke-StepCommand -Description "Compiling java-backend (skip tests)" -Command {
                Set-Location -LiteralPath $javaDir
                mvn -DskipTests compile
            }
            if ($compileCode -ne 0) {
                Write-WarnMsg "java-backend compile failed. Skip runtime startup."
                Add-Result -Service "java-backend" -Status "failed" -Detail "compile failed"
            } else {
                $javaConsulEnabled = if ($WithConsul) { "true" } else { "false" }
                $javaBody = @"
`$env:SPRING_PROFILES_ACTIVE = "dev"
`$env:SPRING_CLOUD_CONSUL_ENABLED = "$javaConsulEnabled"
`$env:SPRING_CLOUD_CONSUL_DISCOVERY_ENABLED = "$javaConsulEnabled"
`$env:CONSUL_HOST = "localhost"
`$env:CONSUL_PORT = "8500"
`$env:SPRING_DATASOURCE_URL = "jdbc:mysql://localhost:3306/alphapulse?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=UTC&characterEncoding=utf8"
`$env:SPRING_DATASOURCE_USERNAME = "alphapulse"
`$env:SPRING_DATASOURCE_PASSWORD = "alphapulse"
`$env:SPRING_DATA_REDIS_HOST = "localhost"
`$env:SPRING_DATA_REDIS_PORT = "6379"
`$env:QUANT_ENGINE_URL = "http://localhost:8000"
mvn "-DskipTests" "-Dspring-boot.run.useTestClasspath=false" spring-boot:run
"@
                Start-ServiceWindow -ServiceName "java-backend" -WorkingDirectory $javaDir -Body $javaBody | Out-Null
            }
        } else {
            $javaConsulEnabled = if ($WithConsul) { "true" } else { "false" }
            $javaBody = @"
`$env:SPRING_PROFILES_ACTIVE = "dev"
`$env:SPRING_CLOUD_CONSUL_ENABLED = "$javaConsulEnabled"
`$env:SPRING_CLOUD_CONSUL_DISCOVERY_ENABLED = "$javaConsulEnabled"
`$env:CONSUL_HOST = "localhost"
`$env:CONSUL_PORT = "8500"
`$env:SPRING_DATASOURCE_URL = "jdbc:mysql://localhost:3306/alphapulse?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=UTC&characterEncoding=utf8"
`$env:SPRING_DATASOURCE_USERNAME = "alphapulse"
`$env:SPRING_DATASOURCE_PASSWORD = "alphapulse"
`$env:SPRING_DATA_REDIS_HOST = "localhost"
`$env:SPRING_DATA_REDIS_PORT = "6379"
`$env:QUANT_ENGINE_URL = "http://localhost:8000"
mvn "-DskipTests" "-Dspring-boot.run.useTestClasspath=false" spring-boot:run
"@
            Start-ServiceWindow -ServiceName "java-backend" -WorkingDirectory $javaDir -Body $javaBody | Out-Null
        }
    }
} else {
    Add-Result -Service "java-backend" -Status "skipped" -Detail "directory not found"
}

if ($WithApiGateway) {
    if (Test-Path -LiteralPath $gatewayDir) {
        if (-not $hasMaven) {
            Write-WarnMsg "Skipping api-gateway: mvn not found."
            Add-Result -Service "api-gateway" -Status "skipped" -Detail "mvn missing"
        } elseif (Get-PortInUse -Port 8081) {
            Write-WarnMsg "Port 8081 is already in use; skipping api-gateway startup."
            Add-Result -Service "api-gateway" -Status "skipped" -Detail "port 8081 in use"
        } else {
            $gatewayCompile = Invoke-StepCommand -Description "Compiling api-gateway (skip tests)" -Command {
                Set-Location -LiteralPath $gatewayDir
                mvn -DskipTests compile
            }
            if ($gatewayCompile -ne 0) {
                Write-WarnMsg "api-gateway compile failed. Skip runtime startup."
                Add-Result -Service "api-gateway" -Status "failed" -Detail "compile failed"
            } else {
                $gatewayConsulEnabled = if ($WithConsul) { "true" } else { "false" }
                $gatewayBody = @"
`$env:SPRING_CLOUD_CONSUL_ENABLED = "$gatewayConsulEnabled"
`$env:SPRING_CLOUD_CONSUL_DISCOVERY_ENABLED = "$gatewayConsulEnabled"
`$env:CONSUL_HOST = "localhost"
`$env:CONSUL_PORT = "8500"
`$env:SPRING_DATA_REDIS_HOST = "localhost"
`$env:SPRING_DATA_REDIS_PORT = "6379"
`$env:ZIPKIN_ENDPOINT = "http://localhost:9411/api/v2/spans"
mvn "-DskipTests" spring-boot:run
"@
                Start-ServiceWindow -ServiceName "api-gateway" -WorkingDirectory $gatewayDir -Body $gatewayBody | Out-Null
            }
        }
    } else {
        Add-Result -Service "api-gateway" -Status "skipped" -Detail "directory not found"
    }
}

if (Test-Path -LiteralPath $frontendDir) {
    if (-not $hasNode -or -not $hasNpmCmd) {
        Write-WarnMsg "Skipping vue-frontend: node or npm.cmd not found."
        Add-Result -Service "vue-frontend" -Status "skipped" -Detail "node/npm.cmd missing"
    } elseif (Get-PortInUse -Port 5173) {
        Write-WarnMsg "Port 5173 is already in use; skipping vue-frontend startup."
        Add-Result -Service "vue-frontend" -Status "skipped" -Detail "port 5173 in use"
    } else {
        $frontendInstall = if ($SkipFrontendInstall) {
            'Write-Host "Skip npm install."'
        } else {
            @'
if (-not (Test-Path -LiteralPath ".\node_modules")) {
    npm.cmd install
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
'@
        }
        $frontendBody = @"
$frontendInstall
npm.cmd run dev -- --host 0.0.0.0 --port 5173
"@
        Start-ServiceWindow -ServiceName "vue-frontend" -WorkingDirectory $frontendDir -Body $frontendBody | Out-Null
    }
} else {
    Add-Result -Service "vue-frontend" -Status "skipped" -Detail "directory not found"
}

Write-Step "Waiting for HTTP services"
if (Get-PortInUse -Port 8000) {
    Wait-HttpReady -Name "python-engine" -Url "http://localhost:8000/health" -TimeoutSec 120 | Out-Null
} else {
    Write-WarnMsg "Skip python-engine health check: port 8000 is not listening."
}

if (Get-PortInUse -Port 8080) {
    Wait-HttpReady -Name "java-backend" -Url "http://localhost:8080/actuator/health" -TimeoutSec 180 | Out-Null
} else {
    Write-WarnMsg "Skip java-backend health check: port 8080 is not listening."
}

if ($WithApiGateway) {
    if (Get-PortInUse -Port 8081) {
        Wait-HttpReady -Name "api-gateway" -Url "http://localhost:8081/actuator/health" -TimeoutSec 180 | Out-Null
    } else {
        Write-WarnMsg "Skip api-gateway health check: port 8081 is not listening."
    }
}

if (Get-PortInUse -Port 5173) {
    Wait-HttpReady -Name "vue-frontend" -Url "http://localhost:5173" -TimeoutSec 120 | Out-Null
} else {
    Write-WarnMsg "Skip vue-frontend health check: port 5173 is not listening."
}

Write-Host ""
Write-Host "Startup summary:" -ForegroundColor Cyan
$results | Format-Table -AutoSize
Write-Host ""
Write-Host "Useful URLs:" -ForegroundColor Cyan
Write-Host "  Frontend:      http://localhost:5173"
Write-Host "  Java backend:  http://localhost:8080/actuator/health"
Write-Host "  Python engine: http://localhost:8000/health"
if ($WithApiGateway) {
    Write-Host "  API gateway:   http://localhost:8081/actuator/health"
}
if ($WithConsul) {
    Write-Host "  Consul UI:     http://localhost:8500"
}
Write-Host ""
Write-Host "To stop infra only: docker compose stop mysql redis$($(if ($WithConsul) { ' consul' } else { '' }))"
