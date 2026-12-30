# fp-control helper for Windows - build HTML reports from .fpa.yaml files.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File fpa.ps1 report <file.fpa.yaml>
#                      [--lang pt-BR] [--labels labels.json]
#                      [--accent "#4F46E5"] [--accent-dark "#818CF8"] [--theme light|dark|auto]
#                      [-o <output.html>]
#   powershell -NoProfile -ExecutionPolicy Bypass -File fpa.ps1 check <file.fpa.yaml> [--strict]
#
# Same options and same output as fpa.sh: keep the two in sync (tests/test_fpa.py compares them where both run).
# `report` needs only PowerShell 5.1 (part of Windows) or later. It copies the report template
# and appends the YAML files unchanged - the template parses them in the browser and runs
# every consistency check, so the data is never converted or re-typed.
#
# `check` prints the same checks in the terminal. It is optional and runs fpa.py, which
# needs Python 3 + PyYAML; without them, open the report instead.

# Maintainers: keep this file ASCII-only. PowerShell 5.1 misreads other characters in a
# script without a byte-order mark.
$ErrorActionPreference = 'Stop'
$template = Join-Path $PSScriptRoot 'fp-report.html'
$utf8 = New-Object System.Text.UTF8Encoding($false, $true)   # no byte-order mark, reject invalid bytes

function Die($message) { [Console]::Error.WriteLine("fpa.ps1: $message"); exit 1 }

function Show-Usage($code) {
    foreach ($line in [IO.File]::ReadAllLines($PSCommandPath)) {
        if (-not $line.StartsWith('#')) { break }
        Write-Output ($line -replace '^# ?', '')
    }
    exit $code
}

# .NET resolves relative paths against the process directory, not the PowerShell location.
function Resolve-FullPath($path) { $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($path) }

function Read-Utf8($path) {
    try { $utf8.GetString([IO.File]::ReadAllBytes($path)) }
    catch [System.Text.DecoderFallbackException] { Die "not a UTF-8 file: $path" }
}

# Inside a <script> block only "</script" and "<!--" are special; the template undoes this.
function Protect-Block($text) {
    [regex]::Replace($text, '</(script)', '<\/$1', 'IgnoreCase, CultureInvariant').Replace('<!--', '<\!--')
}
function Protect-Attribute($text) {
    $text.Replace('&', '&amp;').Replace('"', '&quot;').Replace('<', '&lt;').Replace('>', '&gt;')
}

# Output the file names listed under detail_files (block or flow style).
function Get-DetailFiles($text) {
    $entries = @()
    $inBlock = $false
    foreach ($line in $text.Replace("`r", '').Split("`n")) {
        if ($line -cmatch '^detail_files:[ \t]*\{([^}]*)') { $entries += $Matches[1].Split(',') }
        elseif ($line -cmatch '^detail_files:[ \t]*(#.*)?$') { $inBlock = $true }
        elseif ($inBlock -and $line -match '^[^ \t#]') { $inBlock = $false }
        elseif ($inBlock -and $line -match '^[ \t]+[A-Za-z_]+[ \t]*:') { $entries += $line }
    }
    foreach ($entry in $entries) {
        $name = ($entry -replace '^[^:]*:[ \t]*', '' -replace '[ \t]+#.*$', '').Trim(" `t`"'".ToCharArray())
        if ($name) { $name }
    }
}

function Invoke-Report($arguments) {
    $source = ''; $out = ''; $lang = 'en'; $labels = ''
    $style = @{}
    for ($i = 0; $i -lt $arguments.Count; $i++) {
        $option = [string]$arguments[$i]
        if ($option -in '-h', '--help') { Show-Usage 0 }
        if (-not $option.StartsWith('-')) {
            if ($source) { Die 'only one input file' }
            $source = $option
            continue
        }
        if ($option -cnotin '--lang', '--labels', '--accent', '--accent-dark', '--theme', '-o', '--output') { Die "unknown option $option" }
        $i++
        $value = if ($i -lt $arguments.Count) { [string]$arguments[$i] } else { '' }
        if (-not $value) { Die "$option needs a value" }
        switch ($option) {
            '--lang' {
                if ($value -notmatch '^[A-Za-z0-9-]+\z') { Die "invalid --lang '$value' (use a tag like en or pt-BR)" }
                $lang = $value
            }
            '--labels' { $labels = $value }
            '--theme' {
                if ($value -cnotin 'light', 'dark', 'auto') { Die "invalid --theme '$value'" }
                $style['theme'] = $value
            }
            { $_ -in '--accent', '--accent-dark' } {
                if ($value -notmatch '^#[0-9A-Fa-f]+\z') { Die "invalid color '$value' (use #RRGGBB)" }
                $style[$option.Substring(2).Replace('-', '_')] = $value
            }
            default { $out = $value }
        }
    }
    if (-not $source) { Show-Usage 1 }
    $source = Resolve-FullPath $source
    if (-not [IO.File]::Exists($source)) { Die "file not found: $source" }
    if (-not [IO.File]::Exists($template)) { Die "template not found: $template" }
    if ($labels) {
        $labels = Resolve-FullPath $labels
        if (-not [IO.File]::Exists($labels)) { Die "labels file not found: $labels" }
    }

    $dir = [IO.Path]::GetDirectoryName($source)
    $name = [IO.Path]::GetFileName($source)
    if ($out) { $out = Resolve-FullPath $out }
    else { $out = Join-Path $dir (($name -creplace '(\.fpa\.yaml|\.yaml|\.yml)$', '') + '.html') }

    # Options are optional: the report falls back to the file's report_style, then to defaults.
    $options = '{"lang":"' + $lang + '"'
    $pairs = @('theme', 'accent', 'accent_dark' | Where-Object { $style[$_] } | ForEach-Object { '"' + $_ + '":"' + $style[$_] + '"' })
    if ($pairs.Count) { $options += ',"style":{' + ($pairs -join ',') + '}' }
    $options += '}'

    $yaml = Read-Utf8 $source
    $html = New-Object System.Text.StringBuilder
    [void]$html.Append((Read-Utf8 $template))
    [void]$html.Append("<script type=`"application/json`" id=`"fpa-options`">$options</script>`n")
    if ($labels) {
        [void]$html.Append('<script type="application/json" id="fpa-labels">' + (Protect-Block (Read-Utf8 $labels)) + "</script>`n")
    }
    [void]$html.Append("<script type=`"text/yaml`" data-role=`"index`" data-name=`"$(Protect-Attribute $name)`">`n" + (Protect-Block $yaml) + "</script>`n")
    foreach ($detail in Get-DetailFiles $yaml) {
        $path = Join-Path $dir $detail
        if ([IO.File]::Exists($path)) {
            [void]$html.Append("<script type=`"text/yaml`" data-role=`"detail`" data-name=`"$(Protect-Attribute $detail)`">`n" + (Protect-Block (Read-Utf8 $path)) + "</script>`n")
        }
        else { [Console]::Error.WriteLine("fpa.ps1: warning: detail file not found: $detail") }
    }
    [IO.File]::WriteAllText($out, $html.ToString(), $utf8)
    Write-Output $out
}

function Invoke-Check($arguments) {
    $ErrorActionPreference = 'Continue'   # 5.1 turns redirected native stderr into errors
    $python = $null
    foreach ($candidate in 'python3', 'python', 'py') {   # on Windows these may be Microsoft Store stubs
        if (-not (Get-Command $candidate -CommandType Application -ErrorAction SilentlyContinue)) { continue }
        & $candidate -c 'import sys, yaml; sys.exit(sys.version_info[0] != 3)' 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) { $python = $candidate; break }
    }
    if (-not $python) {
        [Console]::Error.WriteLine(@(
            'fpa.ps1 check needs Python 3 with PyYAML (optional tools, not required by the skills).'
            'Without them, build the report (fpa.ps1 report <file>) and open it: it runs the same'
            'checks and lists any problem in its "Consistency checks" box.') -join [Environment]::NewLine)
        exit 2
    }
    $oldUtf8 = $env:PYTHONUTF8
    $oldEncoding = [Console]::OutputEncoding
    try {
        $env:PYTHONUTF8 = '1'
        try { [Console]::OutputEncoding = $utf8 } catch { }   # fails without a console; only affects accents
        & $python (Join-Path $PSScriptRoot 'fpa.py') check @arguments
        $code = $LASTEXITCODE
    }
    finally {
        $env:PYTHONUTF8 = $oldUtf8
        try { [Console]::OutputEncoding = $oldEncoding } catch { }
    }
    exit $code
}

if (-not $args.Count) { Show-Usage 1 }
$rest = @($args | Select-Object -Skip 1)
switch -CaseSensitive ($args[0]) {
    'report' { Invoke-Report $rest }
    'check' { Invoke-Check $rest }
    { $_ -in '-h', '--help', 'help' } { Show-Usage 0 }
    default { Die "unknown command '$($args[0])' (use report or check)" }
}
