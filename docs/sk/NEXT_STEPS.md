# Ďalšie kroky

[English](../NEXT_STEPS.md) · [Čeština](../cs/NEXT_STEPS.md) · [Slovenčina](NEXT_STEPS.md) · [Русский](../ru/NEXT_STEPS.md)

Aktuálne vydanie: **v0.37.0**, schéma **12**.

## Plán funkcií semestrálneho projektu

Cieľom je offline aplikácia na prípravu na skúšky s jednotným levanduľovým štýlom, lokálnym AI tútorom a Mochi. Prehľad zachytáva stav vetvy `main` vrátane zatiaľ nevydaných zmien. Prehľad vydaných funkcií je v [zozname zmien](CHANGELOG.md).

| Oblasť | Hotovo | Zostávajúce nápady |
| --- | --- | --- |
| AI študovňa | Levanduľové rozhranie, stavy odpovede Mochi, formátované správy, rýchle akcie a výber predmetu. | Zbaliteľné nastavenia pripojenia, samostatná akcia na rozbor chýb čitateľnejšie formátovanie kódu a animácia pri písaní odpovede. |
| Ústna skúška | Otázky z predmetu, odpovede vlastnými slovami, rozbor, priebeh a upraviteľný návrh kartičky. | Vyskúšať celý postup s lokálnym modelom na počítači na prezentáciu. |
| Kartička z odpovede AI | Skopírovať otázku a odpoveď do upraviteľného návrhu, vybrať balíček a uložiť kartičku lokálne. | Nechať AI z konverzácie navrhnúť konkrétnu otázku s odpoveďou, zvážiť filter balíčkov podľa predmetu a overiť formuláciu s ďalším lokálnym modelom. |
| Mapa znalostí | Prepojené uzly predmetov a tém, výsledky precvičovania odlíšené farbou a značkou, počty tém pri predmetoch, vyhľadávanie, filter chýb a odkazy na otázky, výsledky, precvičovanie a kartičky. | Zatiaľ žiadne. |
| Mochi | Čakanie, písanie a dokončenie v študovni, sústredenie a prestávka v miestnosti, možnosť vypnúť animácie v miestnosti na sústredenie, krátka reakcia vo výsledkoch testu a tipy na hlavnej stránke a v miestnosti na sústredenie. | Zatiaľ žiadne. |
| Miestnosť na sústredenie | Samostatný časovač, ukazovateľ priebehu, oslava po uložení relácie a automatická prestávka. | Vyskúšať celý cyklus a zvážiť možnosť spustiť po prestávke ďalšiu reláciu. |
| Vizuálne úpravy | Mačacie logo, svetlý a tmavý motív, interaktívny denný graf sústredenia, zvýraznenie kariet v bočnom paneli, otočenie kartičky so zvýraznením odpovede, porovnanie pokroku podľa predmetu, ilustrácie Mochi na prázdnych obrazovkách, odozva tlačidiel pri prejdení kurzorom a stlačení a jednotné nadpisy, obrysové ikony, farby a rozostupy medzi kartami. | Overiť pri nácviku ukážky. |
| Prepojenie AI | Kontext vybraného predmetu, vysvetlenia z výsledkov testu, kartičky z chatu, poznámky z textovej vrstvy PDF na tvorbu návrhov a odporúčanie na precvičenie od Mochi offline. | Overiť možnosti lepšej prípravy poznámok z PDF. |

Pri ukážke vyberte predmet, spustite ústnu skúšku, odpovedzte na otázku, prejdite rozbor a uložte a otvorte výslednú kartičku. Tento postup si nacvičte pred prípadnými ďalšími úpravami.

## Od 26. novembra 2026

- **v0.27.0:** Dashboard v štýle študijného štúdia.
- **v0.28.0:** logo aplikácie.
- **v0.29.0:** redizajn s mačacou značkou ([odovzdanie](../agents/design/cat-brand/README.md)).
- **v0.30.0:** AI generovanie kartičiek a otázok z poznámok ([sprievodca](AI_NOTE_GENERATION.md)).
- **v0.30.1:** opravy z prvého hodnotenia so skutočným modelom ([záznam](../agents/design/ai-note-generation/EVALUATION.md)). Opravy sa týkajú odpovedí umiestňovaných aplikáciou, ochrany proti vloženiu pokynov do poznámok, upozornenia na návrhy, ktoré sa v poznámkach nenašli, a jazyka študijných režimov.
- **v0.31.0:** server MCP len na čítanie ([návod](MCP_SERVER.md), [plán](../agents/MCP_SERVER_PLAN.md)): vrstva dopytov z fázy 1 (PR #76) a server cez stdio z fázy 2.
- **v0.31.1:** požiadavky AI sa už nezdržia, keď by sa garbage collector spustil v ich pracovnom vlákne; nástroj s ukážkovými dátami na akceptáciu MCP.
- **v0.31.2:** opravy siedmich zistení z revízie 27. novembra ([záznam](REVIEW_FINDINGS.md)).
- **v0.32.0:** pomocník v aplikácii ([sprievodca](IN_APP_HELP.md)).
- **v0.33.0:** jednotná hlavička a hlavná akcia na každej stránke, Čo sa dnes učiť, opakovanie nesprávnych otázok, stručnejší Tutor, kontroly kvality návrhov a poznámky z PDF ([changelog](CHANGELOG.md)).
- **v0.33.1:** opravy z revízie v0.33 ([záznam](REVIEW_FINDINGS.md)).
- **v0.33.2:** prvá sada opráv F52 vrátane všetkých 11 nálezov P2. Zostávajúcich 26 nálezov P3 je vedených v [zázname revízie](REVIEW_FINDINGS.md).
- **v0.34.0:** AI študovňa s Mochi, formátovanými odpoveďami a rýchlymi akciami pre rozpísané otázky.
- **v0.34.1:** Obnovenie histórie AI študovne a lokalizované popisy v Nastaveniach.
- **v0.35.0:** Precvičovanie ústnej skúšky, kartičky z odpovedí AI, miestnosť na sústredenie a precvičovanie z mapy znalostí.
- **v0.36.0:** Vyhľadávanie v mape znalostí so skratkou do banky otázok a nové animácie v miestnosti na sústredenie s možnosťou vypnutia.
- **v0.37.0:** Filtre mapy znalostí a prepojené balíčky, kontext predmetu v AI študovni, grafy a porovnanie predmetov v štatistikách, animované otočenie kartičiek a zjednotený vzhľad.
- Skoršie kroky 1–5 svetlého UI sú historické; ich vizuálny smer nahrádza mačacia značka.

## Odporúčané poradie

1. **AI študovňa na Windows a macOS.**
   - Vyskúšajte prenosné vydanie na čistom počítači s Windows x64 a spustenie zo zdrojov na Macu určenom na prezentáciu. Použite dočasné dáta.
   - Na Windows pri mierke 100 % a 150 % overte obe veľkosti okna, prepínanie motívu, štyri jazyky a pole otázky. Do semestrálnej správy zachyťte Mochi pri čakaní, písaní a po dokončení.
   - S miestnym modelom Ollama overte zastavenie po časti odpovede, opätovné pripojenie a otvorenie uloženého chatu po reštarte. Do [zoznamu pre Windows](WINDOWS_ACCEPTANCE.md) zapíšte systém, mierku, model a výsledky.
2. **Širšie hodnotenie AI.** Znova spustite `tools/evaluate_ai.py` aspoň s jedným ďalším modelom (napríklad `llama3.2:3b`) a s dlhými poznámkami a 20 položkami. Porovnajte so záznamom z 26. novembra. Tutor so streamovaním/Stop/opätovným pripojením/históriou so skutočným modelom stále potrebuje ručný prechod.
3. **Ukážka vyučujúcemu a polročná správa.** Koncepty scenára ukážky, osnovy správy a 17 snímok obrazovky sú v [semester](../semester/README.md) (anglicky); nacvičte natívne a doplňte zástupné údaje.
   - Nacvičte ukážku natívne na prezentačnom počítači, prípadne nasnímajte natívne snímky obrazovky a doplňte zástupné údaje.
4. **Akceptácia MCP so skutočným hostiteľom.** Ukážkové dáta vytvorte pomocou `tools/make_mcp_acceptance_db.py` (pozri [pravidlá MCP](../agents/MCP.md)). Pripojte Claude Desktop, VS Code alebo Kiro k dočasnej databáze, vypíšte predmety, spustite Quiz me so skrytými odpoveďami, pri nečinnom hostiteľovi obnovte v aplikácii zálohu a hostiteľa, verzie a výsledky zapíšte do [plánu](../agents/MCP_SERVER_PLAN.md).
5. **Upratovanie.** Zlúčené vzdialené vetvy mažte len na výslovnú žiadosť; ponechajte `main` a značky vydania.

Pred v1.0.0 vyriešte zistenia z akceptácie cez revidované PR a zopakujte príslušné kontroly. Nová práca, zlúčenie aj vydanie potrebujú vlastné schválenie. Táto aktualizácia stavu neoznačuje žiadny ručný výsledok ako úspešný.
