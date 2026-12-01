' Word check for the swash C: Word files private-use characters (U+E013) under its East Asian
' font slot, so they fall back to Calibri (Nov 5; setting NameFarEast fails on this install).
' Paragraph 1: U+E013 typed directly; 2: plain C with Stylistic Set 2 (the route that should work).
' Usage: cscript //nologo word_test_swash.vbs <out.pdf>
Dim w, d, r, out, fnt
out = WScript.Arguments(0)
fnt = "Arrighi 1524"
Set w = CreateObject("Word.Application")
w.Visible = False
Set d = w.Documents.Add
Set r = d.Range
r.Text = "1 " & ChrW(&HE013) & "orycio " & ChrW(383) & "pecu" & vbCr & _
         "2 Corycio " & ChrW(383) & "pecu, Horatius Coclius"
r.Font.Name = fnt
r.Font.Size = 20
r.Font.Ligatures = 15
d.Paragraphs(2).Range.Font.StylisticSet = 2
d.ExportAsFixedFormat out, 17
d.Close False
w.Quit
WScript.Echo "exported " & out
