# Nálezy revize hlavní větve Astra 6.2

[English](../REVIEW_FINDINGS.md) · [Čeština](REVIEW_FINDINGS.md) · [Slovenčina](../sk/REVIEW_FINDINGS.md) · [Русский](../ru/REVIEW_FINDINGS.md)

Záznam revize Astra 6.2 s nízkým úsilím pro v0.18.0, commit `252acc588700e46f0df5f76c9a31879104924fa2`. Soubor zůstane záznamem řešení; stav měň až po ověření opravy. Větev: `fix/main-review-findings`. Záznam nepovoluje sloučení ani vydání.

| ID | Priorita | Stav | Nález | Požadované chování |
| --- | --- | --- | --- | --- |
| A62-01 | P2 | Vydáno ve v0.18.1 | Starší formulář předmětu přepíše popis nebo termín změněný v jiném okně. | Porovnat původní obsah pod zápisovým zámkem a zachovat odmítnutý koncept. |
| A62-02 | P2 | Vydáno ve v0.18.1 | Staré potvrzení smazání odstraní otázku změněnou v jiném okně; témata používají stejný postup. | Atomicky porovnat zobrazený obsah; změna vyžaduje nové potvrzení. |
| A62-03 | P2 | Vydáno ve v0.18.1 | Návrat do banky otázek stejného předmětu ztratí rozepsanou otázku. | Zachovat editor, původní identitu a koncept při návratu ke stejnému předmětu. |
| A62-04 | P3 | Vydáno ve v0.18.1 | Oznámení selhání zálohy zůstává po úspěchu dnešní zálohy v jiném okně. | Načíst novější potvrzení úspěchu a odstranit jen překonané oznámení chyby. |

## Řešení a ověření

Všechny čtyři nálezy byly opravené ve větvi `fix/main-review-findings`, sloučené přes [PR #38](https://github.com/turcinv/SOSkuska/pull/38) a vydané ve [v0.18.1](https://github.com/turcinv/SOSkuska/releases/tag/v0.18.1). Soubor zůstává záznamem řešení a ověření.

Místní Docker/Xvfb: prošlo **306 testů** (dvě platformní přeskočení) a **18 GUI skriptů**. Nezávislá revize Sol se středním úsilím nenašla další blokující problémy. Ruční kontrola hardwaru zůstává samostatná.

- A62-01: `test_subject_draft_does_not_overwrite_concurrent_description_or_exam`; `check_state_fixes.py`.
- A62-02: `test_question_deletion_requires_reconfirmation_after_changed_answers`, `test_topic_rename_invalidates_delete_warning_without_removing_questions`, `test_disappearing_record_clears_old_confirmation_and_does_not_retry_delete`; `check_state_fixes.py`.
- A62-03: `check_state_fixes.py` — nové/upravené koncepty, opakování prvního čtení, přejmenování/smazání/obnovení tématu, výslovné zrušení a změna předmětu.
- A62-04: `test_real_external_worker_success_reconciles_failed_window`, `test_older_or_invalid_receipt_does_not_clear_unresolved_failure`; `check_scheduled_backups.py`.

[Jednotkové testy](../../tests/test_review_findings.py) · [Kontroly stavů GUI](../../soskuska/check_state_fixes.py) · [Kontroly GUI záloh](../../soskuska/check_scheduled_backups.py).


## Úplná revize main · 26. listopadu 2026 · Astra 6.2 medium

`main` · v0.26.0 · `db38e08802058480bbed250c16eeffc23bad143b`

| ID | Priorita | Stav | Nález | Reprodukce / místo | Požadované chování |
| --- | --- | --- | --- | --- | --- |
| A62-05 | P2 | Vydáno ve v0.26.1 | Starší editor balíčku při uložení názvu vrátí původní popis, přestože jiné okno uložilo nový. | `flashcard_page.py:291`, `storage.py:713`. Otevřít úpravu balíčku, jinde uložit nový popis, v původním formuláři změnit jen název a uložit: oba zápisy uspějí a nový popis se ztratí. | Pod zápisovým zámkem porovnat původní upravovaný snímek a zachovat odmítnutý koncept. |
| A62-06 | P2 | Vydáno ve v0.26.1 | Starší formulář přejmenování tématu přepíše novější název z jiného okna. | `question_bank.py:284`, `storage.py:402`. Otevřít přejmenování, jinde téma přejmenovat a poté uložit původní formulář: bez upozornění přepíše aktuální název. | Atomicky porovnat původní identitu a název tématu; zachovat odmítnutý koncept. |
| A62-07 | P3 | Vydáno ve v0.26.1 | Obnovená kartička s přijatým časem mimo UTC může chybět ve frontě a odmítat hodnocení, i když už je splatná. | `storage.py:687,811,823`, `flashcard_page.py:388`. Čas před pěti minutami uložit s `+10:00`, zálohovat, ověřit, obnovit a otevřít: fronta je prázdná a hodnocení tvrdí, že kartička ještě není splatná. | Ve všech počtech, frontách a kontrolách hodnotit skutečné časové okamžiky. |
| A62-08 | P3 | Vydáno ve v0.26.1 | Statistiky vynechají obnovený dokončený test s přijatým posunem UTC obsahujícím sekundy. | `study_statistics.py:42,45`, `backup_validation.py:28`. Po obnově času s `+03:00:07` historie počítá 1 a Statistiky za celé období 0; SQLite vrací NULL. | Sjednotit čtení časů statistik s povoleným formátem záloh a historie pro testy i opakování. |
| A62-09 | P3 | Vydáno ve v0.26.1 | Návody historie Tutora a jazyků stále uvádějí obnovu schématu 9. | `docs/TUTOR_HISTORY.md:31`, `docs/UI_LANGUAGES.md:13` a překlady; `backup.py:102` vyžaduje schéma 10. | Opravit aktuální požadavky obnovy ve čtyřech jazycích; zachovat historický popis migrací. |

CI přesného commitu prošlo všemi pěti úlohami: 322 jednotkových testů na každé platformě a všech 23 kontrol rozhraní v Linuxu. Cílené kontroly na dočasných datech reprodukovaly oba formuláře skutečnými tlačítky Uložit v Docker/Xvfb a oba časové případy přes ověření zálohy, obnovu a opětovné otevření; hlavní agent je nezávisle zopakoval. Časové nálezy vyžadují povolené formáty odlišné od běžného zápisu UTC aplikace. Širší revize pokryla běh, úložiště/migrace, studium, Tutor/režimy, předvolby, přenosy, CI/balení Windows a dokumentaci. Jde o nálezy, nikoli opravy; aplikační kód se nezměnil. Test skutečného modelu zůstává odložený a ruční přejímka hardwaru/platformy neproběhla.


## Řešení na opravné větvi

A62-05 a A62-06 porovnávají původní upravované snímky pod BEGIN IMMEDIATE. Konflikt zachová koncept, načtení je výslovné. Potvrzené uložení balíčku spotřebuje zápis před obnovením zobrazení, zablokuje uložený formulář a nabídne Obnovit balíček pouze pro čtení, i po změně v jiném okně. A62-07 používá přesné celé mikrosekundy UTC pro počty a pořadí a časové okamžiky pro hodnocení/opakování. A62-08 sdílí místní den s historií a zachová všechny čtecí dotazy v jedné transakci, bez přepsání časů nebo změny schématu 10. Krajní povolená data zůstávají dostupná a při nemožném místním převodu mají omezený náhradní výpis. A62-09 opravuje aktuální požadavky obnovy ve všech osmi návodech.

Cílené ověření: osm případů v `tests/test_astra026_fixes.py` (také ve třech časových pásmech), stávající regresní testy Statistik a `check_astra026_fixes.py` v Docker/Xvfb ve čtyřech jazycích při počátečním měřítku 100/150 %. Kontroly pokrývají zachování cizích změn i konceptů, výslovné načtení, chybu obnovení po zápisu, nezměněné obnovené řádky, pořadí a posuny se sekundami. Úplné a hostované výsledky jsou v opravném PR. Tento záznam nepovoluje sloučení ani vydání; skutečný model a ruční testy hardwaru/platformy zůstávají odložené.


## Záznam vydání · v0.26.1

A62-05–A62-09 byly sloučeny přes PR #62 a vydány ve v0.26.1. Nezávislá revize Sol medium prošla; uspělo 330 jednotkových testů (dvě platformní výjimky Linuxu), všech 24 kontejnerových kontrol rozhraní a všech pět CI úloh opravy. Původní kontrolovaný commit i důkazy výše zůstávají historické. Skutečný model a ruční přejímka platforem zůstávají odložené.

## Revize repozitáře · 27. listopadu 2026 · Sol (backend codex)

Revize `main` jen pro čtení na `b1591d7` (v0.31.1) vyžádaná od jiné rodiny modelů. Běžela na backendu `codex` v Kiro Crew, ale potvrzení spuštění uvádělo `claude-sonnet-5.5`, takže rodina modelu není potvrzena. Zpráva byla useknuta po zjištění 7. Každé zjištění níže bylo ověřeno čtením kódu; vlastní reprodukce recenzenta se dvěma Store nebyly znovu spuštěny. Stav se mění až po ověřené opravě.

| ID | Priorita | Stav | Zjištění | Požadované chování |
| --- | --- | --- | --- | --- |
| S27-01 | P2 | Vydáno ve v0.31.2 | Otevřený panel AI generování po změně Nastavení dál ukazuje starý server/model; Generovat obnoví popisek a odešle poznámky v témže kliknutí. | Při změně nastavení AI otevřené panely obnovit; pokud se cíl liší od zobrazeného, vyžadovat další kliknutí. |
| S27-02 | P2 | Vydáno ve v0.31.2 | Zahození (a dokončení) testu ignoruje odpovědi, které jiné okno uložilo po otevření potvrzení. | Porovnat revizi odpovědí pod `BEGIN IMMEDIATE`; při konfliktu test ponechat a zeptat se znovu. |
| S27-03 | P2 | Vydáno ve v0.31.2 | Potvrzení smazání předmětu a balíčku porovnávají jen názvy a počty; nahrazení kartičky počet nezmění a staré potvrzení smaže náhradu. | U obou kaskád potvrzovat podle identit/revizí podřízených záznamů (nebo revize obsahu). |
| S27-04 | P3 | Vydáno ve v0.31.2 | Uložení kartičky se zapíše před obnovením balíčku; když obnovení selže, Uložit zůstane aktivní a druhé kliknutí kartičku znovu upraví a znovu vynuluje plán. | Použít vzor opakování jen čtení po zápisu. |
| S27-05 | P3 | Vydáno ve v0.31.2 | MCP zkracuje možnosti odpovědí na 300 znaků, ačkoli zadávání povoluje 500, takže různé možnosti mohou vypadat stejně. | Vracet celé možnosti v rámci rozpočtu odpovědi; zvážit vyhledání otázky podle ID. |
| S27-06 | P3 | Vydáno ve v0.31.2 | Parser poznámek stále přijímá starší písmeno odpovědi zvolené modelem a potichu zkracuje příliš dlouhá témata. | Vyžadovat aktuální tvar; příliš dlouhá témata hlásit jako chyby validace. |
| S27-07 | P3 | Vydáno ve v0.31.2 | Když se pracovní vlákno generování nespustí, panel zůstane zaneprázdněný a blokuje změny nastavení AI i obnovu. | Zachytit selhání spuštění, vyčistit úlohu a zobrazit chybu. |

### Řešení · větev `fix/review-s27`

Všech sedm bylo opraveno s regresním pokrytím: `tests/test_review_s27.py` (S27-02, S27-03, S27-05), `tests/test_note_generation.py` (S27-06), `tests/test_mcp_server.py` (přesné vyhledání) a GUI kontroly v `check_note_generation.py` (S27-01, S27-07), `check_flashcards.py` (S27-04) a `check_practice.py` (S27-02 v UI). Vrácení každé opravy způsobilo selhání jejího testu (11 z 11 mutantů zachyceno). Linuxový kontejner: 393 jednotkových testů (dvě přeskočené kvůli platformě) a všech 26 GUI skriptů prošlo.

Opakovaná revize `8fbaea9` na backendu codex: S27-01 a S27-04 až S27-07 ověřeny. Dvě navazující věci byly opraveny: když po konfliktu v testu selže opětovné načtení, stránka nechá ovládání zamčené a ukáže chybu načtení místo tvrzení, že jsou zobrazeny aktuální odpovědi; vyhledání podle ID vrací `version` (s klíčem pro každý proces serveru, takže ji nelze použít ke zkoušení možných odpovědí), kterou Quiz me před hodnocením porovná. Dva návrhy byly záměrně odmítnuty: odpověď změněná A → B → A nebo kartička upravená a vrácená zpět stále odpovídá potvrzení, protože potvrzení porovnávají obsah, který uživatel viděl, ne historii úprav. Smaže se přesně to, co bylo zobrazeno, a čítač revizí by vyžadoval změnu schématu.

## Revize v0.33 · 2. prosince 2026 · subagenti Opus a Sonnet

Šest revizorů jen pro čtení (tři Opus, tři Sonnet) prošlo v0.32.0..v0.33.1: úložiště a testy, UI a běh, AI návrhy, PDF a pomocné procesy, dokumentaci a překlady a účinnost testů (pokusy s vrácením oprav v samostatném worktree). Stejná rodina modelů jako revize jednotlivých kroků; revize jiným modelem nebyla možná. Každé zjištění bylo před zapsáním reprodukováno nebo dohledáno v kódu. Neopraveno: nezměřená cena dotazu Co se dnes učit a dvojí zalamování popisků v záhlaví Tutora.

| ID | Priorita | Stav | Zjištění | Oprava |
| --- | --- | --- | --- | --- |
| R33-01 | P2 | Vydáno ve v0.33.1 | Návrh zkoušky otevře banku otázek jiného předmětu a zahodí v ní otevřenou otázku, téma nebo AI návrhy. | Odmítnout, dokud má tato banka otevřený formulář nebo návrhy, a říct to tam. |
| R33-02 | P2 | Vydáno ve v0.33.1 | PDF o 32 KB se ve čtečce rozbalilo na 735 MB (2,75 GB u 128 KB). | Omezit rozbalený výstup proudů v pypdf (8 MB). |
| R33-03 | P2 | Vydáno ve v0.33.1 | Čtečka PDF kontroluje limit jen mezi stránkami a běží dál i po ukončení aplikace. | Hlídací vlákno vrátí po 45 s přečtené stránky a skončí, když rodič neběží. |
| R33-04 | P2 | Vydáno ve v0.33.1 | Klíč duplicitních návrhů ignoruje diakritiku a symboly, takže se různé otázky sloučí a jedna se zahodí. | NFKC + casefold; ignorovat jen mezery, uvozovky a větnou interpunkci. |
| R33-05 | P2 | Vydáno ve v0.33.1 | Odpověď modelu v bloku kódu se na dlouhé řadě mezer zasekne na sekundy až hodiny, na vlákně Tk. | Odstranit ohraničení bez regulárního výrazu. |
| R33-06 | P3 | Vydáno ve v0.33.1 | „Ptá se na dvě věci“ označí anglický člen „a“, vztažné věty a slova v uvozovkách a mine některé české, slovenské a ruské tvary a dva otazníky. | Skupiny podle jazyka, ošetření vztažných zájmen a uvozovek, další předložky a tázací slova. |
| R33-07 | P3 | Vydáno ve v0.33.1 | Vynechané znaménko minus a část desetinného čísla projdou kontrolou čísel; pomlčky, data a časy se čtou špatně. | Části nabízet jen u seznamů a dat; číst pomlčky a rozsahy; přijmout datum nebo čas, jehož části jsou uvedené. |
| R33-08 | P3 | Vydáno ve v0.33.1 | Zkratka zkoušky přepíše výsledek nebo chybu čtení textem nastavení; potvrzené Odeslat u testu odeslaného jinde hlásí „Výsledek uložen“. | Psát jen do viditelného, úspěšně načteného nastavení; u potvrzeného Odeslat vyvolat PracticeCompletedError. |
| R33-09 | P3 | Vydáno ve v0.33.1 | Okrajové případy pomocníka PDF: FIFO blokuje, bez textu před limitem hlásí „naskenované“, výstup, který není objekt, zasekne dotazování, poznámky mohou uzavřít svůj blok. | Kontrola běžného souboru, vlastní zpráva, kontrola objektu JSON, ošetřený blok. |
| R33-10 | P3 | Vydáno ve v0.33.1 | Překlady: anglické názvy tlačítek v českých, slovenských a ruských příručkách, tvar po 2–4, špatný název Přehledu, nezdokumentovaný 7denní limit. | Přeložené popisky a neutrální spojení s čísly; limit zdokumentovat. |

Regresní testy: `tests/test_v033_review.py` a GUI kontroly v `check_question_bank.py` (původní snímek úprav po Zrušit) a `check_study_today.py` (zkratka zkoušky zachová koncept jiného předmětu).

## Úplná revize repozitáře · 2. prosince 2026 · subagenti Opus

`main` · v0.33.1 · `4a0957a` · větev `fix/review-f52`

Devět revizorů Opus jen pro čtení prošlo každý jednu část celého repozitáře: úložiště a doménová pravidla; zálohu, obnovu a zámky; importy a pomocné procesy; hlavní okno a životní cyklus; studijní stránky; panely s prací na pozadí; AI, síť a MCP; prezentaci a překlady; CI, balení a nástroje. Štítky v dokumentaci zkontroloval skript proti `APP_VERSION` a verzi schématu. Všechno stejná rodina modelů; revize jiným modelem nebyla požadována. Výchozí stav před revizí: 466 jednotkových testů a všech 32 spuštění GUI skriptů prošlo v linuxovém kontejneru.

Každý nález P2 níže revizor reprodukoval a hlavní relace ho spustila znovu, na jednorázových databázích nebo v linuxovém kontejneru (Tk 8.6). Dva mají omezení: u F52-08 byla spuštěna selhávající čtení po obnově, ale selhání při startu, které z nich plyne, je jen trasa v kódu (`app.py:138` → `:516`); u F52-09 byl 30sekundový limit spuštěn proti místnímu serveru, kdežto předpoklad, že skutečná Ollama neposílá hlavičky před prvním tokenem, ověřen nebyl. Nálezy P3 byly spuštěny tam, kde poznámky revizora uvádějí sondu, jinak se opírají o cestu v kódu. Nic neběželo na nativním macOS, Tk 9 ani Windows a nebyl použit žádný skutečný model. Žádný nález nedosáhl P1. Jde o nálezy, ne o opravy: kód aplikace je v tomto commitu beze změny a pokusy s vrácením oprav plánované pro tuto revizi ještě neproběhly. Tento záznam neopravňuje ke sloučení ani k vydání.

| ID | Priorita | Stav | Zjištění | Požadované chování |
| --- | --- | --- | --- | --- |
| F52-01 | P2 | Vydáno ve v0.33.2 | Ctrl+K, zkratka hledání, nejdřív spustí vestavěné „smazat do konce řádku“ v poli nebo textovém poli s fokusem (`app.py:127`); smazaný text nejde vrátit. | Obsloužit zkratku v polích dřív než vestavěnou vazbu; text zachovat. |
| F52-02 | P2 | Vydáno ve v0.33.2 | V Kartičkách zahodí + Nová kartička, Upravit, Smazat → Zrušit, Studovat splatné nebo Upravit balíček v témže balíčku jeho AI návrhy a zastaví běžící generování (`flashcard_page.py:94`). | Zachovat návrhy, dokud zůstává otevřený stejný balíček, nebo akci odmítnout jako zkratka na Přehledu. |
| F52-03 | P2 | Vydáno ve v0.33.2 | Tlačítka Všechny balíčky a Historie hodnocení v záhlaví Kartiček zničí otevřený formulář kartičky nebo balíčku bez dotazu, ačkoli Obnovit odmítne (`flashcard_page.py:67`). | Dát jim stejnou ochranu konceptu jako má Obnovit. |
| F52-04 | P2 | Vydáno ve v0.33.2 | V Mých předmětech Smazat u jiného předmětu skryje otevřený formulář úprav a vymaže jeho snímek; Zrušit ho neobnoví (`subjects.py:146`). | Zahájení mazání nikdy nezavře otevřený editor, stejně jako v bance otázek. |
| F52-05 | P2 | Vydáno ve v0.33.2 | V bance otázek + Nové téma nebo Přejmenovat téma skryje rozepsanou otázku; Zrušit ji nevrátí a + Nová otázka ji vyprázdní (`question_bank.py:263`). | Formulář otázky ponechat, nebo ho po zavření formuláře tématu obnovit. |
| F52-06 | P2 | Vydáno ve v0.33.2 | Vytvoř svůj první předmět na Přehledu vymaže rozepsaný nový předmět (`app.py:922`). | Použít ochranu z Přidat předmět: nikdy nevolat `show_form` přes otevřený koncept. |
| F52-07 | P2 | Vydáno ve v0.33.2 | PDF o 8,5 KB, které opakovaně volá jeden form XObject, dostane pomocný proces PDF na 1 GB za 5 sekund a přes 4 GB před zásahem hlídače; každý proud zůstává pod limitem 8 MB (`pdf_text.py:26`). | Omezit počet volání formulářů a text sestavený na stránku; přečtené zachovat. |
| F52-08 | P2 | Vydáno ve v0.33.2 | Validace zálohy přijme datum zkoušky s mezerou a neomezený počet sekund relace. Ručně upravená záloha s jedním z nich se obnoví a čtení Přehledu pak selhávají (`backup_validation.py`). | Rozhodnuto 2. prosince: odmítat jen to, co rozbíjí čtení. Nekanonické datum zkoušky a sekundy relace nad 10^9 se odmítnou; názvy a texty s mezerami navíc se dál přijímají, stejně jako od revize obnovy soustředění. Databáze, která datum s mezerou už obsahuje z dřívější obnovy, se neopravuje. |
| F52-09 | P2 | Vydáno ve v0.33.2 | 30sekundový limit socketu omezuje i čekání na první bajt odpovědi, takže 300sekundový limit návrhů a 180sekundový limit Tutora se před začátkem proudu nemohou uplatnit (`ollama_client.py:93,184`). | Na první bajt čekat až 120 sekund v rámci celkového limitu a potom ponechat limit nečinnosti 30 sekund. |
| F52-10 | P2 | Vydáno ve v0.33.2 | Názvy témat a předmětů v rozbalovacích nabídkách procházejí zpětným překladem: téma „Exam questions“ se v češtině, slovenštině a ruštině zobrazí jako „Topic: Exam otázek“. Uložená hodnota je správná (`localization_widgets.py:25`). | Sestavovat tyto popisky s výslovnými zástupnými znaky; uživatelské názvy nikdy neposílat do vzorů. |
| F52-11 | P2 | Vydáno ve v0.33.2 | Hlášení o chybné hlavičce CSV a chyby HTTP z Ollamy se skládají spojováním, neodpovídají žádnému vzoru v katalogu a zůstávají anglicky (`csv_import.py:84`, `ollama_client.py:213`). | Použít klíče se zástupnými znaky ve všech čtyřech katalozích; odstranit mrtvé klíče s úlomky. |
| F52-12 | P3 | Otevřeno | Neúspěšná čtení nenabídnou opakování: přechod na Přehled vyhodí chybu bez nastavení `refresh_pending`; seznamy předmětů a otázek se zničí dřív, než se načtou; neúspěšné obnovení po potvrzeném uložení neukáže žádnou zprávu (`app.py:722,774`, `subjects.py:133,178`, `question_bank.py:423`). Žádný zápis se neopakuje. | Číst před zničením; chybu zachytit, ukázat oznámení a naplánovat opakování čtení. |
| F52-13 | P3 | Otevřeno | Otevření editoru jiné otázky při selhaném čtení tiše nastaví otevřené otázce Bez tématu; uložení pak téma zahodí (`question_bank.py:307`). | Nejdřív číst, pak měnit stav formuláře; chybu ohlásit. |
| F52-14 | P3 | Vydáno ve v0.33.2 | Po potvrzeném smazání kartičky nechá neúspěšné čtení balíčku potvrzovací panel s nefunkčním Potvrdit a bez zprávy, že kartička byla smazána (`flashcard_page.py:446`). | Po potvrzení smazání potvrzovací panel nahradit a říct to. |
| F52-15 | P3 | Vydáno ve v0.33.2 | Po neúspěšném načtení Statistik vyvolaném změnou období ukazuje výběr nové období nad starou sestavou (`statistics_page.py:26`). Nespuštěno. | Vrátit výběr na období zobrazené sestavy. |
| F52-16 | P3 | Vydáno ve v0.33.2 | `create_topic` a `create_question` validují mimo zápisový zámek: souběžné smazání dá „název tématu už existuje“ nebo surový `IntegrityError` (`storage.py:432,488`). | Validovat a vkládat pod `BEGIN IMMEDIATE`. |
| F52-17 | P3 | Vydáno ve v0.33.2 | Uložené konverzace Tutora se řadí podle surového textu `updated_at`, zbývající případ A62-07/08 (`storage.py:268`). | Řadit podle `study_utc_key`. |
| F52-18 | P3 | Vydáno ve v0.33.2 | Otevření databáze s aktuálním schématem vždy bere zápisový zámek a přepíše soubor; čtenář držený pět sekund způsobí, že start selže s „database is locked“ (`storage.py:122`). | Brát zápisový zámek jen tehdy, když je potřeba migrace. |
| F52-19 | P3 | Vydáno ve v0.33.2 | Obnovené čítače nemají horní mez: na maximu vyhodí uložení v Nastavení `OverflowError`, revize nebo počet hodnocení hodnocené kartičky se změní na desetinné číslo a pozdější zálohy té databáze jsou odmítnuty a sekvence ID způsobí selhání dalšího vložení (`backup_validation.py`). | Revize předvoleb, revize a počet hodnocení kartičky a uložené sekvence ID nad 2^62 se odmítnou. Revize zkopírovaná do historie hodnocení se nikdy nezvyšuje a omezena není. |
| F52-20 | P3 | Otevřeno | Záloha nebo obnova, které vyprší čas uvnitř SQL příkazu, hlásí „interrupted“ místo zprávy o vypršení času (`backup.py:54`). | Hlásit zprávu o vypršení času. |
| F52-21 | P3 | Otevřeno | Na Windows může cíl končící tečkou nebo mezerou projít `protect_path` u doprovodného souboru, který ještě neexistuje (`backup.py:34`). Nespuštěno. | Takové názvy normalizovat nebo odmítnout. |
| F52-22 | P3 | Otevřeno | Chyby zámku matou: nezapisovatelná složka vyhodí surový `PermissionError`, každá chyba zámku říká „zavřete ostatní okna“, start hlásí jen chyby databáze a hodnot a MCP server vrací obecnou chybu nástroje (`database_lock.py:12,36`, `app.py:1214`, `mcp_server.py:59`). | Na tu zprávu mapovat jen „obsazeno“; ostatní hlásit tím, čím jsou. |
| F52-23 | P3 | Otevřeno | Denní zálohy na svazek bez pevných odkazů selžou každý den s „zkontrolujte složku a volné místo“; průvodce plánem požadavek neuvádí (`backup.py:63`). Nespuštěno. | Zdokumentovat ve čtyřech jazycích, nebo přidat náhradní cestu bez přepsání. |
| F52-24 | P3 | Otevřeno | Na Windows se může čtení plánu bez zámku v panelu srazit s nahrazením potvrzenky pomocným procesem (`automatic_backup.py:80`). Nespuštěno. | Nahrazení krátce opakovat, nebo číst pod zámkem plánu. |
| F52-25 | P3 | Otevřeno | Jediný řídicí znak kdekoli v CSV odmítne celý soubor bez čísla záznamu (`csv_import.py:66`, `flashcard_csv_import.py:39`). | Nechat kontrolu po záznamech pojmenovat záznam. |
| F52-26 | P3 | Otevřeno | `WorkerJob` vyhodí `ValueError` místo dokumentovaného `OSError` u argumentu obsahujícího NUL; názvy NUL obsahovat mohou (`worker_job.py:17`). | Vyhodit dokumentovanou chybu; odmítnout řídicí znaky v názvech. |
| F52-27 | P3 | Otevřeno | Panely zálohy a plánu rozbalují výstup pomocného procesu bez kontroly tvaru; skalár nechá `busy` nastavené a ukončení odmítnuté. Dotazování CSV panelu se natrvalo zastaví, když `complete()` vyhodí chybu. Skutečné pomocné procesy takový výstup nevytvářejí (`backup_panel.py:171`, `scheduled_backups.py:117`, `csv_import_panel.py:199`). R33-09 to opravil jen ve `WorkerJob`. | Kontrolovat tvar; dotazování vždy znovu naplánovat. |
| F52-28 | P3 | Vydáno ve v0.33.2 | Připojit / obnovit v Tutoru neošetří vlákno, které se nepodaří spustit; připojení, odeslání, nastavení AI i obnova zůstanou blokované (`tutor_page.py:224`). Stejná třída jako S27-07. | Vymazat úlohu a ukázat chybu. |
| F52-29 | P3 | Otevřeno | Neúspěšné první čtení plánu záloh se nikdy neopakuje a první Načíst znovu žádá nahrazení konceptu, který neexistuje (`scheduled_backups.py:48`). | Chybějící výchozí stav nepovažovat za rozpracovaný. |
| F52-30 | P3 | Vydáno ve v0.33.2 | Zastavit souběžné s dokončeným požadavkem na návrhy přesto návrhy ukáže (`ai_generation_panel.py:433`). Nespuštěno. | Výsledek, který přijde po Zastavit, brát jako zastavený. |
| F52-31 | P3 | Otevřeno | `csv_import_panel.py:78` sahá do soukromého plátna CustomTkinter mimo `scrolling.py`. | Použít adaptér posouvání. |
| F52-32 | P3 | Otevřeno | Zavření z jiné stránky během ruční zálohy neukáže nic; zpráva jde do skrytého stavu Nastavení (`app.py:1181`). | Ukázat ji v hlavním oznámení jako větev plánu. |
| F52-33 | P3 | Vydáno ve v0.33.2 | Odpověď, která končí `done_reason: "length"`, se uloží jako úplná a použije jako kontext (`ollama_client.py:294`). | Brát ji jako useknutou odpověď. |
| F52-34 | P3 | Otevřeno | Návrhy neposílají `num_ctx`; s malým výchozím kontextem mohou dlouhé poznámky vytlačit pokyny (`note_generation.py:24`). Nespuštěno. | Poslat velikost kontextu, nebo omezit poznámky odhadem tokenů. |
| F52-35 | P3 | Otevřeno | Kontroly návrhů: rok následovaný trojciferným počtem se čte jako jedno číslo a ruské „а“ se nebere jako spojka (`note_generation.py:109,208`). R33-06 je pro ruštinu neúplný. | Nabídnout části oddělené mezerou; přidat spojku. |
| F52-36 | P3 | Otevřeno | MCP: zdroj mění chyby obsazeno, chybí a schéma na obecnou chybu zdroje, id nad 64 bitů se stane „internal error“ a Procvičit mě se nabízí pod `--no-answers`, ačkoli odpovědi potřebuje (`mcp_server.py:164,180`). | Hlásit jasné chyby; prompt nenabízet. |
| F52-37 | P3 | Otevřeno | Únik z ohrazení poznámek nezachytí plnošířkové, cyrilické ani nulové šířky podobné znaky uzavírací značky (`note_generation.py:91`). Vliv na model nespuštěn. | Před porovnáním normalizovat, nebo použít značku pro každý požadavek. |
| F52-38 | P3 | Opraveno, nevydáno | Dvě přeložené zprávy jmenují tlačítka anglicky („Use Tutor choices“, „Connect“); správně Použít volby Tutor a Připojit / obnovit. R33-10 opravil průvodce, ne katalogy. | Použít lokalizované popisky. |
| F52-39 | P3 | Otevřeno | Počty používají jeden tvar podstatného jména, takže čeština, slovenština a ruština čtou špatně po 2–4 a 21–24 („3 témat“, „21 вопросов“). | Použít neutrální formulaci počtů. |
| F52-40 | P3 | Otevřeno | Český štítek zkoušky ukazuje „ČER“ pro červen i červenec (`app.py:517`). | Použít odlišné zkratky. |
| F52-41 | P3 | Vydáno ve v0.33.2 | `tools/compare_ai_eval.py` volá `long_answer` bez špatných možností, takže u otázek nikdy nepočítá dlouhé odpovědi. Zaznamenané evaluace tím nejsou dotčeny. | Předat špatné možnosti. |
| F52-42 | P3 | Otevřeno | CI: `tools/` se nikdy nekompiluje; 10 minut GUI úlohy zahrnuje neomezený krok apt (dva starší běhy `main` tam byly zrušeny); nový push zruší běžící sestavení `main`; balík pro Windows se staví na starší opravné verzi Pythonu než linuxové testy (`ci.yml`). | Kompilovat `tools`; omezit krok apt; nerušit `main`; rozdíl zaznamenat. |
| F52-43 | P3 | Otevřeno | Důkazy o balíku pro Windows: licenční texty se kopírují, jen když existují, a nikdy se nekontrolují, zpráva neuvádí commit, otisk ani verze a chyby zpětných volání v okenní aplikaci kontrola nevidí (`build_windows.py:30`, `check_windows_bundle.py`). Obsah balíku nebyl prohlédnut. | Selhat při chybějících textech; zaznamenat commit, otisk a verze. |
| F52-44 | P3 | Otevřeno | Nepřipnuté vstupy sestavení (rozsah Pillow, tranzitivní balíčky, hooky, základní obraz) dovolí, aby opakovaný běh stejného commitu vytvořil jiný balík. | Omezit sestavení, nebo zaznamenat `pip freeze`. |
| F52-45 | P3 | Otevřeno | Ochrana vzorové databáze MCP porovnává cesty přesně; jiná velikost písmen nebo podsložka datové složky projde. Běžná databáze je stále odmítnuta (`make_mcp_acceptance_db.py:42`). | Porovnávat bez ohledu na velikost písmen a odmítnout celou složku. |
| F52-46 | P3 | Vydáno ve v0.33.2 | `.codegraph/`, `.claude/`, `.agent/` a `*.db` nejsou v `.gitignore` repozitáře. | Přidat je. |
| F52-47 | P3 | Otevřeno | Průvodci uvádějí staré hodnoty jako současné ve všech čtyřech jazycích: „Schema remains 8“, „Current schema is 9“, „Published version is v0.18.1“, kontrolní seznam „targets v0.19.0“; českým, slovenským a ruským lekcím z relací chybějí čtyři anglické sekce; tři průvodci obsahují cesty z počítače jednoho vývojáře. | Sjednotit s kódem; doplnit sekce; použít neutrální cesty. |
| F52-48 | P3 | Otevřeno | Vyděleno z F52-08. Obnovenou otázku nebo kartičku, jejíž text má mezery navíc, CSV import nepozná jako duplicitu, protože porovnává uložený text přesně (`storage.py:510,882`). Validace zálohy takový text podle rozhodnutí z 2. prosince dál přijímá. | Porovnávat v kontrole duplicit importu oříznutý text. |

### Řešení · větev `fix/review-f52`

Tato část roste s každou opravou; stav výše se mění až po ověření opravy.

F52-08 a F52-19 jsou opraveny v `backup_validation.py`, s regresními testy v `tests/test_review_f52.py`. První, přísnější verze F52-08 odmítala i názvy a texty, které nebyly v uloženém tvaru. Rozbila `test_accepted_backup_subject_spacing_survives_focus_snapshot` v `tests/test_focus.py`, který vyžaduje, aby název předmětu se dvěma mezerami zůstal přijatý, a databázi, která takový název už obsahuje, by znemožnila obnovit vlastní nové zálohy. Poté bylo zvoleno užší pravidlo: odmítat jen to, co rozbíjí čtení. Testy pokrývají obě strany: datum zkoušky s mezerou, přetékající sekundy relace a čítače na hranici celého čísla se odmítnou; názvy a texty s mezerami, 24hodinová relace, velké použitelné čítače a každá zmrazená fixtura schématu po migraci se dál přijímají. Po odebrání každé nové kontroly selhal právě její test. Tři nové zprávy o odmítnutí mají klíče ve všech čtyřech katalozích rozhraní a test selže, pokud některý chybí. Místní běh na macOS: 476 jednotkových testů prošlo (12 přeskočeno bez volitelného MCP SDK). Kontejnerová sada a GUI skripty pro tyto změny znovu neběžely.

Původní mutační běh Opus ohlásil na `cee0359` 106 zkoušek. Testy zachytily 74 mutací, 31 prošlo a jedna byla ekvivalentní. Po pokračování testy zachytily 21 cílených vypnutí oprav. Nově zachytí i tři dříve přeživší mutace týkající se nedokončených testů ve Statistikách, trvalého souboru zámku databáze a pozice správné odpovědi dodané modelem.

F52-07 omezuje množství načteného textu a počet vykreslení objektů XObject na stránce. Při přerušení se načtený text zachová. F52-09 zavádí až 120 sekund pro první bajt a 30 sekund pro další čtení v rámci původního celkového limitu. F52-11 překládá chyby záhlaví CSV a stavy HTTP se zachováním technických údajů. F52-33 ponechá odpověď ukončenou kvůli limitu délky neúplnou. Tutor zachová přijatý text a panel návrhů doporučí požádat o méně položek.

- Ctrl+K přesune kurzor do vyhledávání a zachová text. Dotčené akce zachovají rozpracované formuláře předmětů, otázek, balíčků a kartiček. Návrhy AI zůstanou k dispozici při práci ve stejném balíčku (F52-01–06).
- Nabídky témat a předmětů zobrazují uložené názvy doslova. Statistiky při chybě ponechají období zobrazeného přehledu a opakují načtení požadovaného období. Po smazání kartičky lze znovu načíst seznam (F52-10, F52-14–15).
- Při vytváření témat a otázek se vazby ověřují pod zámkem zápisu. Otevření databáze s aktuálním schématem zámek zápisu nepotřebuje. Historie Tutora řadí konverzace podle skutečného času bez ohledu na časové pásmo (F52-16–18).
- Tutor umožní opakovat připojení po selhání spuštění pracovní úlohy. Zastavení zahodí i návrhy AI čekající ve frontě. Nástroj pro vyhodnocení porovnává délky možností a Git ignoruje lokální metadata agentů a databáze (F52-28, F52-30, F52-41, F52-46).

Ověření pokračování v Linuxu zahrnulo 487 jednotkových testů se dvěma přeskočenými platformními testy a všech 32 skriptů GUI pod Xvfb. Protokol Ollamy ověřil lokální testovací server. Nativní GUI v macOS, vstup Tk 9, Windows a skutečný model Ollama zůstávají neověřené. Sol 6.2 nezávisle zkontroloval `3b16262`. Následná oprava zavře formulář po smazání editovaného předmětu, upraví hlášku o limitu v návrzích a přidá fokus vyhledávání v otevřeném balíčku na Ctrl/Cmd+K.

Těchto 22 oprav bylo sloučeno přes [PR #101](https://github.com/turcinv/SOSkuska/pull/101) a vydáno ve v0.33.2. Zbývající nálezy P3 eviduje tabulka.
