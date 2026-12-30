# Rebuilding the Windows launcher

Use Windows PowerShell with the .NET Framework 4.8 compiler from the extracted application root. Close the launcher first.

~~~powershell
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /optimize+ /win32icon:source\pilot.ico /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /out:Save-Pilot-Implemented.exe source\Launcher.cs
Start-Process .\Save-Pilot-Implemented.exe -ArgumentList '--check' -Wait -PassThru | Select-Object ExitCode
~~~

Exit code 0 indicates that the local web interface and authenticated state endpoint responded. Keep the Python and Node runtimes and source directories together. The Python and JavaScript sources run directly.
