$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$chapters=Get-Content (Join-Path $root 'evidence/recordings/technical-walkthrough/chapters.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$cache=Join-Path $root '.cache/technical-video'
New-Item -ItemType Directory -Path $cache -Force|Out-Null
Add-Type -AssemblyName System.Speech
$voice=New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $voice.SelectVoice('Microsoft Zira Desktop')
    $voice.Rate=0
    $voice.Volume=100
    for ($i=0; $i -lt $chapters.Count; $i++) {
        $voice.SetOutputToWaveFile((Join-Path $cache ('chapter_{0:D2}.wav' -f $i)))
        $voice.Speak([string]$chapters[$i][3])
        $voice.SetOutputToNull()
    }
} finally { $voice.Dispose() }

