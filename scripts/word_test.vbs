' Word check for the Arrighi pilot TrueType font: a Coryciana passage with the ligatures
' (ſt ſſ ct fi, q + U+A76B -> q;), exported to PDF; then see which font the PDF embeds.
' Usage: cscript //nologo word_test.vbs <out.pdf> [font name]
Dim w, d, r, out, fnt
out = WScript.Arguments(0)
fnt = "Arrighi 1524"
If WScript.Arguments.Count > 1 Then fnt = WScript.Arguments(1)
Set w = CreateObject("Word.Application")
w.Visible = False
Set d = w.Documents.Add
Set r = d.Range
r.Text = "H" & ChrW(230) & "c " & ChrW(383) & "unt optima opima, haud ea " & ChrW(383) & "anguine" & vbCr & _
         "Ve" & ChrW(383) & "tro, atq" & ChrW(&HA76B) & " ho" & ChrW(383) & "tium adepta, inq" & ChrW(&HA76B) & " feretry" & vbCr & _
         "Templo appen" & ChrW(383) & "a Iouis, heic melior locus" & vbCr & _
         "Figendis " & ChrW(383) & "polys, atq" & ChrW(&HA76B) & " tabellulis (Chelys) do" & ChrW(99) & "torum pia" & vbCr & _
         "Diui Augu" & ChrW(383) & "tini, " & ChrW(&HA759) & " Deo, " & ChrW(&HA759) & ChrW(&H303) & " VRBS Urbs" & vbCr & _
         "Corycio " & ChrW(383) & "pecu, Horatius Coclius"
r.Font.Name = fnt
r.Font.Size = 20
r.Font.Ligatures = 15
' swash C through Stylistic Set 2: Word sends private-use characters (U+E013) to Calibri
d.Paragraphs(6).Range.Font.StylisticSet = 2
d.ExportAsFixedFormat out, 17
d.Close False
w.Quit
WScript.Echo "exported " & out
