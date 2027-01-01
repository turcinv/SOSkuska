# Další kroky

[English](../NEXT_STEPS.md) · [Čeština](NEXT_STEPS.md) · [Slovenčina](../sk/NEXT_STEPS.md) · [Русский](../ru/NEXT_STEPS.md)

Aktuální vydání: **v0.37.0**, schéma **12**.

## Plán funkcí semestrálního projektu

Cílem je offline aplikace pro přípravu na zkoušky s jednotným levandulovým stylem, místním AI tutorem a Mochi. Přehled zachycuje stav větve `main` včetně dosud nevydaných změn. Přehled vydaných funkcí je v [seznamu změn](CHANGELOG.md).

| Oblast | Hotovo | Zbývající nápady |
| --- | --- | --- |
| AI studovna | Levandulové rozhraní, stavy odpovědi Mochi, formátované zprávy, rychlé akce a výběr předmětu. | Sbalitelná nastavení připojení, samostatná akce pro rozbor chyb čitelnější formátování kódu a animace při psaní odpovědi. |
| Ústní zkouška | Otázky z předmětu, odpovědi vlastními slovy, rozbor, průběh a upravitelný návrh kartičky. | Vyzkoušet celý postup s místním modelem na počítači pro prezentaci. |
| Kartička z odpovědi AI | Zkopírovat dotaz a odpověď do upravitelného návrhu, vybrat balíček a uložit kartičku lokálně. | Nechat AI z konverzace navrhnout konkrétní otázku s odpovědí, zvážit filtr balíčků podle předmětu a ověřit formulaci s dalším místním modelem. |
| Mapa znalostí | Propojené uzly předmětů a témat, výsledky procvičování rozlišené barvou a značkou, počty témat u předmětů, vyhledávání, filtr chyb a zkratky k otázkám, výsledkům, procvičování a kartičkám. | Zatím žádné. |
| Mochi | Čekání, psaní a dokončení ve studovně, soustředění a přestávka v místnosti, možnost vypnout animace v místnosti pro soustředění, krátká reakce ve výsledcích testu a tipy na hlavní stránce a v místnosti pro soustředění. | Zatím žádné. |
| Místnost pro soustředění | Samostatný časovač, ukazatel průběhu, oslava po uložení sezení a automatická přestávka. | Vyzkoušet celý cyklus a zvážit možnost spustit po přestávce další sezení. |
| Vizuální úpravy | Kočičí logo, světlý a tmavý motiv, interaktivní denní graf soustředění, zvýraznění karet v postranním panelu, otočení kartičky se zvýrazněním odpovědi, porovnání pokroku podle předmětu, ilustrace Mochi na prázdných obrazovkách, odezva tlačítek při najetí a stisku a jednotné nadpisy, obrysové ikony, barvy a rozestupy mezi kartami. | Ověřit při nácviku ukázky. |
| Propojení AI | Kontext vybraného předmětu, vysvětlení z výsledků testu, kartičky z chatu, poznámky z textové vrstvy PDF pro návrhy a doporučení k procvičení od Mochi offline. | Ověřit možnosti lepší přípravy poznámek z PDF. |

Při ukázce vyberte předmět, spusťte ústní zkoušku, odpovězte na otázku, projděte rozbor a uložte a otevřete výslednou kartičku. Tento postup nacvičte před případnými dalšími úpravami.

## Od 26. listopadu 2026

- **v0.27.0:** Dashboard ve stylu studijního studia.
- **v0.28.0:** logo aplikace.
- **v0.29.0:** redesign s kočičí značkou ([předání](../agents/design/cat-brand/README.md)).
- **v0.30.0:** AI generování kartiček a otázek z poznámek ([průvodce](AI_NOTE_GENERATION.md)).
- **v0.30.1:** opravy z prvního hodnocení se skutečným modelem ([záznam](../agents/design/ai-note-generation/EVALUATION.md)). Opravy se týkají odpovědí umísťovaných aplikací, ochrany proti vložení pokynů do poznámek, upozornění na návrhy, které se v poznámkách nenašly, a jazyka studijních režimů.
- **v0.31.0:** server MCP jen pro čtení ([návod](MCP_SERVER.md), [plán](../agents/MCP_SERVER_PLAN.md)): vrstva dotazů z fáze 1 (PR #76) a server přes stdio z fáze 2.
- **v0.31.1:** požadavky AI se už nezdrží, když by se garbage collector spustil v jejich pracovním vlákně; nástroj s ukázkovými daty pro přejímku MCP.
- **v0.31.2:** opravy sedmi zjištění z revize 27. listopadu ([záznam](REVIEW_FINDINGS.md)).
- **v0.32.0:** nápověda v aplikaci ([průvodce](IN_APP_HELP.md)).
- **v0.33.0:** jednotné záhlaví a hlavní akce na každé stránce, Co se dnes učit, opakování chybných otázek, stručnější Tutor, kontroly kvality návrhů a poznámky z PDF ([changelog](CHANGELOG.md)).
- **v0.33.1:** opravy z revize v0.33 ([záznam](REVIEW_FINDINGS.md)).
- **v0.33.2:** první sada oprav F52 včetně všech 11 nálezů P2. Zbývajících 26 nálezů P3 je vedeno v [záznamu revize](REVIEW_FINDINGS.md).
- **v0.34.0:** AI studovna s Mochi, formátovanými odpověďmi a rychlými akcemi pro rozepsané otázky.
- **v0.34.1:** Obnovení historie AI studovny a místní popisky v Nastavení.
- **v0.35.0:** Procvičování ústní zkoušky, kartičky z odpovědí AI, místnost pro soustředění a procvičování z mapy znalostí.
- **v0.36.0:** Vyhledávání v mapě znalostí se zkratkou do banky otázek a nové animace v místnosti pro soustředění s možností vypnutí.
- **v0.37.0:** Filtry mapy znalostí a propojené balíčky, kontext předmětu v AI studovně, grafy a porovnání předmětů ve statistikách, animované otočení kartiček a sjednocený vzhled.
- Dřívější kroky 1–5 světlého UI jsou historické; jejich vizuální směr nahrazuje kočičí značka.

## Doporučené pořadí

1. **AI studovna na Windows a macOS.**
   - Vyzkoušejte přenosné vydání na čistém počítači s Windows x64 a spuštění ze zdrojů na Macu určeném k prezentaci. Použijte dočasná data.
   - Na Windows s měřítkem 100 % a 150 % ověřte obě velikosti okna, přepínání motivu, čtyři jazyky a pole otázky. Do semestrální zprávy zachyťte Mochi při čekání, psaní a po dokončení.
   - S místním modelem Ollama ověřte zastavení po části odpovědi, opětovné připojení a otevření uloženého chatu po restartu. Do [seznamu pro Windows](WINDOWS_ACCEPTANCE.md) zapište systém, měřítko, model a výsledky.
2. **Širší hodnocení AI.** Znovu spusťte `tools/evaluate_ai.py` alespoň s jedním dalším modelem (například `llama3.2:3b`) a s dlouhými poznámkami a 20 položkami. Porovnejte se záznamem z 26. listopadu. Tutor se streamováním/Stop/opětovným připojením/historií se skutečným modelem stále potřebuje ruční průchod.
3. **Ukázka vyučujícímu a pololetní zpráva.** Koncepty scénáře ukázky, osnovy zprávy a 17 snímků obrazovky jsou v [semester](../semester/README.md) (anglicky); nacvičte nativně a doplňte zástupné údaje.
   - Nacvičte ukázku nativně na prezentačním počítači, případně pořiďte nativní snímky obrazovky a doplňte zástupné údaje.
4. **Přejímka MCP se skutečným hostitelem.** Ukázková data vytvořte pomocí `tools/make_mcp_acceptance_db.py` (viz [pravidla MCP](../agents/MCP.md)). Připojte Claude Desktop, VS Code nebo Kiro k dočasné databázi, vypište předměty, spusťte Quiz me se skrytými odpověďmi, při nečinném hostiteli obnovte v aplikaci zálohu a hostitele, verze a výsledky zapište do [plánu](../agents/MCP_SERVER_PLAN.md).
5. **Úklid.** Sloučené vzdálené větve mažte jen na výslovnou žádost; ponechte `main` a značky vydání.

Před v1.0.0 vyřešte zjištění z přejímky přes revidovaná PR a zopakujte příslušné kontroly. Nová práce, sloučení i vydání potřebují vlastní schválení. Tato aktualizace stavu neoznačuje žádný ruční výsledek jako úspěšný.
