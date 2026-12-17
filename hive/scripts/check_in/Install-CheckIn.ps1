param (
    [Parameter(Position=0,mandatory=$true)]
	[string]$Computer,
	[Parameter(Position=1,mandatory=$true)]
	[string]$User
)

mkdir "\\$Computer\c$\Windows\System32\CheckIn"
& icacls "\\$Computer\c$\Windows\System32\CheckIn" /grant '"Everyone":(OI)(CI)F'
cp "$PSScriptRoot\check_in.pyw" "\\$Computer\c$\Windows\System32\CheckIn" -Force
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut("\\$Computer\c`$\Users\$User\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup\check_in.lnk")
$shortcut.TargetPath = "C:\Windows\System32\CheckIn\check_in.pyw"
$shortcut.WorkingDirectory = "C:\Windows\System32\CheckIn"
$shortcut.Arguments = "/c set SERVER_HOSTNAME=$Computer && python C:\Windows\System32\CheckIn\check_in.pyw"

$shortcut.Save()