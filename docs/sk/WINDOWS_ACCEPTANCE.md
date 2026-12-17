# Preberacia kontrola Windows

[English](../WINDOWS_ACCEPTANCE.md) · [Čeština](../cs/WINDOWS_ACCEPTANCE.md) · [Slovenčina](../sk/WINDOWS_ACCEPTANCE.md) · [Русский](../ru/WINDOWS_ACCEPTANCE.md)

Stav 22. novembra 2026: používateľ potvrdil dokončenie testovania v0.15.0 a schválil PR #32. Tento zoznam teraz cieli na v0.35.0; jednotlivé výsledky čistého počítača/DPI tu nie sú zaznamenané. Nezaškrtnuté body zostávajú neoverené; pri testovaní nového vydania doplň dôkazy pre konkrétne zariadenie.

Zaznamenaj edíciu/build Windows, architektúru CPU, rozlíšenie/mierku, commit artefaktu, SHA-256, dátum, testujúceho a výsledky. Prilož snímky a postup reprodukcie chýb. Každý bod označ PASS/FAIL s dôkazom; nezaškrtnutý nie je overený.

- [ ] Stiahnuť, overiť kontrolný súčet, rozbaliť oba ZIPy a spustiť bez Pythonu/práv správcu.
- [ ] Prázdny štart bez vzorových predmetov, skóre a času; overiť cestu k dátam a reštart.
- [ ] Vytvoriť/upraviť Unicode predmet, tému a otázku so štyrmi možnosťami; hľadať/filtrovať a reštartovať.
- [ ] Importovať CSV otázok/kartičiek, odmietnuť chybný súbor, zrušiť náhľad a bezpečne zopakovať chybný zápis.
- [ ] Vytvoriť/odhaliť/ohodnotiť kartičky a overiť uložené termíny/históriu.
- [ ] Časovaný/nečasovaný test: uložiť odpovede, zavrieť a pokračovať, dokončiť a prezrieť výsledok. Prejsť viac než 20 pokusov a filtrovať históriu.
- [ ] Spustiť/pozastaviť/dokončiť sústredenie; overiť skutočný uložený čas a Statistics.
- [ ] Uložiť/reštartovať všetky štyri jazyky; overiť dlhé popisy/azbuku, pôvodný obsah a samostatný jazyk AI.
- [ ] V 1440×900 a 1024×700 overiť zmenu veľkosti, vnorené posúvanie, klávesnicu, dialógy a podporované mierky 100/125/150 %.
- [ ] Bez Ollamy/offline musí fungovať štúdium. Ak je dostupná, výslovne pripojiť reálny model, stream/Stop/opätovné pripojenie a uložený chat; zapísať model a hardvér zvlášť.
- [ ] Záloha/validácia/obnova dočasných dát, bezpečnostná kópia, zatvorenie a kontrola po reštarte; ostatné inštancie pri obnove zavrieť.
- [ ] Zavrieť cez titulnú lištu aj panel úloh a otvoriť znova; presunúť/aktualizovať aplikáciu bez straty dát. Vyskúšať druhú inštanciu/zamknuté dáta a užitočnú chybu.

**Doplnky vo v0.33** (svetlý aj tmavý vzhľad, 1024×700 aj 1440×900, 100 % aj 150 %):

- [ ] Každá stránka začína rovnakou kartou hlavičky a vyplnené má len hlavné tlačidlo; blok sústredenia na Prehľade je kompaktný a predmety nasledujú hneď zaň.
- [ ] Čo sa dnes učiť: karty na opakovanie, chyby z posledného testu aj skúška otvoria správnu stránku; otvorený koncept balíčka alebo otázky sa nenahradí.
- [ ] Zopakovať nesprávne otázky z výsledku s chybami; pôvodný výsledok zostane v histórii bez zmeny.
- [ ] Vyhľadávanie ignoruje diakritiku a veľkosť písmen (`cesky` nájde *Český*) v predmetoch, banke otázok aj kartičkách.
- [ ] Načítať text z PDF: textové PDF z priečinka s diakritikou vyplní poznámky; naskenované PDF a PDF chránené heslom sa odmietnu so zrozumiteľnou správou; Zastaviť čítanie zruší; pred Generovať sa nič neodošle.
- [ ] S reálnym lokálnym modelom (voliteľné): návrhy označené ⚠ začínajú nezaškrtnuté; odpovede Tutora sú krátke, nápovedy po jednom kroku a Precvičiť ma položí jednu otázku a počká. Zapísať model a hardvér.

**Doplnky vo v0.35.0**:

- [ ] V **Miestnosti na sústredenie** spustite, pozastavte a obnovte časovač. Overte, že sa po uložení celej relácie spustí päťminútová prestávka, že ju **Preskočiť prestávku** ukončí a že štatistiky započítajú len čas štúdia.
- [ ] So skutočným modelom Ollama spustite **Ústnu skúšku**, skontrolujte zobrazený server a model, vyžiadajte si rozbor, porovnajte ho so správnou odpoveďou a uložte upraviteľnú kartičku. Otvorte balíček a skontrolujte kartičku.
- [ ] V otvorenom balíčku kartičiek napíšte text vyhľadávania a nespúšťajte vyhľadávanie. Otvorte dokončený chat offline a uložte odpoveď ako kartičku. Otvorte jej balíček a overte, že rozpísaný text vyhľadávania zostal zachovaný.
- [ ] Dokončite cvičný test a otvorte mapu znalostí v Štatistikách. Skontrolujte správne, nesprávne a nezodpovedané otázky, otvorte výsledok s chybami a cez **Precvičiť túto tému** otvorte nastavenie testu s vybranou témou.

Použi [prenosnú verziu](WINDOWS_PORTABLE.md) alebo [spustenie zo zdrojov](https://github.com/turcinv/SOSkuska/blob/main/docs/sk/WINDOWS_FIRST_RUN.md). Hostované CI overuje štart/pomocníkov; neoznačuje tento ručný zoznam za dokončený.
