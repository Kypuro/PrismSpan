Option Explicit
Dim shell, fs, root, cmd
Set shell = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
root = fs.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = root
cmd = "pythonw -m prismspan.main"
If WScript.Arguments.Count > 0 Then
    If WScript.Arguments(0) = "--tray" Then cmd = cmd & " --tray"
End If
shell.Run cmd, 0, False
