$ErrorActionPreference = 'Stop'
$taskDeckPath = 'E:\cbdb-kg\notes\CBDB-KG_总览图_可编辑.pptx'
$taskPreviewPath = 'E:\cbdb-kg\notes\CBDB-KG_总览图_可编辑预览.png'
$taskPowerPoint = [Runtime.InteropServices.Marshal]::GetActiveObject('PowerPoint.Application')
$taskDeck = $null
foreach ($candidate in $taskPowerPoint.Presentations) {
    if ($candidate.FullName -eq $taskDeckPath) {
        $taskDeck = $candidate
        break
    }
}
if ($null -eq $taskDeck) {
    $taskDeck = $taskPowerPoint.Presentations.Open($taskDeckPath, $false, $false, $false)
}
$taskSlide = $taskDeck.Slides.Item(1)
$taskStats = @{ native_shapes = 0; pictures = 0; groups = 0; tables = 0; charts = 0; textboxes = 0 }
$taskFailures = [System.Collections.Generic.List[object]]::new()
function Test-TaskShape($taskShape) {
    $taskStats.native_shapes += 1
    if ($taskShape.Type -eq 13) { $taskStats.pictures += 1 }
    if ($taskShape.Type -eq 6) {
        $taskStats.groups += 1
        foreach ($child in $taskShape.GroupItems) { Test-TaskShape $child }
    }
    if ($taskShape.HasTable -eq -1) {
        $taskStats.tables += 1
        for ($r = 1; $r -le $taskShape.Table.Rows.Count; $r++) {
            for ($c = 1; $c -le $taskShape.Table.Columns.Count; $c++) {
                foreach ($border in 1..4) {
                    $taskBorder = $taskShape.Table.Cell($r,$c).Borders.Item($border)
                    $taskBorder.ForeColor.RGB = 15914664
                    $taskBorder.Weight = 0.5
                    $taskBorder.Visible = -1
                }
            }
        }
    }
    if ($taskShape.HasChart -eq -1) { $taskStats.charts += 1 }
    if ($taskShape.HasTextFrame -eq -1 -and $taskShape.TextFrame.HasText -eq -1) {
        $taskStats.textboxes += 1
        $frame = $taskShape.TextFrame2
        $innerW = $taskShape.Width - $frame.MarginLeft - $frame.MarginRight
        $innerH = $taskShape.Height - $frame.MarginTop - $frame.MarginBottom
        if ($frame.TextRange.BoundWidth -gt $innerW + 1.5 -or $frame.TextRange.BoundHeight -gt $innerH + 1.5) {
            $taskFailures.Add(@{name=$taskShape.Name; kind='text-overflow'; text=$taskShape.TextFrame.TextRange.Text})
        }
    }
}
foreach ($taskShape in $taskSlide.Shapes) {
    Test-TaskShape $taskShape
    if ($taskShape.Left -lt -0.75 -or $taskShape.Top -lt -0.75 -or $taskShape.Left + $taskShape.Width -gt 950.75 -or $taskShape.Top + $taskShape.Height -gt 475.75) {
        $taskFailures.Add(@{name=$taskShape.Name; kind='outside-slide'})
    }
}
$taskDeck.Save()
$taskSlide.Export($taskPreviewPath, 'PNG', 3800, 1900)
@{
    exact_file=$taskDeck.FullName
    saved=$taskDeck.Saved
    slides=$taskDeck.Slides.Count
    top_level_shapes=$taskSlide.Shapes.Count
    recursive_counts=$taskStats
    renderer='Microsoft PowerPoint 16.0 COM, explicit presentation path'
    failures=$taskFailures.ToArray()
    preview=$taskPreviewPath
} | ConvertTo-Json -Depth 5


