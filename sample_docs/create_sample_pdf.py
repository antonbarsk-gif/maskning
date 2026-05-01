from pathlib import Path

import fitz


ROOT = Path(__file__).resolve().parent
out = ROOT / "syntetiskt_arende.pdf"

text = """Syntetiskt ärendedokument

Anna Andersson, personnummer 19900101-1234, bor på Storgatan 12 i Uppsala.
Kontakt: anna.andersson@example.test och 070-123 45 67.

Ärendet innehåller uppgifter om sjukfrånvaro, rehabilitering och arbetsförmåga.
Anna har uppgett medlemskap i fackförening i samband med förhandling.

Det finns även en polisanmälan och brottsmisstanke i materialet.
Personen har skyddad identitet och uppgifter om barn född 2015 nämns.

Bankuppgift: SE4550000000058398257466.
Registreringsnummer: ABC123.
"""

doc = fitz.open()
page = doc.new_page(width=595, height=842)
page.insert_textbox(fitz.Rect(50, 50, 545, 792), text, fontsize=12, lineheight=1.4)
doc.save(out)
doc.close()
print(out)
