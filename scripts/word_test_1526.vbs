' Word check for the 1526 later-italic pilot (Nov 20): an Apologi passage using only sorts the font has
' (no j k z, no q; or parentheses), with the ligatures fi ff ſt ſi ct; exported to PDF; then see which
' font the PDF embeds. Usage: cscript //nologo word_test_1526.vbs <out.pdf>
Dim w, d, r, out
out = WScript.Arguments(0)
Set w = CreateObject("Word.Application")
w.Visible = False
Set d = w.Documents.Add
Set r = d.Range
r.Text = "trin" & ChrW(383) & "ecus. MIS. Recte tu quide Sophia, " & ChrW(383) & "ed" & vbCr & _
         "si ego te pr" & ChrW(230) & "optauero, Chry" & ChrW(383) & "ium non emam" & vbCr & _
         "quando mihi i" & ChrW(383) & "ta qu" & ChrW(230) & " polliceris pr" & ChrW(230) & ChrW(383) & "tabis? ui-" & vbCr & _
         "des ut pr" & ChrW(230) & ChrW(383) & "enti opus " & ChrW(383) & "it pr" & ChrW(230) & ChrW(383) & "idio, nudo atque effu-" & vbCr & _
         "rienti homini. SOPH. Tempori tibi i" & ChrW(383) & "ta, officium, " & ChrW(339) & "conomia, facta"
r.Font.Name = "Arrighi 1526"
r.Font.Size = 20
r.Font.Ligatures = 15
d.ExportAsFixedFormat out, 17
d.Close False
w.Quit
WScript.Echo "exported " & out
