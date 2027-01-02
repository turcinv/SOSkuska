# História zmien

[English](../../CHANGELOG.md) · [Čeština](../cs/CHANGELOG.md) · [Slovenčina](CHANGELOG.md) · [Русский](../ru/CHANGELOG.md)

## Nevydané

- Bloky kódu v odpovediach AI študovne majú neproporcionálne písmo, vlastné pozadie a zalamovanie dlhých riadkov.

- Nastavenia pripojenia v AI študovni sú zbalené a chyby z posledného testu s chybami možno otvoriť skratkou.

- Mochi ponúka tipy na učenie na hlavnej stránke a povzbudenie počas sústredenia.

- Mochi oslávi bezchybný test alebo vás povzbudí na precvičenie otázok, ktoré sa nepodarili.

- Mochi odporučí tému na precvičenie podľa nedávnych výsledkov a otvorí nastavenie testu pre túto tému.

## 0.37.0 — 2027-01-01

- Zjednotenie nadpisov kariet, obrysových ikon, farieb motívu a rozostupov v aplikácii.

- Zvýraznenie vybranej položky bočného panela po zmene rozloženia správne obklopuje ikonu aj popis.

- Pridať jemné farebné zvýraznenie pri prejdení kurzorom a stlačení študijných tlačidiel, bočnej navigácie a potvrdení.

- Pridať vlastné ilustrácie Mochi na prázdne študijné obrazovky vo svetlom aj tmavom motíve.

- V štatistikách porovnajte podiel predmetov na uloženom čase sústredenia a úspešnosť v testoch.

- Pri odhalení odpovede sa kartička otočí, odpoveď sa zvýrazní levanduľovou farbou a sprístupní sa hodnotenie.

- Mapa znalostí pri každej téme značkou ukazuje, či je všetko správne, alebo obsahuje chyby. Pri predmetoch počíta oboje a na obrazovku sa zmestí viac tém. Otvorená téma zostane na mieste a jej výsledky sa krátko orámujú.

- Pri prepnutí stránky sa vybraná karta v bočnom paneli krátko zvýrazní levanduľovou farbou. Opätovný výber karty nepreruší zobrazenie stránky.

- Štatistiky uľahčujú porovnanie času sústredenia a umožňujú zobraziť aktivitu za vybraný deň.

- Výber študijného predmetu v AI študovni umožňuje odpovedať s použitím jeho uložených materiálov.

- Prechod z témy na mape znalostí k priradeným balíčkom kartičiek a možnosť priradiť tému v úpravách balíčka. Schéma 12 pridáva voliteľné priradenie témy k balíčku. Existujúce balíčky zostanú bez témy a zálohy schém 10 a 11 sa dajú naďalej obnoviť.

- Filtrovanie mapy znalostí na témy s nesprávnymi alebo nezodpovedanými otázkami.

## 0.36.0 — 2026-12-28

- Vyhľadávanie tém a predmetov v mape znalostí s prechodom priamo na uzol témy.

- Pridaná skratka Otvoriť otázky pre témy v mape znalostí.

- Mapa znalostí zobrazuje prepojené uzly so zbaliteľnými vetvami predmetov a podrobnosťami vybratej témy.

- Nastavenie Animovať Mochi umožňuje vypnúť animácie. V existujúcich databázach sú predvolene zapnuté a zálohy schémy 10 je stále možné obnoviť.

- Mochi krátko oslávi uložené sústredenie a počas prestávky spí.

## 0.35.0 — 2026-12-17

- Po zmazaní chatu už jeho odpovede nemožno vybrať na tvorbu kartičky, ani keď zlyhá načítanie histórie. Otvorenie uloženej kartičky zachová rozpísané vyhľadávanie v Kartičkách.

- Otvorte nastavenie cvičného testu pre tému priamo z mapy znalostí.

- Uložte upraviteľnú kartičku z dokončenej odpovede v AI chate, aj offline z uloženej konverzácie.

- Po uložení kartičky z ústnej skúšky môžete rovno otvoriť jej balíček.

- Miestnosť na sústredenie ponúka pokojný pohľad na časovač s Mochi, ukazovateľom priebehu a päťminútovou prestávkou po uložení celého sedenia.

- Štatistika pridáva mapu znalostí s počtami správnych, nesprávnych a nezodpovedaných otázok podľa tém a odkazom na posledný test s chybami.

- Z rozboru ústnej skúšky od Mochi možno uložiť upraviteľnú kartičku do vybraného balíčka.

- Mochi pri ústnej skúške rozlišuje úplnú, čiastočnú, nesprávnu alebo neistú odpoveď. Pri neistote odkáže na odpoveď z banky otázok.

- AI študovňa pridáva **ústnu skúšku** až s tromi otázkami z vybraného predmetu. Odpovedzte vlastnými slovami a vybraný model Ollama vám povie, čo bolo správne, čo chýbalo a čo si zopakovať. Tréning zostane v aktuálnom okne.

## 0.34.1 — 2026-12-09

- AI študovňa po uložení prerušenej odpovede aktualizuje prepis, aj po opakovanom uložení. Prerušený chat možno odstrániť bez obnovenia histórie. Správy v Nastaveniach a návrhoch AI používajú popisy zvoleného jazyka rozhrania (F52-38).

## 0.34.0 — 2026-12-08

- Z AI Tutor sa stala **AI študovňa** s levanduľovými prvkami, pomocníčkou Mochi, odlíšenými otázkami a odpoveďami a rýchlymi akciami na prípravu študijných otázok.

## 0.33.2 — 2026-12-02

- Overenie zálohy odmietne dátumy skúšok a počítadlá, ktoré by znemožnili čítanie alebo ďalšie ukladanie (F52-08, F52-19).
- Načítanie poznámok z PDF zachová doteraz načítaný text, keď strana dosiahne limit čítania (F52-07).
- Chat a generovanie návrhov v Ollame čakajú na prvý bajt najviac 120 sekúnd. Potom platí limit 30 sekúnd nečinnosti. Odpovede ukončené pre limit dĺžky zostávajú neúplné (F52-09, F52-33).
- Chyby hlavičky CSV s otázkami a chyby HTTP od Ollamy sa zobrazujú v jazyku aplikácie (F52-11).
- Ctrl+K presunie kurzor do vyhľadávania a zachová text. Dotknuté akcie zachovajú rozpísané formuláre predmetov, otázok, balíčkov a kartičiek. Návrhy AI zostávajú k dispozícii pri práci v tom istom balíčku (F52-01–06).
- Ponuky tém a predmetov zobrazujú uložené názvy doslova. Štatistiky pri chybe ponechajú obdobie zobrazeného prehľadu a zopakujú načítanie požadovaného obdobia. Po odstránení kartičky možno znova načítať zoznam (F52-10, F52-14–15).
- Pri vytváraní tém a otázok sa väzby overujú pod zámkom zápisu. Otvorenie databázy s aktuálnou schémou zámok zápisu nepotrebuje. História Tutora zoraďuje rozhovory podľa skutočného času bez ohľadu na časové pásmo (F52-16–18).
- Tutor umožní zopakovať pripojenie po zlyhaní spustenia pracovnej úlohy. Zastavenie zahodí aj návrhy AI čakajúce vo fronte. Nástroj na vyhodnotenie porovnáva dĺžky možností a Git ignoruje miestne metadáta agentov a databázy (F52-28, F52-30, F52-41, F52-46).

## 0.33.1 — 2026-12-02

- Opravy z revízie v0.33 (nezávislá revízia z 2. decembra 2026, [záznam](../REVIEW_FINDINGS.md)):
  - Návrh skúšky na Prehľade už neotvorí banku otázok iného predmetu cez otvorenú otázku, tému alebo AI návrhy; najprv vás požiada o uloženie alebo zrušenie.
  - Načítať text z PDF obmedzuje rozbalený obsah strán, takže malé škodlivé PDF nespotrebuje gigabajty pamäte. Po 45 sekundách vráti doteraz prečítané strany a skončí, keď aplikácia už nebeží.
  - AI návrhy: dva návrhy sú rovnaká otázka, len keď sa líšia iba veľkosťou písmen, medzerami, úvodzovkami a interpunkciou; diakritika a symboly sa novo počítajú („byt“/„být“, „A ∪ B“/„A ∩ B“). Kontrola „pýta sa na dve veci“ už neoznačuje anglický člen „a“, vzťažné vety ani slová v úvodzovkách a novo zachytí viac českých, slovenských a ruských tvarov aj dva otázniky. Vynechané znamienko mínus sa označí a pomlčky, dátumy a časy sa čítajú správne. Správna možnosť výrazne dlhšia ako nesprávne sa označí ako dlhá. Poznámky nemôžu uzavrieť blok, ktorý ich označuje ako dáta.
  - Testy: skratka skúšky už neprepíše výsledok ani chybu čítania a odoslanie testu, ktorý už odoslalo iné okno, ukáže jeho uložený výsledok s upozornením.
  - Česká, slovenská a ruská príručka používajú preložené názvy tlačidiel; spojenia s 2–4 dňami sú gramaticky správne.

## 0.33.0 — 2026-12-02

- Opravy: zrušenie mazania otázky alebo témy zachová otvorený editor aj rozpísaný text; zobrazenie balíčka, jeho tlačidlo na štúdium splatných kartičiek a zoznam balíčkov ukazujú rovnaké počty kartičiek a splatných kartičiek bez obmedzenia (jedno štúdium stále prejde najviac 100 kartičiek); vyhľadávanie všade ignoruje diakritiku a veľkosť písmen, takže „cesky“ nájde „Český“ (predmety, otázky, kartičky a server MCP, ako to už robil Pomocník); test dokončený v inom okne teraz zobrazí svoj uložený výsledok namiesto chyby. Schéma zostáva 10.
- Jednotné rozloženie stránok: každá stránka začína rovnakou kartou hlavičky (nadpis, stavový riadok, akcie) a formuláre používajú spoločné polia, ohraničené textové polia, rozbaľovacie ponuky a červené potvrdzovacie tlačidlá na mazanie a obnovenie. Farby, správanie a uložené údaje sa nemenia.
- Prehľad: kompaktnejší blok sústredenia (menšie hodiny a obrázok, výber predmetu a „Začať študovať“ v jednom riadku v širších oknách, položky kontrolného zoznamu vedľa seba), takže predmety sú vyššie. Každá obrazovka zvýrazňuje iba svoju hlavnú akciu, napríklad Začať študovať na Prehľade, Pokračovať v teste pri nedokončenom teste a Študovať splatné pri balíčkoch so splatnými kartičkami; ostatné tlačidlá majú obrysový štýl. Súhrnná dlaždica Predmety je teraz preložená.
- Čo sa dnes učiť: Prehľad navrhne až tri veci, každú s dôvodom a tlačidlom na otvorenie: balíček s najviac splatnými kartičkami, chyby v poslednom teste a prípravu na najbližšiu skúšku (tá je prvá, keď zostávajú najviac tri dni). Uložené údaje iba číta. Opisuje ho [pomocník v aplikácii](IN_APP_HELP.md).
- Opakovanie nesprávnych otázok: výsledok testu s nesprávnymi alebo nezodpovedanými otázkami môže spustiť nový test iba s nimi (zamiešané, s rovnakým časovým limitom, z uložených snímok, takže funguje aj po úprave alebo zmazaní pôvodných otázok). Pôvodný výsledok zostane v histórii bez zmeny. [História testov](PRACTICE_HISTORY.md).
- AI Tutor: kratšie odpovede s priamou odpoveďou na začiatku a jedným konkrétnym príkladom; nápoveda dáva iba ďalší krok a čaká; Precvičiť ma kladie vždy jednu novú otázku na iný detail a čaká na odpoveď. Režim Vysvetliť odpoveď si ponecháva prompt z v0.25. Overené lokálnym modelom na rovnakej sade pred zmenou a po nej.
- AI návrhy z poznámok: prompty žiadajú jeden fakt na kartičku a práve jednu jednoznačne správnu odpoveď na otázku. Návrh, ktorý sa pýta na to isté ako skorší (bez ohľadu na veľkosť písmen, diakritiku a interpunkciu), sa vynechá a vypíše. Návrhy, ktoré sa pýtajú na dve veci naraz, majú dlhú odpoveď alebo obsahujú čísla, ktoré v poznámkach nie sú, sú označené ⚠ a začínajú nezaškrtnuté, v každom jazyku. Kontrola pred uložením sa nemení. `tools/compare_ai_eval.py` porovná dva behy vyhodnotenia.
- AI návrhy z poznámok: **Načítať text z PDF…** vloží do poľa poznámok text z PDF (najviac 12 000 znakov; pred nahradením existujúcich poznámok sa opýta). Číta len PDF s textovou vrstvou, bez OCR, odmietne súbory chránené heslom a väčšie ako 20 MiB a beží v samostatnom pomocnom procese; nič sa neodošle pred Generovať. Nová povinná závislosť: `pypdf==7.1.1`.

## 0.32.0 — 2026-11-27

- Pomocník v aplikácii: tlačidlo **?** vedľa Nastavení na bočnom paneli a F1 (na Macu Cmd+?) otvoria offline návody ku všetkým stránkam v angličtine, češtine, slovenčine alebo ruštine. Pomocník sa otvorí na téme práve používanej stránky, má hľadanie bez ohľadu na diakritiku (Ctrl/Cmd+K, Esc) a odkaz na opisovanú stránku. Vytvára sa pri prvom použití, číta len pribalené súbory a nikdy nezapisuje údaje. [Návod](IN_APP_HELP.md). Schéma zostáva 10.

## 0.31.2 — 2026-11-27

- Opravy z revízie repozitára 27. novembra (S27): AI generovanie nikdy neodošle poznámky na server alebo model, ktorý panel neukázal (S27-01), a zotaví sa, keď sa jeho pracovné vlákno nespustí (S27-07); odoslanie alebo zahodenie testu, ktorého odpovede zmenilo iné okno, test ponechá a opýta sa znova (S27-02); potvrdenia zmazania predmetu a balíčka odhalia aj náhrady s rovnakým počtom a úpravy (S27-03); uloženie kartičky, po ktorom zlyhá obnovenie balíčka, opakuje len obnovenie (S27-04); server MCP vracia celé možnosti odpovedí a vie vyhľadať jednu presnú otázku (S27-05); návrhy AI musia používať aktuálny formát odpovedí a hlásia príliš dlhé témy (S27-06). Schéma zostáva 10.

## 0.31.1 — 2026-11-27

- Opravené: požiadavka AI Tutora, vysvetlenia alebo AI generovania sa mohla asi na 4 sekundy zaseknúť, keď sa garbage collector Pythonu náhodou spustil vo vlákne požiadavky a upratoval tam objekty rozhrania (čo na macOS môže aj zhodiť Tk). Upratovanie teraz beží len vo vlákne rozhrania. Nestabilné čakanie na Tutora v `check_question_explanation.py` bolo práve toto zaseknutie; teraz má regresnú kontrolu a výpis časov.
- Nový `tools/make_mcp_acceptance_db.py` vytvorí dočasnú ukážkovú databázu na test servera MCP so skutočným asistentom.

## 0.31.0 — 2026-11-27

- Server MCP len na čítanie `soskuska/mcp_server.py` (len stdio, voliteľná pripnutá závislosť `mcp==2.3.0` v `soskuska/requirements-mcp.txt`): osem nástrojov len na čítanie, dva prompty a prostriedok s predmetmi nad dopytmi z fázy 1; odpovede predvolene skryté, `--no-answers`, prístup k databáze len na čítanie pri každom volaní. Nie je v ZIPe pre Windows. [Návod](MCP_SERVER.md).
- CI: kontrola rozloženia Dashboardu stráži štart čerstvého procesu podľa času CPU a reálneho času namiesto merania celej sondy, ktorá zlyhávala na zaťažených hostovaných strojoch.
- Príprava servera MCP len na čítanie (žiadna nová závislosť, žiadna zmena GUI): umiestnenie používateľskej databázy sa presunulo z `app.py` do `storage.user_database_path()` a nový `soskuska/study_queries.py` poskytuje obmedzené študijné dopyty len na čítanie, predvolene bez kľúčov odpovedí a zadných strán kartičiek. Schéma zostáva 10.

## 0.30.1 — 2026-11-26

- Opravy kvality AI podľa vyhodnotenia so skutočným modelom: správnu odpoveď otázky umiestňuje aplikácia (žiadne nesúhlasné písmená), poznámky sú chránené pred vloženými pokynmi, návrhy jasne nenájdené v poznámkach začínajú nezačiarknuté s varovaním a študijné režimy odpovedajú v jazyku otázky. Pridáva `tools/evaluate_ai.py`. Schéma zostáva 10.

## 0.30.0 — 2026-11-26

- Návrhy AI z poznámok: vložte poznámky do balíčka alebo banky otázok, uloženým modelom Ollama vygenerujte kartičky alebo otázky s výberom z odpovedí, návrhy skontrolujte, zrušte začiarknutie chybných a výber uložte atomicky. [Návod](AI_NOTE_GENERATION.md). Schéma zostáva 10.

## 0.29.0 — 2026-11-26

- Redizajn značky s mačkou: nové logo a ikony s mačkou čítajúcou knihu, paleta Charcoal/Lavender/Violet/Cream, tlačidlá v tvare pilulky, levanduľový výber v bočnom paneli, uvítacia hlavička, súhrnné dlaždice s ikonami, banner „Pokračujte v štúdiu“ s ilustrovanou scénou a karta „Pridať predmet“. Schéma zostáva 10.

## 0.28.0 — 2026-11-26

- Miestne logo otvorenej knihy so značkou zaškrtnutia v bočnom paneli a ikonách okna; vlastná ikona Windows EXE.

## 0.27.0 — 2026-11-26

- Nový študijný priestor: Dashboard, navigation, Dark/Light.

## 0.26.1 — 2026-11-26

- Opravy po revízii Astra: A62-05–A62-09.

## 0.26.0 — 2026-11-26

- Študijné režimy AI: Explain simply / Give me a hint / Quiz me.

## 0.25.0 — 2026-11-26

- Vysvetlenia otázok: Explain this question → Prepare in Tutor → Connect / Send.

## 0.24.0 — 2026-11-25

- Nastavenia zoskupujú študijné predvoľby a rozhranie vedľa seba v širokom okne a pod sebou v kompaktnom; AI má vlastnú kartu cez celú šírku. Správa pre Uložiť/Načítať sa zobrazuje pri ovládaní aj v záhlaví. Zmena veľkosti zachová rovnaké prvky, koncepty a uložené snímky; ukladanie zostáva výslovné a aktívne časovače zachovajú pôvodnú dĺžku.
- Plán denných záloh, ručná záloha/obnova a oba importy CSV používajú spoločný vzhľad kariet, odsadenie a zalomené správy. Skupiny akcií majú tri stĺpce v širokom rozložení, inak dva. Varovanie obnovy je nad tlačidlom nevratného potvrdenia a Zrušiť. Polia náhľadu/chýb CSV majú viditeľné okraje a vlastné posúvanie. Pravidlá náhľadu, zrušenia, atomického zápisu, oddelených procesov, zatvorenia po obnove a bezpečnostnej kópie sa nemenia.

## 0.23.0 — 2026-11-25

- Štatistiky zoskupujú výber obdobia a Obnoviť do záhlavia. Tri súhrnné karty sú vedľa seba v širokom okne, inak pod sebou. Aktivita predmetov a dní zostáva nižšie s čitateľne zalomenými popismi. Zmena veľkosti zachová existujúci prehľad bez dotazu do databázy; chyba obnovenia ponechá predchádzajúcu snímku. Definície, vážená úspešnosť a počty vlastných hodnotení sa nemenia.
- AI Tutor oddeľuje ovládanie servera/modelu/jazyka a uloženej histórie do kariet, vedľa seba v širokom okne a pod sebou v kompaktnom. Výber modelu má celý riadok. Vlastník konverzácie, prepis, otázka a Odoslať/Zastaviť zdieľajú ohraničenú plochu na čítanie a písanie. Správa o obnove sa opakuje pri tlačidlách opakovania, zahodenia a prerušenia, aby bolo potvrdenie čitateľné po posune stránky. Navigácia a zmena veľkosti zachovajú koncepty, prvky, výber histórie a bežiace úlohy. Pripojenie je výslovné; otvorenie histórie zostáva offline.

## 0.22.0 — 2026-11-25

- Predmety a banka otázok teraz zoskupujú názvy, počty a akcie v záhlaví a označené hľadanie a filtre na spoločných plochách. Akcie predmetu majú dva riadky; kartičky majú dva stĺpce od 950 logických pixelov stránky, inak jeden. Zmena veľkosti preskladá existujúce kartičky bez dotazu do databázy. Polia odpovedí majú dva stĺpce od 850 logických pixelov panela, inak sú pod sebou; náhľad správnej odpovede je zvýraznený iba v zozname na úpravy. Stránkovanie zostáva po 50 otázkach. Koncepty, pôvodné snímky úprav, filtre, identita tém, kontroly zastaraného stavu a náhľad CSV zachovávajú doterajšie správanie. Vydaná verzia zostáva v0.21.0, schéma 10.

## 0.21.0 — 2026-11-25

- Nové čítacie plochy otázky a odpovede, spoločné miesto pre odhalenie a hodnotenie, akcie balíčka a prázdne stavy. Chyby zápisu sú pri ovládaní; chyba načítania ďalšej kartičky neopakuje uložené hodnotenie. Zachované plánovanie, história a import; overené štyri jazyky pri počiatočnej mierke 100/150 %.


## 0.20.0 — 2026-11-25

- Redizajn nastavení testu, záhlavia, uložených odpovedí, navigácie, výsledkov a histórie. Zachované skóre/termíny/snímky, ochrana skrytých udalostí a overenie chýb zápisu/dlhého obsahu v štyroch jazykoch pri počiatočnej mierke 100/150 %.

## 0.19.0 — 2026-11-25

- Redizajn Dashboardu, krok 2: spoločné študijné ovládanie, akcia pre prvý predmet, predmety/hľadanie nižšie, kompaktný súhrn, responzívny bočný obsah a výber sidebaru. Logické rozmery plochy/názvov; obnova/opakovanie zápisu v štyroch jazykoch pri počiatočnej mierke 100/150 %.
- Spoločný modrý/mätový vzhľad s párovými Light/Dark plochami, samostatným prejdením vedľajších tlačidiel a jednotným pozadím priebehu. Rozloženie, predvolené hodnoty a schéma 10 zostávajú; uložené dočasné snímky pred/po a skice budúceho rozloženia.

## 0.18.1 — 2026-11-22

- Oprava zastaraného ukladania predmetov a potvrdení vymazania otázok/tém; zachovanie konceptov rovnakého predmetu a nedostupných tém.
- Zohľadnenie úspešnej zálohy iného okna pri starom oznámení chyby. Štyri nálezy Astra sleduje REVIEW_FINDINGS.md; schéma zostáva 10.

## 0.18.0 — 2026-11-22

- Voliteľné denné miestne zálohy s priečinkom pre daný počítač, koordináciou okien a viditeľnými výsledkami/opakovaním.
- Zachovanie súborov aj konceptov bez zmeny schémy; kontajnerové, procesné a Windows kontroly a návody v štyroch jazykoch.

## 0.17.0 — 2026-11-22

- Obnova sústredenia po páde: kontrolné body, pozastavená obnova/zahodenie, výhradné vlastníctvo, opakovanie uloženia a zálohy schémy 10.
- Testy migrácie a prerušenia/obnovy; zladené návody v štyroch jazykoch.

## 0.16.0 — 2026-11-22

v0.16.0 pridáva uložené Light/Dark/System, použité po Save bez obnovy obrazoviek a straty aktívnej práce. System sleduje Windows/macOS, na Linuxe používa Light. Aktuálna schéma je 9. Používateľ 22. novembra 2026 potvrdil dokončenie testovania základu a schválil zlúčenie PR #32. [Nastavenie vzhľadu](APPEARANCE.md).

## 0.15.0 — 2026-11-21

v0.15.0 pridáva nepodpísaný prenosný ZIP pre Windows x64, zostavený a overený piatou úlohou CI. Pribalený pomocný program zachová oddelené CSV/zálohovacie procesy; cieľový počítač nepotrebuje Python. Automatické hostované kontroly a ručný zoznam pre čistý počítač sú oddelené; ručná preberacia kontrola zatiaľ nie je dokončená. Vydaná verzia je v0.15.0, schéma 8. [Prenosná verzia Windows a preberacia kontrola](WINDOWS_PORTABLE.md).

## 0.14.0 — 2026-11-20

História testov teraz ponúka všetky dokončené pokusy po 20 na stránku, filter uloženého názvu predmetu a miestnych dátumov vrátane oboch hraníc a otvorenie uloženého rozboru odpovedí. Koncepty filtrov a použitá stránka prežijú navigáciu; chyba čítania zachová predchádzajúce výsledky. Schéma zostáva 8. [História testov](PRACTICE_HISTORY.md).

Pridané offline testy v kontajneri s Xvfb, spoločný GUI spúšťač s časovými limitmi pre CI, kontext zostavenia iba so zdrojmi a opísané limity CPU/pamäte. Bežné kontroly už nepotrebujú okná na ploche hostiteľa. [Testy v kontajneri](CONTAINER_TESTS.md).

## 0.13.0 — 2026-11-20

Výber jazyka rozhrania je dostupný vo v0.13.0: angličtina, čeština, slovenčina a ruština. Ukladá sa osobitne od jazyka AI a použije sa po reštarte. Aktuálna schéma je 8. [Jazyk rozhrania](UI_LANGUAGES.md).

## 0.12.0 — 2026-11-20

AI Tutor teraz ukladá konverzácie lokálne vrátane pôvodného servera/modelu a stavu odpovede. Históriu možno otvoriť bez siete, výslovne sa pripojiť na pokračovanie alebo vybranú konverzáciu po potvrdení zmazať. Vydané vo v0.12.0 so schémou 7, ktorá transakčne migruje pôvodné študijné údaje. [Uložené konverzácie AI Tutor](TUTOR_HISTORY.md).

## 0.11.1 — 2026-11-20

Koreňový AGENTS.md je približne o 86 % menší (z 27,4 KB na 3,9 KB), s výslovnými odkazmi `@` a tabuľkou načítania pokynov. Všetkých 20 pôvodných sekcií zostáva zachovaných v piatich anglických súboroch pre agentov. Odkazy vyžadujú prečítanie súborov; nespoliehajú sa na automatické vloženie.

Datované poznatky uchovávajú preferencie projektu, postup kontroly/vydania a pravidlá pre importy, procesy Tk a rozpísané formuláre. Anglická, česká, slovenská a ruská verzia sú odkazované z README. Odovzdanie v0.11.0 zostáva historickým východiskovým stavom. Študijné správanie aplikácie a schéma 6 sa nemenia.

Overenie: kontrola dokumentácie nenašla blokujúci problém; overili sa všetky pôvodné sekcie, miestne odkazy, bloky kódu, ciele `@` a jazyková navigácia. Všetky štyri CI úlohy dokumentačného PR prešli. Označenie vydania prešlo kontrolou verzií, syntaxe a dokumentácie.

## 0.11.0 — 2026-11-20

Flashcards teraz podporuje import UTF-8 CSV do existujúceho balíčka: šablónu s hlavičkou, stránkovaný náhľad, odmietnutie presných duplicít a jedno atomické uloženie. Maximum 2 MiB / 500 záznamov. Nové kartičky sú ihneď splatné; pôvodné termíny a história hodnotení zostávajú zachované. Schéma zostáva 6. [Import kartičiek z CSV](FLASHCARD_CSV_IMPORT.md).

Overenie: 202 jednotkových testov a všetkých dvanásť natívnych GUI kontrol prešlo lokálne na macOS. Nálezy nezávislej kontroly Sol boli opravené a znovu skontrolované. Všetky štyri CI úlohy funkčného PR prešli: jednotkové testy na Linuxe, Windows a macOS a všetkých dvanásť GUI kontrol na Ubuntu/Xvfb.

## 0.10.0 — 2026-11-19

Banka otázok teraz podporuje import UTF-8 CSV do existujúceho predmetu: šablóna s hlavičkou, stránkovaný náhľad, odmietnutie presných duplicít a jedno atomické uloženie. Maximum 2 MiB / 500 záznamov; zoznam ukazuje 50 otázok na stránku. Schéma zostáva 6. [Import otázok z CSV](QUESTION_CSV_IMPORT.md).

csv_import.py overuje ohraničené normalizované záznamy; csv_import_worker.py izoluje parsovanie, kontrolu iba na čítanie, uloženie a šablónu s výstupom do súboru. Store.open_existing používa mode=ro/rw bez vytvárania či migrácie. Store.import_questions znovu overí dávku pod BEGIN IMMEDIATE a uloží témy/otázky jednou transakciou. Úspešná dávka sa zneplatní pred čítaním prehľadov; opakovaná obnova nič neimportuje. Stránkovanie filtruje celý zoznam a potom vykreslí 50 kariet.

Záverečná kontrola opravila riziko starého náhľadu: výber nového súboru okamžite zruší starú dávku a overenie predmetu neblokuje Tk. Overenie: 188 jednotkových testov, jedenásť natívnych kontrol počas implementácie a opakované overenie opravy, nezávislá kontrola Sol aj opätovná kontrola a všetky štyri CI úlohy funkčného PR prešli.

## 0.9.0 — 2026-11-19

Settings teraz ponúka ručnú miestnu zálohu a overenú obnovu s bezpečnostnou kópiou pred nahradením. Schéma zostáva 6. Obnova zatvorí aplikáciu; potom ju spusti znovu. Pozri [Záloha a obnova](BACKUP_RESTORE.md).

backup.py a backup_validation.py overujú súkromné samostatné snímky a aplikačné hodnoty; riadky nahrádzajú v jednej transakcii bez prevzatia cudzieho DDL. database_lock.py drží zdieľané zámky Store a výhradný zámok obnovy (flock / Windows LockFileEx). backup_worker.py beží v oddelenom procese; backup_panel.py cez Tk číta dočasný výstupný súbor, takže nehrozí plná rúra ani finalizácia Tk z pracovného vlákna. Pri obnove sa Store zatvorí a periodické callbacky pozastavia. Bezpečnostná kópia vznikne pod zápisovým zámkom; pred commitom sa overia konečné riadky a ID sekvencie.

Overenie: 156 jednotkových testov a desať natívnych kontrol na macOS s dočasnými databázami. CI funkčného PR prešlo na Ubuntu, Windows a macOS; všetkých desať GUI kontrol prešlo na Ubuntu/Xvfb. Nálezy nezávislej kontroly Sol boli opravené a znovu overené.

## 0.8.1 — 2026-11-18

Angličtina je teraz hlavným jazykom dokumentácie v koreni repozitára a v `docs/`. Česká dokumentácia je zachovaná v `docs/cs/`, vedľa slovenskej a ruskej verzie. Odkazy prepínajú medzi zodpovedajúcimi stránkami všetkých štyroch jazykov; AGENTS.md opisuje novú štruktúru. Mení sa iba dokumentácia, aplikácia aj schéma databázy zostávajú rovnaké.

## 0.8.0 — 2026-11-18

Nastavenia sa ukladajú do rovnakej databázy ako študijné údaje. Nastavenia sa ukladajú transakčne v schéme 6 s ochranou pred prepísaním zmien iného okna. Migrácia z verzie 5 zachová všetky predchádzajúce tabuľky aj údaje; staršia aplikácia novšiu schému odmietne otvoriť.

V **Settings** nastav dĺžku nasledujúcej focus relácie (1–180 minút, predvolene 15), denný cieľ (1–1 440 minút, predvolene 60), URL Ollamy, preferovaný model a jazyk AI odpovede. **Save settings** uloží a použije všetky hodnoty; rozpísané zmeny prežijú prepnutie obrazovky, ale nie zatvorenie aplikácie. Prebiehajúca aj pozastavená relácia si zachová pôvodnú dĺžku. Cieľ sa zmení hneď, historický čas sa neprepočítava.

**Use Tutor choices** iba skopíruje do formulára aktuálne voľby AI Tutor; potom použi Save settings. Priame zmeny v AI Tutor sú dočasné. Uloženie, spustenie ani návrat na obrazovku nevytvára sieťové spojenie. Pripoj sa výslovne cez Connect / refresh. Nedostupný preferovaný model sa nenahradí iným bez výberu používateľa. Jazyk platí pre AI odpovede, nie rozhranie aplikácie.

Pri aktívnej AI požiadavke najprv počkaj alebo použi Stop, kým zmeníš AI preferencie. Študijné hodnoty možno ukladať ďalej. Ak chat patrí inému serveru, najprv ho vymaž cez New chat a potvrdenie. Zapamätanie práve pripojeného servera jeho chat zachová. Chat sa pri zatvorení stále stratí.

Chyba zápisu ani konflikt s iným oknom neodstráni rozpísané hodnoty. Pred Reload si ich skopíruj; pri zmenenom formulári treba potvrdiť nahradenie druhým kliknutím. Zmeny iného okna sa nepoužijú priebežne: v tomto okne ich použije Save alebo reštart. Save použije všetky načítané hodnoty vrátane AI nastavení z druhého okna, preto môžu platiť uvedené ochrany. Neplatné uložené nastavenia zobrazia bezpečné predvolené hodnoty; opravia sa až výslovným Save.

Nastavenia sú miestne pre vybranú databázu (`--data`), bez synchronizácie a šifrovania. Chýba voľba vzhľadu, preklady UI, zálohy a ukladanie AI konverzácií.

Pri zmene servera sa preferovaný model vyberie znovu; obnovenie rovnakého servera zachová ručný výber. Overenie: 126 jednotkových testov a deväť natívnych kontrol s dočasnými údajmi; CI pre funkčné PR prešlo na troch systémoch a GUI na Ubuntu. Nezávislá kontrola Sol a opätovná kontrola opráv nenašli zostávajúce problémy.

## 0.7.0 — 2026-11-18

V AI Tutor pripoj vlastný server Ollama cez Connect / refresh, vyber model a jazyk odpovede a zadaj otázku. Odpoveď prichádza priebežne; Stop ju zastaví. Ostatné obrazovky zostávajú použiteľné počas generovania aj bez Ollamy. Chat je iba pre aktuálne spustenie aplikácie, neukladá sa do databázy.

tutor_page.py drží session chat a widgety. tutor.py zostavuje obmedzený kontext a spúšťa daemon pracovné vlákno; výsledky odovzdáva cez queue, spracovanú Tk after každých 50 ms. ollama_client.py používa štandardné http.client/ssl, GET /api/tags a streamované POST /api/chat. Pracovné vlákna nevolajú Tk ani SQLite. Ukončenie preruší sieťovú úlohu bez čakania v UI; neúspešné uloženie focus relácie naďalej bráni zatvoreniu. Schéma zostáva 5, nové externé závislosti nie sú potrebné.

23 nových testov a check_tutor.py používajú výhradne fake server Ollama na loopbacku a dočasné údaje. Overujú protokol, Unicode, chybné odpovede, prerušenie streamu/TLS handshake, limity, kontext, navigáciu a zatvorenie počas generovania. Celkovo 107 jednotkových testov a osem GUI kontrol. Tieto testy neoverujú kvalitu skutočného modelu ani jeho hardvérové nároky.

## 0.6.2 — 2026-11-17

Discard test získa zápisový zámok a potom overí termín. Ak medzitým vypršal, pokus aj odpovede sa zachovajú ako dokončený výsledok namiesto zmazania; zlyhanie zápisu ponechá pôvodné údaje na opakovanie. Ak iná inštancia rozpracovaný test odstráni, Finish zastaví opakovanie a obnoví nastavenie. Chyby SQLite možno ďalej opakovať; po chybe načítania nastavenia použi Refresh subjects alebo návrat na obrazovku.

Editor otázok ukladá kópiu pôvodného obsahu. Pri uložení ju porovná s aktuálnou otázkou pod zápisovým zámkom. Novší text, možnosti, správna odpoveď, náročnosť, téma ani vysvetlenie sa neprepíšu starým formulárom. Pri konflikte zostane rozpísaný obsah; pred opätovným otvorením Edit si ho skopíruj a zmeny spoj s aktuálnou verziou. Schéma databázy zostáva 5.

Formulár New deck obnoví ponuku predmetov pri návrate, cez Refresh aj pred uložením, bez straty názvu a popisu. Premenovaný predmet zostane vybraný podľa ID. Ak bol vybraný predmet zmazaný, Choose a subject vyžaduje výslovne zvoliť iný; formulár ho sám nenahradí iným existujúcim predmetom.

Osem nových jednotkových testov pokrýva termíny vrátane čakania na zámok, rollback, konflikty otázok a odlíšenie odstráneného testu. check_state_fixes.py navyše overuje skutočné formuláre, zachovanie rozpísaného obsahu, konflikt a nové načítanie, zachovanie výsledku po termíne a obnovu po odstránení z inej inštancie. Celkovo 84 jednotkových testov a sedem natívnych kontrol s dočasnými údajmi.

## 0.6.0 — 2026-11-17

V ponuke **Statistics** zvoľ Last 7 days, Last 30 days alebo All time. Prehľad ukazuje uložený čas a relácie, úspešnosť dokončených testov váženú otázkami, počty vlastných hodnotení kartičiek, čas podľa predmetu a dennú aktivitu. Refresh alebo návrat na obrazovku načíta novú snímku. Nejde o meranie zvládnutia učiva.

StatisticsPage volá Store.statistics(); study_statistics.py číta sessions, dokončené practice_attempts s practice_items a review_events v jednej konzistentnej čítacej transakcii. Nemení schému 5 ani údaje. UI sa obnovuje pri návrate alebo cez Refresh, pri chybe ponechá predchádzajúci report. Väzby Configure majú životnosť svojich widgetov. Ctrl+K / Cmd+K a Escape nemenia hľadanie skrytých obrazoviek.

Nových 16 testov overuje obdobia, miestne dni, váhu otázok, úplnú históriu, zachovanie po zmazaní, iba čítanie, súbežnú snímku a opakovanie po chybe. Natívna kontrola overuje prázdny stav, filtre, chybu a opakovanie, navigáciu, kompaktné rozloženie, posúvanie a otvorenie v novom procese. Celkovo 76 jednotkových testov a šesť natívnych kontrol; používajú dočasné údaje.

## 0.5.1 — 2026-11-16

Opravené označenie verzie v aplikácii a odkazy na aktuálne vydanie. História zmien, stav kartičiek a návody sú zjednotené v češtine, slovenčine a ruštine s vydanou v0.5.0. Študijné funkcie a databázová schéma sa nemenia; zdrojové vydanie bez inštalátora.

## 0.5.0 — 2026-11-16

Nová obrazovka **Flashcards**: správa balíčkov a kartičiek, hľadanie na oboch stranách, odhalenie odpovede a hodnotenie Again / Hard / Good / Easy. Vlastné deterministické plánovanie ukladá ďalší termín; nejde o SM-2 ani FSRS. Úprava kartičky obnoví splatnosť a zachová históriu. Zmazanie predmetu ponechá balíčky aj kartičky; zmazanie kartičky či balíčka zachová historické snímky. Formuláre zachovávajú rozpísaný obsah a neúspešný zápis možno zopakovať.

Overenie: 60 jednotkových testov na Ubuntu, Windows a macOS v CI; päť GUI kontrol na Ubuntu/Xvfb aj lokálne na macOS. Dokumentácia je samostatne česky, slovensky a rusky. Ide o zdrojové vydanie bez inštalátora. [Návod a pravidlá](FLASHCARDS.md).

`flashcard_page.py` obsahuje obrazovku, `repetition.py` čistú validáciu a pravidlá. Schéma 5 pridáva decks, flashcards a review_events. Termín a interval sú priamo pri kartičke. Zápis hodnotenia, snímky oboch strán a ďalšieho termínu je jedna transakcia; kontrola revízie aj splatnosti prebieha pod zápisovým zámkom. Opakované hodnotenie rovnakej revízie nevytvorí ďalší záznam. Odkazy z histórie majú ON DELETE SET NULL, kópie obsahu zostávajú. Balíčky majú k predmetu ON DELETE SET NULL, kartičky k balíčku ON DELETE CASCADE. Migrácia z verzie 4 a starších zachová existujúce údaje a výsledky testov.

## 0.4.1 — 2026-11-15

CI: Python 3.12, jednotkové testy na troch systémoch a štyri GUI kontroly na Ubuntu/Xvfb. [Výsledky](https://github.com/turcinv/SOSkuska/actions/workflows/ci.yml).

CI overuje 45 jednotkových testov, syntax a kompatibilitu závislostí na Ubuntu, Windows a macOS s Pythonom 3.12. Štyri GUI kontroly bežia na Ubuntu/Xvfb (Tk 8.6). Prvý hostovaný beh všetkých úloh prešiel. Workflow používa pripnuté verzie akcií, token iba na čítanie, časové limity a rušenie nahradených behov. Pridaná dokumentácia v češtine, slovenčine a ruštine. Študijné funkcie aj schéma databázy zostávajú rovnaké ako vo v0.4.0; nejde o nové vydanie inštalátora.

## 0.4.0 — 2026-11-15

Practice Tests — precvičovanie

Najprv vytvor predmet a otázky cez My Subjects → Questions. V Practice Tests vyber predmet, tému (všetky / bez témy / konkrétna), náročnosť a 1–100 dostupných otázok. Voliteľný limit je 5, 10, 15, 30 alebo 60 minút; Untimed nemá limit. Otázky sa náhodne vyberú bez opakovania.

Odpoveď sa uloží po každom výbere; možno ju zmeniť alebo vymazať cez Clear answer. Previous/Next menia uloženú pozíciu. Pri návrate alebo reštarte možno pokračovať cez Resume test. Naraz môže byť rozpracovaný jeden test. Discard test vyžaduje potvrdenie a odstráni iba tento rozpracovaný pokus.

Finish test po potvrdení uloží výsledok; nevyplnené otázky sa počítajú ako nesprávne. Správne odpovede a vysvetlenia sa zobrazia až po odovzdaní. Časový limit beží aj mimo obrazovky a pri zatvorenej aplikácii; po uplynutí sa test automaticky dokončí pri behu alebo návrate do aplikácie. Výsledok a otázky sú snímkou zo začiatku pokusu: neskoršia úprava či vymazanie pôvodného obsahu ich nezmení. História zobrazuje posledných 20 dokončených testov; staršie záznamy zostávajú v databáze.

Precvičovanie je dostupné od v0.4.0. Precvičovanie nepridáva vymyslený čas do súčtov časovača. AI, kartičky, import a celková štatistická obrazovka zostávajú plánované.

Migrácia na schému 4 zachová predmety, otázky a študijnú históriu. Overené 45 testami a štyrmi natívnymi kontrolami na macOS; nezávislá kontrola Sol (medium) overila opravu posunu inej obrazovky pri dokončení na pozadí. Windows/Linux a fyzické gestá zostávajú neoverené. Vydanie obsahuje zdrojový kód bez inštalátora.

## 0.3.0 — 2026-11-14

Prvé GitHub vydanie zdrojového kódu. Zahŕňa správu predmetov, banku otázok a opravy z PR #1, #2 a #3. Verzia 0.2.0 nebola samostatne vydaná. Ide o funkčný desktopový prototyp; inštalátor zatiaľ nie je súčasťou vydania.

### Nové funkcie

- Natívny Dashboard v CustomTkinteri, zbaliteľná navigácia, hľadanie, denný zoznam úloh a lokálne ukladanie bez cloudového účtu.
- My Subjects: vytváranie, úpravy a mazanie predmetov, popis, voliteľný termín skúšky a validácia Unicode.
- Question bank: témy a otázky pre každý predmet, štyri rôzne odpovede, jedna správna odpoveď, náročnosť a voliteľné vysvetlenie. Úpravy, mazanie a kombinované filtre témy, náročnosti a textu.
- Skutočné počty predmetov, tém, otázok a relácií; uložený čas, študijné série, nadchádzajúce skúšky a nedávna aktivita. Nová databáza začína prázdna.
- Časovač prepojený s predmetom, pauza, dokončenie a uchovanie názvu predmetu v študijnej histórii.
- Transakčné migrácie SQLite až na schému 3; zachovanie pôvodných úloh a relácií a kompatibilita s dátovým priečinkom ExamPrep.
- Dokumentácia v češtine, slovenčine a ruštine: inštalácia vrátane Windows od nuly, klonovanie, Git, prispievanie a súčasná/plánovaná architektúra. Anglický AGENTS.md.

### Opravy

- Zatvorenie okna aj Quit v ponuke macOS ukladajú reláciu; chyba zápisu zachová pozastavený čas a pokyn Press Finish na opakovanie.
- Zastarané potvrdenie vymazania predmetu sa pri navigácii ruší; zmena názvu či počtov obsahu vyžaduje nové potvrdenie pod SQLite zámkom. História štúdia sa zachová.
- Zlyhanie čítania nezastaví plánovanie časovača. Denná obnova sa opakuje a dátum v záhlaví sa aktualizuje po úspechu.
- Prehľad sa po uloženej relácii opakovane načítava aj v rovnaký deň; obnoví metriky a výber predmetu bez duplicitného zápisu relácie. Pokyn na uloženie neuloženej relácie zostane viditeľný.
- Jedno gesto neposúva dlhé textové pole aj stránku súčasne. Tk 9 gestá nad posuvníkom a okrajom editora sa odovzdajú textovému poľu; krátke pole umožňuje posun stránky.
- Opravené súbežné migrácie, prepínanie stĺpcov My Subjects a prístup k obsahu v kompaktnom okne.

### Overenie a rozsah

32 testov a všetky tri natívne kontroly prešli na macOS s Pythonom 3.12.13 / Tk 9.0 / CustomTkinter 5.2.2. Regresné kontroly používajú dočasné databázy, skutočné SQLite zámky, natívnu ponuku Quit a syntetické gestá posúvania.

Windows/Linux a fyzický trackpad nie sú prakticky overené. Banka otázok je editor s viditeľnou správnou odpoveďou; cvičné testy s vyhodnotením, kartičky, AI Tutor, import a inštalátory zostávajú plánované. Beh funguje offline bez platených služieb.

## 0.1.0 — 2026-11-10

Počiatočný prototyp; označenie verzie, nie oznámenie vydaného inštalátora alebo GitHub release.

- Dashboard SOSkúška v Pythone/CustomTkinteri, meniteľná veľkosť okna a zbaliteľná navigácia.
- Vyhľadávanie predmetov, denný zoznam úloh a 15-minútový časovač; ukladanie do SQLite.
- Posúvanie vrátane trackpadu Tk 9 a kompatibilita s databázou pôvodnej aplikácie ExamPrep.
- Automatické kontroly úložiska a natívny kontrolný skript; overené na macOS, Windows/Linux zatiaľ neoverené.
- Česká, slovenská a ruská dokumentácia vrátane návodu Windows od nuly; anglický AGENTS.md.
- Súkromný repozitár `turcinv/SOSkuska`. Vzorové metriky a ostatné obrazovky zostávajú v stave opísanom v dokumentácii.
