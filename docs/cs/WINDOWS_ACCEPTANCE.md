# Přejímací kontrola Windows

[English](../WINDOWS_ACCEPTANCE.md) · [Čeština](../cs/WINDOWS_ACCEPTANCE.md) · [Slovenčina](../sk/WINDOWS_ACCEPTANCE.md) · [Русский](../ru/WINDOWS_ACCEPTANCE.md)

Stav 22. listopadu 2026: uživatel potvrdil dokončení testování v0.15.0 a schválil PR #32. Tento seznam nyní cílí na v0.35.0; jednotlivé výsledky čistého počítače/DPI zde nejsou zaznamenané. Nezaškrtnuté body zůstávají neověřené; při testování nového vydání doplň důkazy pro konkrétní zařízení.

Zaznamenej edici/build Windows, architekturu CPU, rozlišení/měřítko, commit artefaktu, SHA-256, datum, testujícího a výsledky. Přilož snímky a postup reprodukce chyb. Každý bod označ PASS/FAIL s důkazem; nezaškrtnutý není ověřený.

- [ ] Stáhnout, ověřit kontrolní součet, rozbalit oba ZIPy a spustit bez Pythonu/práv správce.
- [ ] Prázdný start bez vzorových předmětů, skóre a času; ověřit cestu k datům a restart.
- [ ] Vytvořit/upravit Unicode předmět, téma a otázku se čtyřmi možnostmi; hledat/filtrovat a restartovat.
- [ ] Importovat CSV otázek/kartiček, odmítnout chybný soubor, zrušit náhled a bezpečně zopakovat chybný zápis.
- [ ] Vytvořit/odhalit/ohodnotit kartičky a ověřit uložené termíny/historii.
- [ ] Časovaný/nečasovaný test: uložit odpovědi, zavřít a pokračovat, dokončit a prohlédnout výsledek. Projít více než 20 pokusů a filtrovat historii.
- [ ] Spustit/pozastavit/dokončit soustředění; ověřit skutečný uložený čas a Statistics.
- [ ] Uložit/restartovat všechny čtyři jazyky; ověřit dlouhé popisky/azbuku, původní obsah a samostatný jazyk AI.
- [ ] V 1440×900 a 1024×700 ověřit změnu velikosti, vnořené posouvání, klávesnici, dialogy a podporovaná měřítka 100/125/150 %.
- [ ] Bez Ollamy/offline musí fungovat studium. Je-li dostupná, výslovně připojit reálný model, stream/Stop/opětovné připojení a uložený chat; zapsat model a hardware zvlášť.
- [ ] Záloha/validace/obnova dočasných dat, bezpečnostní kopie, zavření a kontrola po restartu; ostatní instance při obnově zavřít.
- [ ] Zavřít přes titulní lištu i hlavní panel a otevřít znovu; přesunout/aktualizovat aplikaci bez ztráty dat. Vyzkoušet druhou instanci/zamčená data a užitečnou chybu.

**Doplňky ve v0.33** (světlý i tmavý vzhled, 1024×700 i 1440×900, 100 % i 150 %):

- [ ] Každá stránka začíná stejnou kartou záhlaví a vyplněné má jen hlavní tlačítko; blok soustředění na Přehledu je kompaktní a předměty následují hned za ní.
- [ ] Co se dnes učit: karty k opakování, chyby z posledního testu i zkouška otevřou správnou stránku; otevřený koncept balíčku nebo otázky se nenahradí.
- [ ] Zopakovat chybné otázky z výsledku s chybami; původní výsledek zůstane v historii beze změny.
- [ ] Hledání ignoruje diakritiku a velikost písmen (`cesky` najde *Český*) v předmětech, bance otázek i kartičkách.
- [ ] Načíst text z PDF: textové PDF ze složky s diakritikou vyplní poznámky; naskenované PDF a PDF chráněné heslem se odmítnou se srozumitelnou zprávou; Zastavit čtení zruší; před Generovat se nic neodešle.
- [ ] S reálným lokálním modelem (volitelné): návrhy označené ⚠ začínají nezaškrtnuté; odpovědi Tutora jsou krátké, nápovědy po jednom kroku a Procvičit mě položí jednu otázku a počká. Zapsat model a hardware.

**Doplňky ve v0.35.0**:

- [ ] V **Místnosti pro soustředění** spusťte, pozastavte a obnovte časovač. Ověřte, že se po uložení celé relace spustí pětiminutová přestávka, že ji **Přeskočit přestávku** ukončí a že statistiky započítají jen čas studia.
- [ ] Se skutečným modelem Ollama spusťte **Ústní zkoušku**, zkontrolujte zobrazený server a model, vyžádejte si rozbor, porovnejte ho se správnou odpovědí a uložte upravitelnou kartičku. Otevřete balíček a kartičku zkontrolujte.
- [ ] V otevřeném balíčku kartiček napište text hledání a nespouštějte hledání. Otevřete dokončený chat offline a uložte odpověď jako kartičku. Otevřete její balíček a ověřte, že rozepsaný text hledání zůstal zachovaný.
- [ ] Dokončete cvičný test a otevřete mapu znalostí ve Statistikách. Zkontrolujte správné, chybné a nezodpovězené otázky, otevřete výsledek s chybami a pomocí **Procvičit toto téma** otevřete nastavení testu s vybraným tématem.

Použij [přenosnou verzi](WINDOWS_PORTABLE.md) nebo [spuštění ze zdrojů](https://github.com/turcinv/SOSkuska/blob/main/docs/cs/WINDOWS_FIRST_RUN.md). Hostované CI ověřuje start/pomocníky; neoznačuje tento ruční seznam za dokončený.
