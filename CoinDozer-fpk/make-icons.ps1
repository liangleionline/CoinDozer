param([string]$Dir = 'C:\Users\liang\Doubao\chats\2026-11-27\new-chat-7\CoinDozer-fpk')
Add-Type -AssemblyName System.Drawing
$src = Join-Path $Dir 'icon_src.png'
$img = [System.Drawing.Image]::FromFile($src)
Write-Output ("src: {0}x{1} fmt={2}" -f $img.Width, $img.Height, $img.PixelFormat)

function Save-Square {
    param([System.Drawing.Image]$Source, [int]$Size, [string]$Out)
    $bmp = New-Object System.Drawing.Bitmap -ArgumentList $Size, $Size
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.Clear([System.Drawing.Color]::Transparent)
    $rect = New-Object System.Drawing.Rectangle -ArgumentList 0, 0, $Size, $Size
    $g.DrawImage($Source, $rect)
    $bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $bmp.Dispose()
}

Save-Square -Source $img -Size 256 -Out (Join-Path $Dir 'icon_256.png')
Save-Square -Source $img -Size 64 -Out (Join-Path $Dir 'icon_64.png')
$img.Dispose()
Get-ChildItem (Join-Path $Dir 'icon_256.png'), (Join-Path $Dir 'icon_64.png') | Select-Object Name, Length
