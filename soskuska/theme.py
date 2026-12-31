"""Paired (Light, Dark) roles for the SOSkúška cat brand.

Brand palette: Charcoal #2B2A34, Lavender #9884D6, Violet #C9B6F2, Cream #F6F3FA.
Button fills use a deeper lavender so white labels keep 4.5:1 contrast.
"""
BRAND = dict(charcoal='#2B2A34', lavender='#9884D6', violet='#C9B6F2', cream='#F6F3FA')

COLORS = dict(
    bg=('#F6F3FA','#1F1E26'), sidebar=('#FFFFFF','#2B2A34'),
    card=('#FFFFFF','#2B2A34'), raised=('#EFE9FA','#383642'),
    border=('#7D7394','#77728A'), outline=('#8873CC','#9884D6'),
    accent=('#6B57B8','#C9B6F2'),
    hover=('#5E4AA8','#C9B6F2'), primary=('#6E5ABF','#6E5ABF'),
    primary_hover=('#6450B5','#6450B5'), primary_press=('#504099','#504099'),
    selected=('#ECE4FA','#3E3655'),
    secondary_hover=('#E2D8F6','#45405A'), secondary_press=('#DBCEF2','#51466A'),
    text=('#2B2A34','#F6F3FA'), secondary=('#625B72','#DAD4E4'),
    on_primary=('#FFFFFF','#FFFFFF'), disabled_on_primary=('#F4EEFF','#F4EEFF'),
    green=('#126B50','#86DEC3'), warning=('#8A4B08','#F4CB7A'),
    danger=('#B91C1C','#991B1B'), danger_hover=('#991B1B','#B91C1C'),
    danger_press=('#7F1D1D','#7F1D1D'),
    nav_bg=('#2B2A34','#2B2A34'), nav_text=('#F6F3FA','#F6F3FA'),
    nav_secondary=('#BDB6CB','#BDB6CB'), nav_selected=('#7A66C7','#7A66C7'),
    nav_hover=('#3A3845','#3A3845'), nav_press=('#463B58','#463B58'),
    nav_selected_press=('#6D58B1','#6D58B1'), nav_accent=('#FFFFFF','#FFFFFF'),
    nav_decor=('#9884D6','#9884D6'),
    focus_bg=('#E9E1F8','#2A2538'), focus_text=('#2E2547','#F6F3FA'),
    focus_secondary=('#5B4E78','#D3C8E6'), focus_track=('#CFC1EC','#4F4566'), focus_accent=('#6E5ABF','#C9B6F2'))
