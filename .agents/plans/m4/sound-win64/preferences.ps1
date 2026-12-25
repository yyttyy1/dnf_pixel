#requires -Version 7.4
param([ValidateSet('mute','reload','invalid')] [string] $Case)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$dir=Get-Item -LiteralPath (Get-Location).Path
if ($dir.Parent.FullName -ne 'D:\dnf\.agents\tmp\m4-sound-win64' -or $dir.Name -notmatch '^startup-[0-9]+$' -or $dir.LinkType) {throw 'Use smoke.py'}
$folder=Get-Item -LiteralPath 'CampaignProfile'
if ($folder.LinkType -or $folder.Parent.FullName -ne $dir.FullName) {throw 'Private fixture only'}
$dll=Get-Item -LiteralPath 'Campaign_Data/Managed/Assembly-CSharp.dll'
if ((Get-FileHash -LiteralPath $dll.FullName).Hash -ne 'bf80609a697eec2cc2483a3713cd0f432c5a18ea4985edd4a4e6decd35957905') {throw 'Unexpected DLL'}
$assembly=[Reflection.Assembly]::LoadFrom($dll.FullName)
function Class($name) {$assembly.GetType("DnfPixel.Adventure.$name",$true)}
$flags=[Reflection.BindingFlags]'Instance,Public,NonPublic'
function Field($obj,$name) { $obj.GetType().GetField($name,$flags).GetValue($obj) }
function ReadPrefs {
    $arguments=[object[]]@($safe,'')
    $value=$store.GetType().GetMethod('Load',$flags).Invoke($store,$arguments)
    [pscustomobject]@{audio=(Field $value 'Sound'); screen=(Field $value 'Screen'); message=$arguments[1]; settings=$value}
}
$store=[Activator]::CreateInstance((Class 'PreferenceStore'),$flags,$null,[object[]]@($folder.FullName),$null)
$safe=[Activator]::CreateInstance((Class 'ScreenMode'),$flags,$null,[object[]]@(960,540,$false),$null)
$prefs=ReadPrefs
if ($Case -eq 'mute') {
    if ($prefs.message -or (Test-Path -LiteralPath 'CampaignProfile/preferences.json')) { throw 'Expected fresh preferences' }
    $audio=$prefs.audio
    $audio.GetType().GetField('Muted',$flags).SetValue($audio,$true)
    $audio.GetType().GetField('Music',$flags).SetValue($audio,43)
    $draft=$prefs.settings
    $draft.GetType().GetField('Sound',$flags).SetValue($draft,$audio)
    $arguments=[object[]]@($draft,'')
    if (!$store.GetType().GetMethod('Save',$flags).Invoke($store,$arguments)) { throw $arguments[1] }
    $prefs=ReadPrefs
}
$audio=$prefs.audio
$music=$audio.GetType().GetProperty('MusicGain',$flags).GetValue($audio)
$sfx=$audio.GetType().GetProperty('SfxGain',$flags).GetValue($audio)
if ($Case -eq 'invalid') {
    if ($prefs.message -notlike '*安全默认值*' -or (Field $audio 'Muted') -or (Field $audio 'Music') -ne 60 -or (Field $audio 'Master') -ne 80 -or (Field $audio 'Sfx') -ne 80) { throw 'Invalid fallback' }
} else {
    if ($prefs.message -or !(Field $audio 'Muted') -or $music -ne 0 -or $sfx -ne 0 -or (Field $audio 'Music') -ne 43) { throw 'Expected muted' }
}
if ((Field $prefs.screen 'W') -ne 960 -or (Field $prefs.screen 'H') -ne 540 -or (Field $prefs.screen 'Full')) {throw 'Display mismatch'}
"PASS actual DLL $Case : musicGain=$music sfxGain=$sfx window=960x540 $($prefs.message)"
