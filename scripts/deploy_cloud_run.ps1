[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidatePattern('^asia-south1-docker\.pkg\.dev/bhashakarya-hackathon/bhashakarya/bhashakarya-api@sha256:[0-9a-f]{64}$')]
    [string] $Image
)

$ErrorActionPreference = 'Stop'
$project = 'bhashakarya-hackathon'
$runtime = "bhashakarya-backend@$project.iam.gserviceaccount.com"
$root = Split-Path -Parent $PSScriptRoot
$config = Join-Path $root 'infrastructure/cloud-run.env.yaml'
$gcloud = Get-Command gcloud.cmd -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1
if (-not $gcloud) {
    $gcloud = Join-Path $env:LOCALAPPDATA 'Google/Cloud SDK/google-cloud-sdk/bin/gcloud.cmd'
}
if (-not (Test-Path -LiteralPath $gcloud)) { throw 'Google Cloud CLI was not found.' }

$number = & $gcloud projects describe $project --format='value(projectNumber)'
if ($LASTEXITCODE -ne 0 -or $number -ne '13979720422') { throw 'Cloud project verification failed.' }
$account = & $gcloud iam service-accounts describe $runtime --project=$project --format='value(email)'
if ($LASTEXITCODE -ne 0 -or $account -ne $runtime) { throw 'Runtime account verification failed.' }
$secret = & $gcloud secrets versions describe 1 --secret=bhashakarya-gemini-api-key --project=$project --format='value(state)'
if ($LASTEXITCODE -ne 0 -or $secret -ne 'ENABLED') { throw 'Pinned Secret Manager version is unavailable.' }
if ((Get-Content -LiteralPath $config | Where-Object { $_ -match '^AGENT_PROVIDER:' }) -cne 'AGENT_PROVIDER: "mock"') {
    throw 'This deployment script requires the mock provider.'
}

& $gcloud run deploy bhashakarya-api --project=$project --region=asia-south1 `
    --image=$Image --service-account=$runtime --env-vars-file=$config `
    --update-secrets=GEMINI_API_KEY=bhashakarya-gemini-api-key:1 `
    --port=8080 --cpu=1 --memory=512Mi --concurrency=10 --min=0 --max=2 `
    --timeout=900s --cpu-throttling --invoker-iam-check --no-allow-unauthenticated --quiet
if ($LASTEXITCODE -ne 0) { throw 'Cloud Run deployment failed.' }
