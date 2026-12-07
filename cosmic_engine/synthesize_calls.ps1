$ErrorActionPreference = 'Stop'
try {
    $calls = [Console]::In.ReadToEnd() | ConvertFrom-Json
    $voice = New-Object -ComObject SAPI.SpVoice
    $preferred = $voice.GetVoices('Name=Microsoft David Desktop')
    if ($preferred.Count -gt 0) { $voice.Voice = $preferred.Item(0) }
    $voice.Rate = -1
    foreach ($call in $calls) {
        $stream = New-Object -ComObject SAPI.SpFileStream
        $stream.Format.Type = 22
        $stream.Open($call.path, 3, $false)
        try {
            $voice.AudioOutputStream = $stream
            $null = $voice.Speak($call.text)
        } finally {
            $stream.Close()
        }
    }
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
