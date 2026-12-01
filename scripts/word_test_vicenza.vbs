' Word check for the Vicenza part of the pilot: Trissino's letters (z j c-cedilla epsilon omega
' Omega on their own codes) and the Vicenza forms (p q v G long-s-t) through Stylistic Set 3.
' Line 1 Trissino's letters (with the sheet's capitals Sigma, U+01B1, U+01B7, U+0404), line 2 k ki grave apostrophe Z double hyphen, line 3 plain, line 4 the
' same text with ss03, exported to PDF.
' Usage: cscript //nologo word_test_vicenza.vbs <out.pdf> [font name]
Dim w, d, r, out, fnt, t
out = WScript.Arguments(0)
fnt = "Arrighi 1524"
If WScript.Arguments.Count > 1 Then fnt = WScript.Arguments(1)
t = "po" & ChrW(383) & "te in" & ChrW(383) & "ieme, cerca la qualit" & ChrW(&H3C9) & " del pal" & _
    "jariz" & ChrW(&H3C9) & ", Gio. Giorgio"
Set w = CreateObject("Word.Application")
w.Visible = False
Set d = w.Documents.Add
Set r = d.Range
r.Text = ChrW(&H3A9) & " " & ChrW(&H3B5) & " " & ChrW(&H3C9) & " " & ChrW(231) & " z j " & ChrW(&H3A3) & " " & ChrW(&H1B1) & " " & ChrW(&H1B7) & " " & ChrW(&H404) & " : " & _
         "s" & ChrW(&H3B5) & "c" & ChrW(&H3C9) & "nd" & ChrW(&H3C9) & " l" & ChrW(&H3B5) & "tt" & ChrW(&H3B5) & "r" & ChrW(&H3B5) & ", pia" & ChrW(231) & "a" & vbCr & _
         "kiamerem" & ChrW(&H3C9) & ", " & ChrW(&H3B5) & ChrW(&H300) & " dir" & ChrW(242) & " l" & ChrW(&H2019) & "altro, parl" & ChrW(224) & ", " & ChrW(232) & " Zeno, Ungari, Una, nomi" & ChrW(&H2E17) & vbCr & t & vbCr & t
r.Font.Name = fnt
r.Font.Size = 20
r.Font.Ligatures = 15
' Word's WdStylisticSet is a bit flag: wdStylisticSet03 = 4 (01 = 1, 02 = 2, 04 = 8 ...)
d.Paragraphs(4).Range.Font.StylisticSet = 4
d.ExportAsFixedFormat out, 17
d.Close False
w.Quit
WScript.Echo "exported " & out
