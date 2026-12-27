# Parse source only. Do not load the game, its assemblies or a Unity project.
param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
foreach ($assembly in 'Microsoft.CodeAnalysis', 'Microsoft.CodeAnalysis.CSharp') {
    [void][Reflection.Assembly]::LoadFrom((Join-Path $PSHOME "$assembly.dll"))
}
$rows = foreach ($file in Get-ChildItem -LiteralPath $Root -Recurse -File -Filter '*.cs' | Sort-Object FullName) {
    $text = [IO.File]::ReadAllText($file.FullName)
    if ($text -notmatch '\bclass\s+M4Game\b') { continue }
    $path = [IO.Path]::GetRelativePath($Root, $file.FullName).Replace('\', '/')
    $tree = [Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree]::ParseText($text)
    foreach ($issue in $tree.GetDiagnostics()) {
        if ($issue.Severity -eq 'Error') { throw "$path $issue" }
    }
    foreach ($member in $tree.GetRoot().DescendantNodes()) {
        if ($member -isnot [Microsoft.CodeAnalysis.CSharp.Syntax.MethodDeclarationSyntax] -or
            $member.Parent.Identifier.ValueText -cne 'M4Game') { continue }
        $calls = foreach ($node in $member.DescendantNodes()) {
            # Exclude member calls on other receivers, including other classes' OnGUI methods.
            if ($node -is [Microsoft.CodeAnalysis.CSharp.Syntax.InvocationExpressionSyntax]) {
                $target = $node.Expression.ToString() -creplace '^this\.', ''
                if ($target -cnotmatch '^[A-Z]\w*$') { continue }
                $kind = 'call'
            } elseif ($node -is [Microsoft.CodeAnalysis.CSharp.Syntax.ArgumentSyntax] -and
                      $node.Expression -is [Microsoft.CodeAnalysis.CSharp.Syntax.IdentifierNameSyntax]) {
                $target = $node.Expression.Identifier.ValueText
                $kind = 'argument'
            } elseif ($node -is [Microsoft.CodeAnalysis.CSharp.Syntax.AssignmentExpressionSyntax] -and
                      $node.Right -is [Microsoft.CodeAnalysis.CSharp.Syntax.IdentifierNameSyntax] -and
                      $node.OperatorToken.Text -in '+=', '=') {
                $target = $node.Right.Identifier.ValueText
                $kind = 'callback'
            } else { continue }
            @{ target = $target; line = 1 + $node.GetLocation().GetLineSpan().StartLinePosition.Line; kind = $kind }
        }
        @{
            name = $member.Identifier.ValueText; path = $path
            line = 1 + $member.GetLocation().GetLineSpan().StartLinePosition.Line
            declaration = $null -eq $member.Body -and $null -eq $member.ExpressionBody
            partial = $member.Modifiers.ToString().Contains('partial')
            calls = @($calls)
        }
    }
}
ConvertTo-Json -InputObject @($rows) -Compress -Depth 4
