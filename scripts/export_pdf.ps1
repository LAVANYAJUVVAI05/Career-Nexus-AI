$ErrorActionPreference = 'Stop'
$ppt = New-Object -ComObject PowerPoint.Application
$pres = $ppt.Presentations.Open('c:\Users\Asus\Downloads\C-N-AI\Career_Nexus_AI_Final_Presentation.pptx', $true, $false, $false)
$pres.SaveAs('c:\Users\Asus\Downloads\C-N-AI\Career_Nexus_AI_Presentation_PDF.pdf', 32)
$pres.Close()
$ppt.Quit()
Write-Output 'PDF_EXPORT_OK'
