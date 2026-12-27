#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$base = Join-Path $root '.agents/tmp/m4-sound-win64/Project/Assets'
$outputDir = Join-Path $root '.agents/tmp/p4-residents'
$unity = 'D:/Unity/2022.3.62f3/Editor/Data'
$null = New-Item $outputDir -ItemType Directory -Force
$argsFile = Join-Path $outputDir 'compile.rsp'
$sources = @(
    Get-ChildItem "$base/Scripts" -Filter *.cs -Recurse | Where-Object Name -ne 'TownCanvas.cs'
    Get-Item "$PSScriptRoot/../wardrobe/Replace/Adventure/TownCanvas.cs"
    Get-ChildItem "$PSScriptRoot/Runtime" -Filter *.cs
)
$refs = @(
    Get-Item "$unity/NetStandard/ref/2.1.0/netstandard.dll"
    Get-ChildItem "$unity/Managed/UnityEngine/UnityEngine*.dll"
)
@(
    '-nologo','-nostdlib','-langversion:9','-target:library','-nowarn:0649'
    '-out:"' + $outputDir + '/Residents.dll"'
    $refs | ForEach-Object { '-r:"' + $_.FullName + '"' }
    $sources | ForEach-Object { '"' + $_.FullName + '"' }
) | Set-Content $argsFile -Encoding utf8NoBOM
& "$unity/NetCoreRuntime/dotnet.exe" "$unity/DotNetSdkRoslyn/csc.dll" "@$argsFile"
if ($LASTEXITCODE) {throw 'Compilation failed'}
Write-Output "Compiled $($sources.Count) runtime sources including wardrobe's replacement canvas."

$stories = Get-Content "$PSScriptRoot/Runtime/ResidentStories.cs" -Encoding utf8 -Raw
$storyTest = @'
namespace DnfPixel.Adventure {
    public static class ResidentChecks {
        public static void Run(string root) {
            var saved = new HashSet<string>();
            void Check(bool ok,string message) { if(!ok) throw new System.Exception(message); }
            void Stage(int i, ResidentStage expected, bool open = false, string choice = "unselected", bool end = false) {
                var t = ResidentStories.Thread(i,saved,choice,end,false,open);
                Check(t.Stage == expected, "Unexpected stage: " + i + " " + t.Title);
            }
            foreach (string id in new[]{"broken","repaired"}) {
                var mask = System.IO.File.ReadAllBytes(root + "/" + id + ".bytes");
                var seen = new HashSet<int>();
                var frontier = new Queue<int>();
                frontier.Enqueue(728*1536+720);
                void Visit(int n) {
                    if (n >= 0 && n < mask.Length && mask[n] == 255 && seen.Add(n)) frontier.Enqueue(n);
                }
                while(frontier.Count>0) {
                    int p=frontier.Dequeue();
                    if (p%1536>0) Visit(p-1);
                    if (p%1536<1535) Visit(p+1);
                    Visit(p+1536); Visit(p-1536);
                }
                foreach (var person in ResidentStories.People) Check(seen.Contains(1536*person.y+person.x), "Unreachable " + person.id);
            }
            for (int i=0;i<6;i++) Stage(i,ResidentStage.Waiting);
            Stage(4,ResidentStage.Open,true);
            Stage(4,ResidentStage.Home,false,"bridge");
            Stage(4,ResidentStage.Home,false,"clock");
            saved.Add("c1_q04_tower_briefing");
            Stage(4,ResidentStage.Home);
            Stage(2,ResidentStage.Open,true);
            saved.Add("c1_h01_lamplighter");
            Stage(2,ResidentStage.Home);
            var storyIds = new[] { (0,"c2_q04_bell","c2_h01_shift"),(1,"c3_q04_record","c3_h01_ferry"),(3,"c4_q04_map","c4_h01_star") };
            foreach (var entry in storyIds) {
                saved.Add(entry.Item2);
                Stage(entry.Item1,ResidentStage.Rumor);
                Stage(entry.Item1,ResidentStage.Open,true);
                saved.Add(entry.Item3);
                Stage(entry.Item1,ResidentStage.Home);
            }
            Check(ResidentStories.Chapter(saved,false)==0, "Side events cannot unlock chapters.");
            int chapter = 0;
            foreach (var handIn in new[]{"c1_q05_chapter_close","c2_q05_close","c3_q05_close","c4_q05_close"}) {
                saved.Add(handIn);
                Check(ResidentStories.Chapter(saved,false) == ++chapter,"Chapter hand-in failed.");
            }
            Stage(5,ResidentStage.Open);
            Stage(5,ResidentStage.Home,false,"unselected",true);
            Check(ResidentStories.Chapter(saved,true)==5,"Epilogue was not recognized");
        }
    }
}
'@
Add-Type -TypeDefinition ($stories + "`n" + $storyTest)
[DnfPixel.Adventure.ResidentChecks]::Run("$base/Resources/TownV02")
Write-Output 'PASS: all 6 reachable on both maps; separate rumors, open visits, and returns; all route choices and chapter transitions.'
