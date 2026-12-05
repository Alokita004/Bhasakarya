# Dot-source from the workspace root before local seed or smoke-test commands.
$demoDefaults = @{
    APP_MODE = 'local'
    APP_ENV = 'local'
    FIREBASE_PROJECT_ID = 'demo-bhashakarya'
    GOOGLE_CLOUD_PROJECT = 'demo-bhashakarya'
    FIRESTORE_EMULATOR_HOST = '127.0.0.1:8080'
    FIREBASE_AUTH_EMULATOR_HOST = '127.0.0.1:9099'
    AUTH_PROVIDER = 'firebase_emulator'
    DATABASE_PROVIDER = 'firestore_emulator'
    KNOWLEDGE_PROVIDER = 'local_files'
    AI_PROVIDER = 'mock'
}
foreach ($key in $demoDefaults.Keys) {
    if (-not [Environment]::GetEnvironmentVariable($key, 'Process')) {
        [Environment]::SetEnvironmentVariable($key, $demoDefaults[$key], 'Process')
    }
}
