# Start this yourself in a new PowerShell from the Windows Start menu, outside the IDE/Codex.
[CmdletBinding()]
param(
    [string]$InputFolder = 'data/pdfs_eingabe',
    [string]$Config = 'configs/api-bmw.yaml',
    [string]$EnvFile,
    [switch]$CheckOnly,
    [switch]$Testframework,
    [Nullable[int]]$Documents,
    [Nullable[long]]$SampleSeed,
    [switch]$AllDocuments,
    [string[]]$Files,
    [switch]$NoPrompt
)

$ErrorActionPreference = 'Stop'
$apiExitCode = 1
$softwareDirectory = Split-Path $PSScriptRoot -Parent
$apiCredentialNames = @(
    'BMW_AI_API_KEY', 'BMW_AI_CLIENT_ID', 'BMW_AI_CLIENT_SECRET', 'BMW_AI_CA_BUNDLE', 'BMW_CA_BUNDLE',
    'LLM_API_KEY', 'VLM_API_KEY'
)
Push-Location -LiteralPath $softwareDirectory
try {
    $benchmarkExecutable = Join-Path $softwareDirectory '.venv\Scripts\participant-api.exe'
    if (-not (Test-Path -LiteralPath $benchmarkExecutable -PathType Leaf)) {
        throw 'Die Projektumgebung fehlt. Bitte zuerst uv sync --locked im Ordner software/api_firmen_pc ausfuehren.'
    }
    if ($Testframework) {
        $frameworkConfig = if ($PSBoundParameters.ContainsKey('Config')) { $Config } else { 'testframework/config.yaml' }
        $frameworkCommand = if ($CheckOnly) { 'check' } else { 'run' }
        $frameworkArguments = @('benchmark', $frameworkCommand, '--config', $frameworkConfig)
        if ($PSBoundParameters.ContainsKey('InputFolder')) {
            $frameworkArguments += @('--input', $InputFolder)
        }
        if (-not $CheckOnly) {
            if ($PSBoundParameters.ContainsKey('Files')) {
                if ($PSBoundParameters.ContainsKey('Documents') -or $AllDocuments) {
                    throw 'Files nicht gemeinsam mit Documents oder AllDocuments angeben.'
                }
                foreach ($fileItem in $Files) {
                    $frameworkArguments += @('--file', $fileItem)
                }
            } elseif ($PSBoundParameters.ContainsKey('Documents')) {
                if ($AllDocuments) { throw 'Documents und AllDocuments nicht gemeinsam angeben.' }
                $frameworkArguments += @('--documents', [string]$Documents)
            } elseif ($AllDocuments) {
                $frameworkArguments += '--all-documents'
            } else {
                $frameworkArguments += '--prompt-documents'
            }
            if ($PSBoundParameters.ContainsKey('SampleSeed')) {
                $frameworkArguments += @('--sample-seed', [string]$SampleSeed)
            }
        }
        if (-not $CheckOnly) {
            & (Join-Path $PSScriptRoot 'set-api-environment.ps1') -EnvFile $EnvFile -NoPrompt:$NoPrompt
        }
        & $benchmarkExecutable @frameworkArguments
    } else {
        & (Join-Path $PSScriptRoot 'set-api-environment.ps1') -EnvFile $EnvFile -NoPrompt:$NoPrompt
        if ($CheckOnly) {
            & $benchmarkExecutable check --config $Config
        } else {
            $runArguments = @('run', '--input', $InputFolder, '--config', $Config)
            if ($PSBoundParameters.ContainsKey('Files')) {
                foreach ($fileItem in $Files) {
                    $runArguments += @('--file', $fileItem)
                }
            } elseif ((-not $AllDocuments) -and (-not $NoPrompt)) {
                $runArguments += '--prompt-documents'
            }
            & $benchmarkExecutable @runArguments
        }
    }
    $apiExitCode = $LASTEXITCODE
} finally {
    foreach ($apiCredentialName in $apiCredentialNames) {
        [Environment]::SetEnvironmentVariable($apiCredentialName, $null, 'Process')
    }
    Pop-Location
}
exit $apiExitCode
