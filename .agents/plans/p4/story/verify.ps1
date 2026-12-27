#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$base = Join-Path $root '.agents/tmp/m4-sound-win64/Project/Assets'
$outputDir = Join-Path $root '.agents/tmp/p4-story'
$unity = 'D:/Unity/2022.3.62f3/Editor/Data'
$null = New-Item $outputDir -ItemType Directory -Force
$rsp = Join-Path $outputDir 'compile.rsp'
$sources = @(Get-ChildItem "$base/Scripts" -Filter *.cs -Recurse) + @(Get-ChildItem "$PSScriptRoot/Runtime" -Filter *.cs)
$refs = @(Get-Item "$unity/NetStandard/ref/2.1.0/netstandard.dll") + @(Get-ChildItem "$unity/Managed/UnityEngine/UnityEngine*.dll")
@(
    '-nologo','-nostdlib','-langversion:9','-target:library','-nowarn:0649'
    '-out:"' + $outputDir + '/Story.dll"'
    $refs | ForEach-Object { '-r:"' + $_.FullName + '"' }
    $sources | ForEach-Object { '"' + $_.FullName + '"' }
) | Set-Content $rsp -Encoding utf8NoBOM
& "$unity/NetCoreRuntime/dotnet.exe" "$unity/DotNetSdkRoslyn/csc.dll" "@$rsp"
if ($LASTEXITCODE) {throw 'Compilation failed'}
Write-Output "Compiled $($sources.Count) sources."
$test = @'
namespace DnfPixel.Adventure {
  public static class StoryProbe {
    public static string Run(string folder){
      void Require(bool ok, string detail){ if(!ok) throw new System.Exception(detail); }
      var seen = new HashSet<string>(); int runs=0;
      foreach(var landmark in new[]{"bridge","clock","unselected"})
      for(int variant=0;variant<8;variant++)
      for(int lamps=0;lamps<16;lamps++){
        var rewards = new HashSet<string>();var flags=new HashSet<string>();
        StoryBook Read(bool end=false)=>new StoryBook(rewards,flags,landmark,false,end);
        if(landmark=="unselected") Require(Read().Pages.Count==1,"Blank save leaked content");
        rewards.Add("c1_q01_patrol_report");rewards.Add("c1_q04_tower_briefing");
        for(int i=1;i<=4;i++){
          string id="C"+i;
          if(i>1){
             string reward=new[]{"","","c2_q03_switch","c3_q03_gate","c4_q03_beam"}[i];
             rewards.Add(reward);
             int missing=Read().Pages.Count;
             bool first=(variant & (1 << (i-2)))==0;
             flags.Add("choice:"+id+(first?"-A":"-B"));
             var route=Read();
             var art=(first?new[]{"","","wind","east","dawn"}:new[]{"","","pump","west","dusk"})[i];
             Require(route.Pages.Count==missing+1&&route.Pages[missing].art==art,"Wrong branch "+id);
          }
          int n=Read().Pages.Count;
          flags.Add("clear:"+id+"-04");
          Require(Read().Pages.Count==n,"Unsettled fight");
          rewards.Add("c"+i+"_c04_boss");
          Require(Read().Pages.Count==n+1&&Read().First[i+1]==-1,"Chapter gate "+id);
          rewards.Add(i==1?"c1_q05_chapter_close":"c"+i+"_q05_close");
          Require(Read().First[i+1]>=0,"Missing chapter after hand-in");
          if((lamps&(1<<(i-1)))!=0)rewards.Add(new[]{"","c1_h01_lamplighter","c2_h01_shift","c3_h01_ferry","c4_h01_star"}[i]);
        }
        var before=Read();var end=Read(true);
        Require(before.Pages[before.Pages.Count-1].art=="blank","Ending spoiler");
        Require(end.Pages.Count==15+end.Lamps,"Missing page");
        Require(end.Pages[end.Pages.Count-1].art==(lamps==15?"chorus":(lamps&1)!=0?"lit":"watch"),"Bad ending");
        foreach(var page in end.Pages){
          if(!seen.Add(page.art))continue;
          Require(System.IO.File.Exists(System.IO.Path.Combine(folder,page.art+".png")),page.art);
          var rows=page.text.Split('\n');Require(rows.Length==3,"Text overflow");
          foreach(var row in rows)Require(row.Length<=30,"Line overflow: "+row);
        }
        runs++;
      }
      Require(seen.Count==26,"Unreachable page");
      return $"Passed {runs} paths; {seen.Count} unique illustrations verified.";
    }
  }
}
'@
Add-Type -TypeDefinition ((Get-Content "$PSScriptRoot/Runtime/StoryBook.cs" -Raw -Encoding utf8) + "`n" + $test)
[DnfPixel.Adventure.StoryProbe]::Run("$PSScriptRoot/Resources/P4/story")
