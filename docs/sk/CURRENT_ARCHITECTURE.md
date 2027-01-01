# Súčasná architektúra

[English](../CURRENT_ARCHITECTURE.md) · [Čeština](../cs/CURRENT_ARCHITECTURE.md) · [Slovenčina](CURRENT_ARCHITECTURE.md) · [Русский](../ru/CURRENT_ARCHITECTURE.md)

## v0.37.0 — materiály predmetu v AI študovni

Tutor načíta jeden vybraný predmet a jeho posledné uložené otázky a kartičky v jednej čítacej transakcii SQLite. Obmedzený kontext JSON pripojí iba k odchádzajúcej požiadavke a uloží pôvodný dotaz študenta. Návrhy z výsledkov testu zachovávajú kontext z náhľadu. Schéma zostáva 12.

## v0.36.0 — Mapa znalostí a Mochi

Mapa znalostí načítava výsledky dokončených cvičných testov za vybrané obdobie. Vyhľadávanie porovnáva názvy tém a predmetov v načítanom prehľade a otvorí príslušný uzol. Skratka do banky otázok pred prechodom overí, či predmet a téma stále existujú.

V miestnosti na sústredenie Mochi po uložení sústredenia oslavuje a počas prestávky spí. Schéma SQLite 11 ukladá voľbu Animovať Mochi. Obnova stále prijíma zálohy schémy 10.

## v0.33.2 — opravy z revízie F52

Editory predmetov, otázok a kartičiek zachovajú rozpísané zmeny pri dotknutých akciách. Ctrl/Cmd+K presunie fokus do vyhľadávania pred spracovaním klávesu editorom Tk. Čítanie PDF obmedzuje rozbalené prúdy, text a vykreslenia objektov XObject. Chat Ollamy čaká na prvý bajt najviac 120 sekúnd a odpovede ukončené pre limit dĺžky považuje za neúplné. Overenie zálohy odmietne hodnoty, ktoré by znemožnili čítanie alebo ďalšie ukladanie. SQLite overuje súvisiace záznamy pod zámkom zápisu a pri aktuálnej schéme zámok nepotrebuje. Schéma zostáva 10. [Nálezy revízie](REVIEW_FINDINGS.md).

## v0.33.1 — opravy z revízie v0.33

`pdf_text.py` obmedzuje rozbalený výstup prúdov v pypdf (8 MB) a `pdf_text_worker.py` spúšťa strážne vlákno: po 45 s vypíše doteraz prečítané strany (`assemble`) a skončí, keď proces, ktorý ho spustil, už nebeží (rodičovské PID v POSIX, držaný popisovač procesu vo Windows). `WorkerJob.poll` prijme iba objekt JSON a dá sa volať opakovane. `note_generation.question_key` používa NFKC + casefold a ignoruje iba medzery, úvodzovky a vetnú interpunkciu; `asks_two_things` triedi opytovacie slová podľa jazyka, preskočí slová v úvodzovkách, opakované vzťažné zámená a samotné opytovacie slovo na konci a počíta dva otázniky; `missing_numbers` číta pomlčky, rozsahy, dátumy a časy a už neponúka časti jedného desatinného čísla. `long_answer` označí aj správnu možnosť dlhšiu ako dvojnásobok najdlhšej nesprávnej. Skratka skúšky na Prehľade odmietne otvoriť banku iného predmetu s otvoreným formulárom alebo AI návrhmi. `complete_practice(expected_answers=…)` vyvolá `PracticeCompletedError` pre test dokončený inde. Verzia v0.33.1 tiež skrátila odpovede Tutora (systémový prompt a pokyny študijných režimov), pridala upozornenia kvality návrhov (`weak_support`, `two_questions`, `long_answer`, `missing_numbers`), skompaktnila blok sústredenia na Prehľade s jednou vyplnenou hlavnou akciou na stránku a zrušila strop počtov v balíčkoch. Schéma zostáva 10.

## v0.33.0 — spoločné stavebné prvky stránok

`ui_kit.py` vytvára časti spoločné všetkým stránkam: `page_header` (karta hlavičky s nadpisom, stavovým riadkom a voľnými riadkami pre akcie), `header_actions`, `section_card`, `entry`, `textbox` (vždy s rámikom), `option_menu` (zvýraznená výplň, čitateľný text), `search_entry` a `danger_button`. Iba vytvára widgety na vlákne Tk a používa párové roly z `theme.py`. Kópie `wrap_labels` v jednotlivých stránkach nahradila funkcia `panel_layout.wrap_labels`; hlavička zalamuje svoj nadpis aj stavový riadok sama, stránky ich preto nesmú zalamovať znova. Schéma zostáva 10.

**Čo sa dnes učiť.** `Store.study_today()` načíta v jednej čítacej transakcii balíčky so splatnými kartičkami, posledný dokončený test s počtom nesprávnych alebo nezodpovedaných otázok a najbližšiu skúšku s počtami otázok, kartičiek a splatných kartičiek predmetu. `study_today.plan` (bez Tk a SQL) z toho vytvorí najviac tri návrhy; skúška do troch dní je prvá. Panel na Prehľade leží medzi blokom sústredenia a predmetmi, obnoví sa po úspešnom čítaní v `refresh_data` a pri chybe čítania ponechá predchádzajúce návrhy. Tlačidlá využívajú bežnú navigáciu: opakovanie kartičiek (nikdy cez rozpísaný balíček či kartičku), uložený výsledok testu alebo nastavenie testu s vybraným predmetom (`PracticePage.prepare_for`; banku otázok, keď predmet otázky nemá).

**Opakovanie nesprávnych otázok.** `Store.start_practice_retry(attempt_id)` beží pod `BEGIN IMMEDIATE`: zdrojový test musí byť dokončený a žiadny iný test nesmie prebiehať. Snímky nesprávnych a nezodpovedaných položiek (vrátane `question_id` NULL) skopíruje v zamiešanom poradí do nového pokusu s menom predmetu zo zdroja, `topic_name` „Retry of test N“, bez filtra náročnosti a s rovnakým časovým limitom. Schéma sa nemení; zdrojový výsledok sa nikdy neupravuje. Tlačidlo je na obrazovke výsledku (zakázané s dôvodom, keď nebola chyba alebo prebieha iný test).

**Poznámky z PDF.** `pdf_text.py` (bez Tk a SQLite) číta textovú vrstvu PDF pomocou `pypdf` (pripnutá povinná závislosť): najviac 20 MiB a 500 strán, upravené medzery, orezanie na hranici slova na `MAX_NOTES` (12 000) s príznakom `truncated`; šifrované, bez textu, poškodené súbory a súbory, ktoré nie sú PDF, vyvolajú `PdfTextError`. `pdf_text_worker.py` ho spúšťa v izolovanom pomocnom procese (`worker_command('pdf', 'text', path)`, v zmrazenom builde cez `SOSkuska-worker`). `worker_job.WorkerJob` obsahuje spoločné spustenie, dotazovanie, časový limit a ukončenie s výstupom do súboru a používajú ho oba CSV importy aj načítanie PDF. Panel AI návrhov počas čítania zakáže editor poznámok, pred nahradením poznámok sa opýta a len vyplní editor; odosiela až Generovať. Schéma zostáva 10.

## v0.32.0 — pomocník v aplikácii

`help_content.py` (bez Tk, bez siete) načítava a overuje `i18n/help-<kód>.json`, priraďuje stránkam témy (`PAGE_TOPICS`, vrátane Question Bank) a hľadá všetky slová bez ohľadu na veľkosť písmen a diakritiku. `help_page.py` vykresľuje tlačidlá tém a článok; `Dashboard.navigate('Help')` ho vytvorí pri prvom použití (štart má v CI rozpočet) a odovzdá predchádzajúcu stránku ako kontext. Bočný panel má Nastavenia a tlačidlo Pomocníka len s ikonou v jednom riadku, pretože pri 1024 × 700 nemá voľnú výšku; v zbalenom stave je Pomocník pod Nastaveniami. F1, Aqua `<Command-question>` a `::tk::mac::ShowHelp` volajú `open_help`. `DashboardScrollFrame.native_pixels` prevádza logické veľkosti pre `minsize` mriežky, ktoré CTk neškáluje. Pomocník nečíta databázu a nič nezapisuje. [Návod](IN_APP_HELP.md). Schéma zostáva 10.

## v0.31.2

Opravy z revízie 27. novembra (S27, [záznam](REVIEW_FINDINGS.md)). `Store.complete_practice`/`discard_practice` prijímajú `expected_answers` a pod `BEGIN IMMEDIATE` vyvolajú `PracticeChangedError`, keď iné okno zmenilo potvrdené odpovede; stavy zmazania predmetu a balíčka končia odtlačkom podriadených záznamov. AI generovanie odmietne cieľ, ktorý panel neukázal, a prežije zlyhanie spustenia pracovného vlákna; uloženie kartičky opakuje len načítanie balíčka. Server MCP vracia celé otázky a kartičky, prijíma `question_id` a vracia `version` s kľúčom pre každý proces. Parser poznámok vyžaduje `correct_answer` + `wrong_answers`. Schéma zostáva 10.

## v0.31.1

`main_thread_gc.py` sa inštaluje ako prvý v `Dashboard.__init__`: automatický garbage collector je vypnutý a prahy generácií CPythonu spúšťa časovač Tk každých 200 ms, takže objekty Tk sa nikdy neuvoľňujú v pracovných vláknach Tutora, vysvetlení ani AI generovania (to predtým zdržalo požiadavky asi o 4 s a na macOS hrozí pád Tk). `Dashboard.destroy` vykoná ešte jedno upratovanie a automatické upratovanie obnoví, len keď je to bezpečné. `tools/make_mcp_acceptance_db.py` vytvorí dočasné ukážkové dáta na akceptáciu MCP s hostiteľom. Schéma zostáva 10.

## v0.31.0 — server MCP len na čítanie

`mcp_server.py` je samostatný vstupný bod cez stdio (GUI ho nikdy nespúšťa a nikdy neimportuje Tk) postavený na oficiálnom SDK (`MCPServer`, voliteľný `requirements-mcp.txt`). Jeho osem nástrojov obaľuje `study_queries.py` jedna k jednej s anotáciami len na čítanie a striktnými typmi argumentov. Každé volanie otvorí `Store.open_existing(readonly=True)`, vykoná dopyt a vo `finally` zatvorí, takže zdieľaný lease nikdy neprežije volanie; konflikty lease, nesúlad schémy, chýbajúci súbor a chyby SQLite sa stávajú chybami nástroja. `--no-answers` odmieta `include_answers`/`include_backs`. stdout nesie len protokol; diagnostika ide do stderr bez študijného obsahu. Spec PyInstalleru ho nezahŕňa. [Návod](MCP_SERVER.md). Schéma zostáva 10.

## v0.30.1

Na základe vyhodnotenia so skutočným modelom (`tools/evaluate_ai.py`, záznam v `agents/design/ai-note-generation/EVALUATION.md`) pribudli tieto zmeny. Generované otázky teraz vracajú `correct_answer` a tri `wrong_answers` a správnu odpoveď umiestni `note_generation.answer_position`. Poznámky sú označené ako dáta a zadanie sa za nimi opakuje. `note_support` označí návrhy v rovnakom jazyku, ktorých odpoveď sa v poznámkach jasne nenašla; panel ich zobrazí nezačiarknuté s varovaním. Ostatné študijné režimy výslovne uvádzajú jazyk odpovede; prompt Explain answer sa nemení. Schéma zostáva 10.

## v0.30.0

`note_generation.py` zostavuje prompt s poznámkami, JSON schému Ollamy a prevádza odpovede na kanonické importné riadky (bez Tk/SQLite). `ai_generation_panel.py` je panel vlastnený Tk, zdieľaný kartičkami a bankou otázok: explicitné Generovať spustí pracovné vlákno `TutorTask` so štruktúrovaným `format`, teplotou 0,3, limitom odpovede 40 000 znakov a limitom 5 minút. Skontrolovaný výber sa ukladá vo vlákne Tk cez `Store.import_flashcards` / `import_questions`, ktoré pod BEGIN IMMEDIATE znova overujú identitu/názov cieľa a duplicity. Poznámky sa nikdy neukladajú. Zmeny preferencií AI a obnovenie čakajú na nečinný generátor; zatvorenie ruší bez čakania na vlákno. [Návod](AI_NOTE_GENERATION.md). Schéma zostáva 10.

## v0.29.0

`theme.py` preberá paletu značky Charcoal/Lavender/Violet/Cream; tam, kde biely text vyžaduje kontrast 4,5:1, používa sýtejšie levanduľové výplne, a pribudla nová rola `outline`. `build_brand_assets.py` vykresľuje logo s mačkou čítajúcou knihu. `studio_widgets.py` kreslí ikony súhrnných dlaždíc, labku, avatar maskota, scénu bannera a výzdobu bočného panela lokálne pomocou Pillow; bez siete, databázy a externých súborov. Banner na Dashboarde uvádza vybraný alebo aktívny uložený predmet; scéna sa zobrazuje len v širokom rozložení. Karta „Pridať predmet“ otvorí prázdny formulár a nikdy nenahradí rozpracovaný koncept otvoreného predmetu. Metriky zostávajú existujúce skutočné hodnoty. Schéma zostáva 10.

## v0.28.0

Bočný panel používa miestny CTkImage; každé okno uchováva vlastné obrázky ikon Tk. Súbory sa hľadajú voči branding.py aj v zabalenej aplikácii, bez siete a databázových operácií. Balík Windows obsahuje grafiku a ICO. ICNS je pripravený pre budúci balík macOS; spustenie zo zdrojov môže v Docku zachovať ikonu Pythonu. Schéma zostáva 10.

## v0.27.0

Prvá fáza študijného priestoru prináša novú kompozíciu Dashboardu, tmavú navigáciu s miestnymi ikonami, súhrnné dlaždice, živé kruhové hodiny, karty predmetov a mesačný prehľad uložených termínov. Zdieľaný Dark/Light vzhľad platí v celej aplikácii; kompozície ostatných stránok nadviažu neskôr. Používateľ schválil zlúčenie a vydanie tejto fázy. Schéma zostáva 10.

## v0.26.1

Staršie editory balíčka/témy zachovajú návrh a atomicky odmietnu konfliktný zápis. Chyba obnovenia po uložení balíčka opakuje iba čítanie. Zdieľaný prevod časov opravuje splatnosť obnovených kartičiek a Štatistiky, zachová mikrosekundy aj uložené riadky. Podporované verzie sú uvedené v príručke obnovy.

## v0.26.0

Náhľady dokončených otázok ponúkajú Vysvetliť jednoducho, Dať nápovedu a Precvičiť ma vedľa kompatibilného režimu Vysvetliť odpoveď. Nápoveda vynechá uložené údaje o odpovedi; doplňujúce otázky využívajú bežný nebodovaný chat. Súhlas patrí konkrétnemu režimu, príprava aj odoslanie zostávajú výslovné a test skutočného modelu je odložený. Schéma zostáva 10.

## v0.25.0

Dokončené výsledky teraz ponúkajú Vysvetliť túto otázku: miestny náhľad uloženej snímky, upraviteľný návrh v čistom Tutorovi a výslovné Pripojiť/Odoslať. Existujúca práca je zachovaná; platí limit 4 000 znakov, história, Zastaviť a opakovanie uloženia. Schéma zostáva 10.

## v0.24.0 — nastavenia a spoločné dátové panely

Nastavenia zoskupujú študijné predvoľby a rozhranie vedľa seba v širokom okne a pod sebou v kompaktnom; AI má vlastnú kartu cez celú šírku. Správa pre Uložiť/Načítať sa zobrazuje pri ovládaní aj v záhlaví. Zmena veľkosti zachová rovnaké prvky, koncepty a uložené snímky; ukladanie zostáva výslovné a aktívne časovače zachovajú pôvodnú dĺžku. Plán denných záloh, ručná záloha/obnova a oba importy CSV používajú spoločný vzhľad kariet, odsadenie a zalomené správy. Skupiny akcií majú tri stĺpce v širokom rozložení, inak dva. Varovanie obnovy je nad tlačidlom nevratného potvrdenia a Zrušiť. Polia náhľadu/chýb CSV majú viditeľné okraje a vlastné posúvanie. Pravidlá náhľadu, zrušenia, atomického zápisu, oddelených procesov, zatvorenia po obnove a bezpečnostnej kópie sa nemenia.

## AI študovňa

Na širokej obrazovke je konverzácia vedľa ovládania pripojenia a histórie. V menšom okne sú ovládacie prvky nad konverzáciou. Mochi ukáže dokončenie po uložení hotovej odpovede do SQLite. Rýchle akcie vyplnia existujúci editor a otázka sa odosiela tlačidlom Odoslať.

Editor kartičiek v chate kopíruje dokončenú odpoveď z aktuálnej konverzácie a zdieľa miestny editor s ústnou skúškou. Zápis používa existujúcu kontrolu balíčka a transakciu na uloženie kartičky. Pri prechode na inú stránku si rozpracovaná kartička zachová zdrojovú odpoveď.

## v0.23.0 — vzhľad štatistík a AI Tutora

Štatistiky zoskupujú výber obdobia a Obnoviť do záhlavia. Tri súhrnné karty sú vedľa seba v širokom okne, inak pod sebou. Aktivita predmetov a dní zostáva nižšie s čitateľne zalomenými popismi. Zmena veľkosti zachová existujúci prehľad bez dotazu do databázy; chyba obnovenia ponechá predchádzajúcu snímku. Definície, vážená úspešnosť a počty vlastných hodnotení sa nemenia. AI Tutor oddeľuje ovládanie servera/modelu/jazyka a uloženej histórie do kariet, vedľa seba v širokom okne a pod sebou v kompaktnom. Výber modelu má celý riadok. Vlastník konverzácie, prepis, otázka a Odoslať/Zastaviť zdieľajú ohraničenú plochu na čítanie a písanie. Správa o obnove sa opakuje pri tlačidlách opakovania, zahodenia a prerušenia, aby bolo potvrdenie čitateľné po posune stránky. Navigácia a zmena veľkosti zachovajú koncepty, prvky, výber histórie a bežiace úlohy. Pripojenie je výslovné; otvorenie histórie zostáva offline.

## v0.22.0 — vzhľad predmetov a banky otázok

Predmety a banka otázok teraz zoskupujú názvy, počty a akcie v záhlaví a označené hľadanie a filtre na spoločných plochách. Akcie predmetu majú dva riadky; kartičky majú dva stĺpce od 950 logických pixelov stránky, inak jeden. Zmena veľkosti preskladá existujúce kartičky bez dotazu do databázy. Polia odpovedí majú dva stĺpce od 850 logických pixelov panela, inak sú pod sebou; náhľad správnej odpovede je zvýraznený iba v zozname na úpravy. Stránkovanie zostáva po 50 otázkach. Koncepty, pôvodné snímky úprav, filtre, identita tém, kontroly zastaraného stavu a náhľad CSV zachovávajú doterajšie správanie. Vydaná verzia je v0.37.0, schéma 12.

## v0.21.0 — nový vzhľad opakovania kartičiek

Opakovanie kartičiek teraz oddeľuje otázku a odhalenú odpoveď do čítacích plôch. Hlavnou akciou je odhalenie odpovede; potom ju na rovnakom mieste nahradí hodnotenie Again / Hard / Good / Easy, v štyroch stĺpcoch v širokom okne alebo v dvoch v kompaktnom. Dlhý text sa zalamuje a k hodnoteniu sa dá posunúť stránka. Akcie balíčka a prázdne stavy používajú spoločné rozloženie. Zlyhanie zápisu zachová odhalenú odpoveď na opakovanie. Keď sa hodnotenie uloží, ale načítanie ďalšej kartičky zlyhá, staré hodnotenia sa vypnú a Obnoviť kartičku iba znova načíta ďalšiu kartičku; uložené hodnotenie sa neopakuje. Plánovanie, história, rozpísané úpravy a náhľad CSV zostávajú zachované. Vydaná verzia je v0.37.0, schéma 12.

**Vydaná verzia: v0.37.0 · schéma 12.** História testov a testy v kontajneri sú implementované.

v0.17.0 pridáva obnovu sústredenia po páde so schémou **10**. Pred otvorením pôvodných dát vytvor zálohu: migrácia je transakčná, ale v0.16.0 databázu schémy 10 neotvorí. [Obnova sústredenia po páde](FOCUS_RECOVERY.md).

Výber jazyka rozhrania je dostupný vo v0.13.0: angličtina, čeština, slovenčina a ruština. Ukladá sa osobitne od jazyka AI a použije sa po reštarte. Aktuálna schéma je 12.

## Technológie a súbory

Python, CustomTkinter 5.2.2, Pillow a štandardná SQLite. Jeden proces a hlavné vlákno Tk; s voliteľným klientom Ollama vo vedľajšom vlákne. Vstup je `python soskuska/app.py`; inštalovateľný balík zatiaľ nie je.

| Súbor | Zodpovednosť |
| --- | --- |
| `soskuska/app.py` | Dashboard, navigácia obrazoviek, metriky, časovač, výber databázy a CLI |
| `soskuska/subjects.py` | My Subjects, inline formulár, validácia a potvrdenie vymazania |
| `soskuska/storage.py` | Verzia schémy, migrácie, CRUD predmetov, úlohy, relácie a prehľady |
| `soskuska/scrolling.py` | Kompatibilita kolieska a trackpadu Tk 9 |
| `tests/test_storage.py`, `tests/test_subjects.py` | Úložisko, kompatibilita pôvodnej databázy, migrácie a pravidlá predmetov |
| `soskuska/check_dashboard.py` | Natívna integračná kontrola s dočasnými údajmi |
| `soskuska/statistics_page.py` / `soskuska/study_statistics.py` | Obrazovka Statistics a konzistentné agregácie uloženej histórie |
| `soskuska/tutor_page.py`, `soskuska/tutor.py`, `soskuska/ollama_client.py` | Místní historie chatu, fronta úloh a voliteľný klient Ollama |
| `soskuska-local/index.html` | Historický vizuálny návrh; nie je súčasťou behu aplikácie |

## Tok údajov

```mermaid
flowchart LR
    User[Používateľ] --> Dashboard[Dashboard / app.py]
    User --> Subjects[SubjectPage / subjects.py]
    Subjects --> Store[Store / storage.py]
    User --> Questions[QuestionBankPage / question_bank.py]
    Questions --> Validation[content.py]
    Questions --> Store
    User --> Practice[PracticePage / practice_page.py]
    Practice --> Rules[practice.py]
    Practice --> Store
    User --> Flashcards[FlashcardPage / flashcard_page.py]
    Flashcards --> Repetition[repetition.py]
    Flashcards --> Store
    User --> Statistics[StatisticsPage / statistics_page.py]
    Statistics --> Store
    Store --> Report[study_statistics.py]
    User --> Tutor[TutorPage / tutor_page.py]
    Tutor --> Jobs[tutor.py / background task]
    Jobs --> Ollama[ollama_client.py / HTTP]
    Jobs --> Queue[queue / Tk after]
    Queue --> Tutor
    Dashboard --> Store
    Store --> DB[(SQLite)]
    Clock[time.monotonic] --> Dashboard
```

Obrazovky volajú `Store` priamo. Samostatná servisná/doménová vrstva a spoločný modul motívu zostávajú plánované. `SubjectPage` využíva existujúce pomocné metódy aplikácie pre štýl.

## Schéma a migrácie

`PRAGMA user_version` teraz označuje verziu **11**. Otvorenie pôvodnej databázy verzie 0 vytvorí/rozpozná pôvodné tabuľky a v jednej transakcii doplní predmety a väzby. Databáza s novšou verziou sa odmietne otvoriť namiesto pokusu o downgrade. Cudzie kľúče sú zapnuté pre každé pripojenie.

Schéma 11 pridáva kontrolovaný príznak `preferences.mochi_animations`. Predvolene je zapnutý a používa existujúce ukladanie nastavení s kontrolou revízie. Pri obnove zálohy schémy 10 sa overí jej pôvodná štruktúra a nové pole sa doplní v pracovnej kópii.

Schéma 12 pridáva voliteľný odkaz `decks.topic_id`. Po migrácii sú existujúce balíčky bez témy. Odstránenie témy zruší priradenie a zachová balíček aj jeho kartičky.

```sql
CREATE TABLE tasks (
    day TEXT NOT NULL, name TEXT NOT NULL, done INTEGER NOT NULL,
    PRIMARY KEY (day, name)
);
CREATE TABLE subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL, name_key TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '', exam_date TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE sessions (
    id INTEGER PRIMARY KEY, day TEXT NOT NULL,
    seconds INTEGER NOT NULL CHECK(seconds >= 0),
    subject_id INTEGER REFERENCES subjects(id) ON DELETE SET NULL,
    subject_name TEXT
);
CREATE INDEX sessions_subject ON sessions(subject_id);
CREATE TABLE topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    name TEXT NOT NULL, name_key TEXT NOT NULL,
    UNIQUE(subject_id, name_key)
);
CREATE TABLE questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    topic_id INTEGER REFERENCES topics(id) ON DELETE SET NULL,
    prompt TEXT NOT NULL,
    option_a TEXT NOT NULL, option_b TEXT NOT NULL,
    option_c TEXT NOT NULL, option_d TEXT NOT NULL,
    correct_option INTEGER NOT NULL CHECK(correct_option BETWEEN 0 AND 3),
    difficulty TEXT NOT NULL CHECK(difficulty IN ('Easy','Medium','Hard')),
    explanation TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX questions_subject ON questions(subject_id);
CREATE INDEX questions_topic ON questions(topic_id);
```

Staré úlohy a relácie sa zachovajú. Pôvodné relácie nemajú vymyslený predmet: nové stĺpce sú `NULL`, UI ich označí ako Unassigned session. Pri vymazaní predmetu sa zachová čas aj názov predmetu uložený pri novej relácii; cudzí kľúč sa nastaví na `NULL`. ID predmetu sa znovu nepoužíva.

Názov predmetu má 1–120 znakov; medzery sa zjednotia, jedinečný kľúč používa Unicode NFKC a `casefold()`. Popis má najviac 1 000 znakov. Dátum je voliteľný, musí presne zodpovedať platnému `YYYY-MM-DD`. Minulý dátum možno uložiť, ale nezobrazí sa medzi nadchádzajúcimi skúškami.

## Ukladanie a časovač

| Platforma | Predvolená databáza |
| --- | --- |
| macOS | `~/Library/Application Support/SOSkuska/dashboard.sqlite3` |
| Windows | `%LOCALAPPDATA%\SOSkuska\dashboard.sqlite3`; náhradný základ `~/AppData/Local` |
| Linux | `$XDG_DATA_HOME/SOSkuska/dashboard.sqlite3`; náhradný základ `~/.local/share` |

Ak nová databáza nie je a existuje pôvodná `ExamPrep/dashboard.sqlite3`, použije sa pôvodný súbor bez presunu alebo prepisu. `--data` má prednosť. Údaje sa nešifrujú ani automaticky nesynchronizujú. Zápisy bežia na hlavnom vlákne.

Časovač vyžaduje existujúci predmet. Počas relácie drží jeho ID a kópiu názvu; premenovanie nemení históriu. Má nastaviteľný limit 1–180 minút (predvolene 15), meranie cez `time.monotonic()`, aktualizáciu cez `after(250, tick)`, pauzu a dokončenie. Mazanie aktívneho predmetu UI zablokuje do dokončenia relácie. Finish, dosiahnutie limitu a bežné zatvorenie ukladajú čas. Pri chybe zápisu sa relácia pozastaví a možno skúsiť Finish znovu; okno sa nezatvorí s neuloženou reláciou.

Start Studying najprv vytvorí rozpracovaný záznam. Aplikácia ukladá celé uplynuté sekundy približne každých päť sekúnd a ihneď pri Pause. Zachová pôvodný názov predmetu, cieľ a overený čas; hodnotu monotónnych hodín medzi procesmi neprenáša. Po páde alebo vynútenom ukončení Dashboard ponúkne Recover paused, Discard checkpoint a Refresh (popisky sa prekladajú podľa jazyka rozhrania). Obnova začína pozastavená, zachová pôvodný cieľ aj po zmene Settings a nepočíta čas zatvorenia ako štúdium. Resume pokračuje; Finish uloží čas. Rozpracovaný čas nie je v Statistics. Zahodenie vyžaduje druhé potvrdenie a nepridáva históriu. Navigácia, Escape, Refresh a Recover potvrdenie rušia. Chyba čítania vypne zastarané akcie do úspešného Refresh. [Obnova sústredenia po páde](FOCUS_RECOVERY.md).

## Skutočný Dashboard

Pevné vzorové predmety, percentá, profil, termíny aj základy 24 h 35 min / 45 min boli odstránené. Nová databáza je prázdna. Metriky sú celkový čas, počet uložených relácií, séria študijných dní a počet predmetov. Séria môže končiť dnes alebo včera; staršia prerušená séria ukáže nulu. Cieľ je nastaviteľný (predvolene 60 minút denne); karta ukazuje uložené minúty, pruh má presnosť na sekundy.

Karty ukazujú počet relácií a uložený čas predmetu, nie vymyslený pokrok v učení. Skúšky pochádzajú z uložených termínov, nedávna aktivita z posledných uložených relácií. Neexistujúce údaje majú prázdne stavy. Nastavenia sú implementované; AI Tutor má voliteľný chat; Statistics má vlastnú obrazovku.

## Rozloženie a ovládanie

1440 × 900 / 1024 × 700. **v0.19.0, redizajn, krok 2:** Today’s Study združuje výber predmetu, Start Studying, časovač/obnovu/opakovanie zápisu, denný pokrok a zoznam úloh. Nasledujú predmety a označené hľadanie; súhrn metrík je pod stĺpcami. Hranica viditeľnej plochy je 1100 logických CTk pixelov bez posuvníka: skúšky/posledné sedenia sú vedľa v širokom režime a pod obsahom v kompaktnom; Dashboard má dva/jeden stĺpec predmetov. Sidebar zostáva 230 logických pixelov, zbalený 72. My Subjects teraz používa vlastnú hranicu 950 logických pixelov stránky. Dlhé názvy sa zalamujú; prázdny priestor ponúka vytvorenie prvého predmetu. Medze sa overujú pri počiatočnej mierke 100/150 % vo všetkých štyroch jazykoch; natívne/živé DPI kontroly sú oddelené.

Obrazovky majú nezávislé vyhľadávanie cez `text_search.fold`, ktoré ignoruje veľkosť písmen, šírku znakov aj diakritiku (`cesky` nájde *Český*); jedinečné kľúče názvov ďalej používajú NFKC/casefold. Ctrl+K / Cmd+K zameria hľadanie aktívnej obrazovky; Escape vymaže dotaz. Formuláre pre nový/upravený predmet aj potvrdenie vymazania sú inline. Podpora `TouchpadScroll`, kolieska a staršieho Linux/X11 zostáva v adaptéri využívajúcom súkromné členy CustomTkinteru; pri aktualizácii ho znovu overiť.

## Overenie a zostávajúce obmedzenia

188 testov úložiska prešlo; integračný skript prešiel na macOS s Pythonom 3.12.13 / Tk 9.0 a dočasnou databázou. Overil CRUD cez formulár, Unicode, hľadanie, prázdne stavy, naviazanie časovača, zachovanie histórie, opätovné otvorenie, kompaktný režim a syntetické posúvanie. Nenahrádza ručné vizuálne/hardvérové overenie; Windows/Linux nie sú overené.

Zostávajú úplná obnova po páde, balíky a komplexné logovanie. Základné databázové operácie majú chybové hlásenia, ale úplné spracovanie chýb pri každom čítaní ešte chýba.


Verzia schémy sa číta až po získaní `BEGIN IMMEDIATE`, aby súbežné štarty nepoužili zastaranú hodnotu. Rozloženie My Subjects spracúva skutočné Configure udalosti CustomTkinteru; integračná kontrola overuje dva stĺpce vo veľkom okne a jeden v kompaktnom.

## Banka tém a otázok

`soskuska/question_bank.py` obsahuje obrazovku QuestionBankPage; `soskuska/content.py` čistú validáciu bez Tk. Obrazovka volá Store priamo. Schéma 3 pridáva topics a questions; existujúce tabuľky vo výpise vyššie zostávajú. Migrácia 0/1/2 → 3 prebieha v jednej transakcii a zachová predmety, úlohy aj relácie.

Názov témy je jedinečný v rámci predmetu (1–120 znakov, normalizácia medzier, NFKC/casefold). Otázka má text 1–2000 znakov, presne štyri rôzne odpovede po normalizácii (1–500 znakov), correct_option 0–3, povinnú náročnosť a vysvetlenie do 2000 znakov. Väzba na tému je voliteľná; API a SQL triggery pri zápise otázky odmietajú tému iného predmetu. Indexy pokrývajú subject_id a topic_id otázok. Témy ani otázky nemožno cez UI presúvať medzi predmetmi.

V My Subjects zvoľ pri predmete **Questions**. Pridaj tému cez New topic a otázku cez New question. Každá otázka má štyri rôzne povinné odpovede A–D, práve jednu správnu odpoveď, náročnosť Easy/Medium/Hard a voliteľné vysvetlenie. Téma je voliteľná. Formulár zachová rozpísaný obsah pri chybe validácie alebo zápisu.

Témy možno premenovať a vymazať; vyber tému vo filtri a použi Rename selected topic alebo Delete selected topic. Otázky možno upravovať a mazať. Hľadanie v texte otázky sa kombinuje s filtrom témy a náročnosti. Počty na kartách predmetov vychádzajú z uloženého obsahu. Vymazanie témy ponechá jej otázky v No topic. Vymazanie predmetu po výslovnom upozornení odstráni jeho témy a otázky, ale zachová čas aj históriu štúdia.

Ide o editor obsahu: správna odpoveď je viditeľná. Precvičovanie a hodnotenie nájdeš v Practice Tests. Import otázok z CSV je dostupný; obrázky zatiaľ nie sú implementované.

## Opravy po kontrole hlavnej vetvy

Zatvorenie okna aj príkaz Quit v ponuke macOS používajú rovnaké uloženie relácie. Ak uloženie zlyhá, aplikácia zostane otvorená so zachovaným pozastaveným časom; po odstránení problému možno skúsiť Finish alebo Quit znovu.

Opustenie obrazovky My Subjects zruší rozpracované potvrdenie vymazania predmetu. Pred vymazaním sa v jednej transakcii porovná aktuálny názov a počty tém/otázok s posledným zobrazeným upozornením. Ak sa zmenili, aplikácia najprv zobrazí aktualizované upozornenie a vyžiada nové potvrdenie.

Pri zmene dňa sa aktualizuje aj dátum v záhlaví. Chyba čítania pri obnove zoznamu úloh alebo prehľadu nezastaví plánovanie časovača; obnova sa opakuje a nový deň sa potvrdí až po úspechu. Posúvanie v dlhom textovom poli zostáva v tomto poli vrátane jeho okrajov; stránku posunieš nad inou časťou okna. Krátke pole bez vlastného posunu naďalej umožňuje posúvanie stránky.

Ak sa relácia uložila, ale následné načítanie prehľadu zlyhá, aplikácia opakuje iba načítanie aj počas rovnakého dňa; záznam relácie znovu neukladá. Po úspechu obnoví metriky aj výber predmetu a odstráni oznámenie o opakovaní. Ak sa naopak relácia neuložila, pokyn Press Finish zostane viditeľný aj pri chybe či úspešnej obnove denného prehľadu. Gestá trackpadu nad posuvníkom a okrajom dlhého editora sa odovzdajú jeho textovému poľu.

## Practice Tests — precvičovanie (v0.4.0)

`practice_page.py` obsahuje obrazovku a vlastný neblokujúci Tk callback; `practice.py` čistú validáciu a UTC časové pravidlá. Schéma 4 pridáva practice_attempts a practice_items v transakčnej migrácii z verzie 3 aj starších verzií. Rozpracovaný pokus je v databáze najviac jeden (čiastočný unikátny index). Štart, zmeny odpovedí, pozície a dokončenie používajú transakcie; po termíne nemožno odpoveď uložiť. Dokončenie je idempotentné, takže opakovanie po chybe čítania výsledku nepridá druhý výsledok. Chyba zápisu odpovede vráti výber na poslednú uloženú hodnotu.

practice_items ukladá text, všetky štyri možnosti, správnu odpoveď, náročnosť, názov témy a vysvetlenie ako kópie. Odkazy na pôvodný predmet/otázku používajú ON DELETE SET NULL. Vymazanie predmetu ponechá dokončené aj rozpracované pokusy; zahodiť možno iba rozpracovaný pokus a jeho položky sa vymažú kaskádou. Časové údaje sú UTC ISO 8601, v UI sa dokončenie prevádza do miestneho času. Skóre sa počíta zo snímok: každá otázka má rovnakú váhu, bez penalizácie, nevyplnená odpoveď má nulu. Časový limit používa systémové UTC hodiny; ručná zmena času môže zmeniť zostávajúcu dobu. Ctrl+K / Cmd+K a Escape na obrazovke testov nemenia skryté hľadanie inej obrazovky.

```sql
CREATE TABLE practice_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    subject_id INTEGER REFERENCES subjects(id) ON DELETE SET NULL,
                    subject_name TEXT NOT NULL,
                    topic_name TEXT NOT NULL, difficulty TEXT,
                    status TEXT NOT NULL DEFAULT 'in_progress' CHECK(status IN ('in_progress','completed')),
                    question_count INTEGER NOT NULL CHECK(question_count BETWEEN 1 AND 100),
                    current_index INTEGER NOT NULL DEFAULT 0 CHECK(current_index >= 0 AND current_index < question_count),
                    time_limit_minutes INTEGER CHECK(time_limit_minutes BETWEEN 1 AND 180),
                    started_at TEXT NOT NULL, deadline_at TEXT, completed_at TEXT);
CREATE TABLE practice_items (
                    attempt_id INTEGER NOT NULL REFERENCES practice_attempts(id) ON DELETE CASCADE,
                    position INTEGER NOT NULL CHECK(position >= 0),
                    question_id INTEGER REFERENCES questions(id) ON DELETE SET NULL,
                    prompt TEXT NOT NULL, option_a TEXT NOT NULL, option_b TEXT NOT NULL,
                    option_c TEXT NOT NULL, option_d TEXT NOT NULL,
                    correct_option INTEGER NOT NULL CHECK(correct_option BETWEEN 0 AND 3),
                    selected_option INTEGER CHECK(selected_option BETWEEN 0 AND 3),
                    explanation TEXT NOT NULL, difficulty TEXT NOT NULL, topic_name TEXT,
                    PRIMARY KEY(attempt_id, position));
CREATE INDEX practice_items_question ON practice_items(question_id);
CREATE UNIQUE INDEX practice_one_active
                    ON practice_attempts(status) WHERE status='in_progress';
```

## Priebežná integrácia (CI)

GitHub Actions kontroluje pull requesty do main, nové commity na main a ručné spustenie. Workflow `.github/workflows/ci.yml` inštaluje závislosti, overuje ich kompatibilitu, syntax Pythonu a všetky jednotkové testy s Pythonom 3.12 na Ubuntu, Windows a macOS. Samostatná úloha spúšťa štrnásť natívnych kontrolných skriptov na Ubuntu pod virtuálnym displejom Xvfb; každý proces má limit 60 sekúnd. Celá úloha má limit 10 minút. Novší beh rovnakej vetvy zruší predchádzajúci. Token má iba čítanie obsahu; workflow nič nenasadzuje ani nevydáva.

Výsledky a logy sú v [Actions](https://github.com/turcinv/SOSkuska/actions/workflows/ci.yml) a v kontrolách PR. Otvor červený stav a prečítaj prvý neúspešný krok. Po oprave pushni do rovnakej vetvy a kontroly sa spustia znovu. Ručné spustenie Run workflow je dostupné po zlúčení workflow do predvolenej vetvy. Branch protection týmto nie je zapnutá.

Automatické testy nie sú ručným overením Windows/macOS/Linux ani fyzického trackpadu. Linuxový CI beh neoveruje natívnu ponuku Quit v macOS ani Tk 9 gestá; tie treba naďalej kontrolovať na Macu.

## Kartičky a opakovanie (v0.5.0)

`flashcard_page.py` obsahuje obrazovku, `repetition.py` čistú validáciu a pravidlá. Schéma 5 pridáva decks, flashcards a review_events. Termín a interval sú priamo pri kartičke. Zápis hodnotenia, snímky oboch strán a ďalšieho termínu je jedna transakcia; kontrola revízie aj splatnosti prebieha pod zápisovým zámkom. Opakované hodnotenie rovnakej revízie nevytvorí ďalší záznam. Odkazy z histórie majú ON DELETE SET NULL, kópie obsahu zostávajú. Balíčky majú k predmetu ON DELETE SET NULL, kartičky k balíčku ON DELETE CASCADE. Migrácia z verzie 4 a starších zachová existujúce údaje a výsledky testov.

[Podrobný návod a pravidlá](FLASHCARDS.md).

```sql
CREATE TABLE decks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    subject_id INTEGER REFERENCES subjects(id) ON DELETE SET NULL,
                    subject_name TEXT NOT NULL, name TEXT NOT NULL,
                    name_key TEXT NOT NULL UNIQUE, description TEXT NOT NULL DEFAULT '');
CREATE TABLE flashcards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    deck_id INTEGER NOT NULL REFERENCES decks(id) ON DELETE CASCADE,
                    front TEXT NOT NULL, back TEXT NOT NULL, due_at TEXT NOT NULL,
                    interval_days INTEGER NOT NULL DEFAULT 0 CHECK(interval_days BETWEEN 0 AND 365),
                    revision INTEGER NOT NULL DEFAULT 0 CHECK(revision >= 0),
                    review_count INTEGER NOT NULL DEFAULT 0 CHECK(review_count >= 0));
CREATE TABLE review_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    card_id INTEGER REFERENCES flashcards(id) ON DELETE SET NULL,
                    deck_id INTEGER REFERENCES decks(id) ON DELETE SET NULL,
                    card_revision INTEGER NOT NULL,
                    deck_name TEXT NOT NULL, subject_name TEXT NOT NULL,
                    front TEXT NOT NULL, back TEXT NOT NULL,
                    rating TEXT NOT NULL CHECK(rating IN ('Again','Hard','Good','Easy')),
                    reviewed_at TEXT NOT NULL, previous_due_at TEXT NOT NULL,
                    due_at TEXT NOT NULL, interval_days INTEGER NOT NULL,
                    UNIQUE(card_id,card_revision));
CREATE INDEX flashcards_due ON flashcards(deck_id,due_at,id);
CREATE INDEX review_events_deck ON review_events(deck_id,id);
```

## Štatistiky (v0.6.0)

StatisticsPage volá Store.statistics(); study_statistics.py číta sessions, dokončené practice_attempts s practice_items a review_events v jednej konzistentnej čítacej transakcii. Nemení schému 5 ani údaje. UI sa obnovuje pri návrate alebo cez Refresh, pri chybe ponechá predchádzajúci report. Väzby Configure majú životnosť svojich widgetov. Ctrl+K / Cmd+K a Escape nemenia hľadanie skrytých obrazoviek.

[Podrobné pravidlá](STATISTICS.md).

## Opravy súbežných zmien (v0.6.2)

Discard test získa zápisový zámok a potom overí termín. Ak medzitým vypršal, pokus aj odpovede sa zachovajú ako dokončený výsledok namiesto zmazania; zlyhanie zápisu ponechá pôvodné údaje na opakovanie. Ak iná inštancia rozpracovaný test odstráni, Finish zastaví opakovanie a obnoví nastavenie. Chyby SQLite možno ďalej opakovať; po chybe načítania nastavenia použi Refresh subjects alebo návrat na obrazovku.

Editor otázok ukladá kópiu pôvodného obsahu. Pri uložení ju porovná s aktuálnou otázkou pod zápisovým zámkom. Novší text, možnosti, správna odpoveď, náročnosť, téma ani vysvetlenie sa neprepíšu starým formulárom. Pri konflikte zostane rozpísaný obsah; pred opätovným otvorením Edit si ho skopíruj a zmeny spoj s aktuálnou verziou. Táto oprava nepridáva migráciu; aktuálna schéma je 12.

Formulár New deck obnoví ponuku predmetov pri návrate, cez Refresh aj pred uložením, bez straty názvu a popisu. Premenovaný predmet zostane vybraný podľa ID. Ak bol vybraný predmet zmazaný, Choose a subject vyžaduje výslovne zvoliť iný; formulár ho sám nenahradí iným existujúcim predmetom.

## AI Tutor s Ollamou (v0.7.0)

tutor_page.py drží lokálny chat a widgety. tutor.py zostavuje obmedzený kontext a spúšťa daemon pracovné vlákno; výsledky odovzdáva cez queue, spracovanú Tk after každých 50 ms. ollama_client.py používa štandardné http.client/ssl, GET /api/tags a streamované POST /api/chat. Pracovné vlákna nevolajú Tk ani SQLite. Ukončenie preruší sieťovú úlohu bez čakania v UI; neúspešné uloženie focus relácie naďalej bráni zatvoreniu. História používa schému 7 bez novej externej závislosti.

[Návod AI Tutor](AI_TUTOR.md).

## Nastavenia

Konverzácie sa ukladajú do miestnej databázy a záloh. Voľby spojenia možno výslovne uložiť v [Settings](SETTINGS.md); bez Save sú dočasné.

[Nastavenia](SETTINGS.md).

Nastavenia sa ukladajú transakčne v schéme 6 s ochranou pred prepísaním zmien iného okna. Migrácia z verzie 5 zachová všetky predchádzajúce tabuľky aj údaje; staršia aplikácia novšiu schému odmietne otvoriť.

`settings_page.py` → `preferences.py` / `Store.preferences()` / `Store.save_preferences()`. `revision` + `BEGIN IMMEDIATE`.

```sql
CREATE TABLE preferences (
                    id INTEGER PRIMARY KEY CHECK(id=1),
                    focus_minutes INTEGER NOT NULL CHECK(focus_minutes BETWEEN 1 AND 180),
                    daily_goal_minutes INTEGER NOT NULL CHECK(daily_goal_minutes BETWEEN 1 AND 1440),
                    ollama_endpoint TEXT NOT NULL, ollama_model TEXT NOT NULL,
                    answer_language TEXT NOT NULL,
                    revision INTEGER NOT NULL DEFAULT 0 CHECK(revision>=0), ui_language TEXT NOT NULL DEFAULT 'English' CHECK(ui_language IN ('English','Czech','Slovak','Russian')), appearance_mode TEXT NOT NULL DEFAULT 'Dark' CHECK(appearance_mode IN ('Light','Dark','System')));
```

## Záloha a obnova

Settings teraz ponúka ručnú miestnu zálohu a overenú obnovu s bezpečnostnou kópiou pred nahradením. Obnova zatvorí aplikáciu; potom ju spusti znovu. Pozri [Záloha a obnova](BACKUP_RESTORE.md).

backup.py a backup_validation.py overujú súkromné samostatné snímky a aplikačné hodnoty; riadky nahrádzajú v jednej transakcii bez prevzatia cudzieho DDL. database_lock.py drží zdieľané zámky Store a výhradný zámok obnovy (flock / Windows LockFileEx). backup_worker.py beží v oddelenom procese; backup_panel.py cez Tk číta dočasný výstupný súbor, takže nehrozí plná rúra ani finalizácia Tk z pracovného vlákna. Pri obnove sa Store zatvorí a periodické callbacky pozastavia. Bezpečnostná kópia vznikne pod zápisovým zámkom; pred commitom sa overia konečné riadky a ID sekvencie.

## Import otázok z CSV

Banka otázok teraz podporuje import UTF-8 CSV do existujúceho predmetu: šablóna s hlavičkou, stránkovaný náhľad, odmietnutie presných duplicít a jedno atomické uloženie. Maximum 2 MiB / 500 záznamov; zoznam ukazuje 50 otázok na stránku. Aktuálna schéma je 12. [Import otázok z CSV](QUESTION_CSV_IMPORT.md).

csv_import.py overuje ohraničené normalizované záznamy; csv_import_worker.py izoluje parsovanie, kontrolu iba na čítanie, uloženie a šablónu s výstupom do súboru. Store.open_existing používa mode=ro/rw bez vytvárania či migrácie. Store.import_questions znovu overí dávku pod BEGIN IMMEDIATE a uloží témy/otázky jednou transakciou. Úspešná dávka sa zneplatní pred čítaním prehľadov; opakovaná obnova nič neimportuje. Stránkovanie filtruje celý zoznam a potom vykreslí 50 kariet.

## Import kartičiek z CSV

Flashcards teraz podporuje import UTF-8 CSV do existujúceho balíčka: šablónu s hlavičkou, stránkovaný náhľad, odmietnutie presných duplicít a jedno atomické uloženie. Maximum 2 MiB / 500 záznamov. Nové kartičky sú ihneď splatné; pôvodné termíny a história hodnotení zostávajú zachované. Aktuálna schéma je 12. [Import kartičiek z CSV](FLASHCARD_CSV_IMPORT.md).

`flashcard_csv_import.py` validuje ohraničené záznamy front/back; `flashcard_csv_import_worker.py` izoluje čítanie, kontrolu iba na čítanie a uloženie. `CsvImportPanel` zdieľa životný cyklus a publikovanie šablón s importom otázok. `Store.import_flashcards` pod BEGIN IMMEDIATE znovu overí zobrazený názov balíčka a duplicity v celom balíčku a vloží všetky kartičky naraz s aktuálnym UTC termínom. Pôvodné termíny a hodnotenia nemení.

## Uložené konverzácie AI Tutor

AI Tutor teraz ukladá konverzácie lokálne vrátane pôvodného servera/modelu a stavu odpovede. Históriu možno otvoriť bez siete, výslovne sa pripojiť na pokračovanie alebo vybranú konverzáciu po potvrdení zmazať. Vydané vo v0.12.0 so schémou 7, ktorá transakčne migruje pôvodné študijné údaje. [Uložené konverzácie AI Tutor](TUTOR_HISTORY.md).

## Jazyk rozhrania

Výber jazyka rozhrania je dostupný vo v0.13.0: angličtina, čeština, slovenčina a ruština. Ukladá sa osobitne od jazyka AI a použije sa po reštarte. Aktuálna schéma je 12. [Jazyk rozhrania](UI_LANGUAGES.md).

## História testov

História testov teraz ponúka všetky dokončené pokusy po 20 na stránku, filter uloženého názvu predmetu a miestnych dátumov vrátane oboch hraníc a otvorenie uloženého rozboru odpovedí. Koncepty filtrov a použitá stránka prežijú navigáciu; chyba čítania zachová predchádzajúce výsledky. Schéma zostáva 8. [História testov](PRACTICE_HISTORY.md).

## Prenosná verzia Windows a preberacia kontrola

v0.15.0 pridáva nepodpísaný prenosný ZIP pre Windows x64, zostavený a overený piatou úlohou CI. Pribalený pomocný program zachová oddelené CSV/zálohovacie procesy; cieľový počítač nepotrebuje Python. Automatické hostované kontroly a ručný zoznam pre čistý počítač sú oddelené; ručná preberacia kontrola zatiaľ nie je dokončená. Vydaná verzia je v0.37.0, schéma 12. [Prenosná verzia Windows a preberacia kontrola](WINDOWS_PORTABLE.md) · [Kontrolný zoznam](WINDOWS_ACCEPTANCE.md).

## Nastavenie vzhľadu

v0.16.0 pridáva uložené Light/Dark/System, použité po Save bez obnovy obrazoviek a straty aktívnej práce. System sleduje Windows/macOS, na Linuxe používa Light. Aktuálna schéma je 12. Používateľ 22. novembra 2026 potvrdil dokončenie testovania základu a schválil zlúčenie PR #32. [Nastavenie vzhľadu](APPEARANCE.md).

## Obnova sústredenia po páde

v0.17.0 pridáva obnovu sústredenia po páde so schémou **10**. Pred otvorením pôvodných dát vytvor zálohu: migrácia je transakčná, ale v0.16.0 databázu schémy 10 neotvorí. [Obnova sústredenia po páde](FOCUS_RECOVERY.md).

`focus_runs`: `id`, `subject_id`, `subject_name`, `target_seconds`, `elapsed_seconds`, `status` (pending/completed/discarded), `revision`, `started_at`, `updated_at`, `completed_at`, `session_id`. Dokončenie vloží študijnú reláciu a označí kontrolný bod v jednej transakcii; opakovanie nevytvorí druhú reláciu. Nula sekúnd nepridá štatistiku. Čas patrí miestnemu dňu dokončenia, aj po obnove; cez polnoc sa nedelí. Premenovanie/vymazanie predmetu zachová pôvodný historický názov; vymazanie odstráni len živý odkaz.

## Plánované miestne zálohy

Plánované miestne zálohy sú dostupné vo **v0.18.0**. Schéma SQLite zostáva **10**. Ručná záloha a obnova fungujú samostatne. [Plánované miestne zálohy](SCHEDULED_BACKUPS.md).

## Opravy po revízii hlavnej vetvy

Opravy vydané vo v0.18.1 cez PR #38 sleduje [záznam revízie Astra](REVIEW_FINDINGS.md). Aktuálna schéma je 12 a vydaná verzia je v0.37.0. Úpravy predmetu porovnajú pôvodný obsah pod zápisovým zámkom; konflikt zachová koncept. Pred opätovným otvorením úprav na načítanie najnovšej verzie si potrebné zmeny skopíruj. Vymazanie otázky/témy porovná zobrazený obsah a po zmene vyžaduje nové potvrdenie. Návrat k rovnakému predmetu zachová editor otázky/témy, filtre aj pôvodnú identitu, tiež pri opakovaní čítania; vymazaná vybraná téma zostane nedostupná, kým výslovne nevyberieš inú tému alebo možnosť Bez témy. Iný predmet editor stále resetuje. Novšie potvrdenie úspešnej dennej zálohy odstráni staré oznámenie chyby bez ďalšieho zápisu zálohy.

## v0.20.0 — redizajn testov, krok 3

Bežiaci test združuje priebeh/čas v záhlaví a ukazuje počet uložených odpovedí lištou. Riadky A–D cez celú šírku zvýraznia uložený výber, nie správnosť; kliknutie na pozadie/text používa pôvodné ukladanie. Previous/Next/Clear a Finish zdieľajú pätu. Nastavenia sú v spoločnej karte, výsledky/história majú zjednotené plochy. Chyba zápisu vráti výber/vzhľad; skryté odpovede pri nastaveniach či inej stránke nezapisujú. Dlhý obsah sa zalamuje a posúva. Skóre, termíny, potvrdenia, pokračovanie, filtre a snímky zostávajú; aktuálna schéma je 12.


## Vysvetlenia otázok · v0.25.0

Dokončené výsledky Practice vrátane histórie ponúkajú **Vysvetliť túto otázku**. Otvorte miestny náhľad a zvoľte **Pripraviť v Tutorovi**. Použije sa uložená snímka otázky, štyri možnosti, vaša odpoveď alebo Unanswered, uložený kľúč a vysvetlenie, aj po odstránení pôvodného obsahu. Náhľad ani príprava nič nepripájajú ani neposielajú. V Tutorovi skontrolujte server, model a jazyk, podľa potreby výslovne použite Connect a potom Send. Upraviteľný návrh využíva bežnú miestnu históriu, Stop a opakovanie uloženia.

Tutor musí byť nečinný, v čistom New chat s prázdnou otázkou a bez čakajúceho potvrdenia či neuloženej odpovede. Existujúca práca zostáva zachovaná; dokončite ju alebo výslovne potvrďte New chat a zopakujte akciu. Celý dotaz nad 4 000 znakov je odmietnutý s uvedením dĺžky, bez skracovania. Kľúč aj AI sa môžu mýliť; skóre ani zdrojové dáta sa nemenia. Automatic požaduje jazyk dodanej otázky; výslovná voľba jazyka má prednosť. Pokyny dotazu sú anglicky, obsah používateľa sa nemení. Táto funkcia nevyžadovala migráciu databázy.

Implementácia: `question_explanation.py` zostavuje ohraničený dotaz zo snímky, `practice_page.py` riadi náhľad a kontrolu aktuálneho výsledku, `tutor_page.py` chráni vloženie návrhu. Send uloží otázku pred HTTP. Automatické testy používajú dočasné dáta a miestny FakeOllama; kvalita modelu a natívne overenie platformy/DPI zostávajú ručné.


## Študijné režimy AI · v0.26.0

V dokončenom výsledku otvorte **Vysvetliť túto otázku** a pred **Pripraviť v Tutorovi** vyberte **Študijný režim**. **Vysvetliť odpoveď** zachová doterajšie vysvetlenie; **Vysvetliť jednoducho** požaduje krátke kroky pre začiatočníka a príklad; **Dať nápovedu** požaduje jednu pojmovú nápovedu a z otázky pre AI vynechá vašu odpoveď, uložený kľúč aj vysvetlenie; **Precvičiť ma** kladie jednu novú doplňujúcu otázku a pred spätnou väzbou čaká na odpoveď. Ide o neformálne precvičovanie bez zápisu bodovaného testu alebo zmeny zdrojov.

Zmena režimu obnoví presný miestny náhľad a zneplatní jeho predchádzajúcu akciu prípravy. Pripojenie, odoslanie a vytvorenie konverzácie vyžadujú existujúce výslovné ovládanie. Odoslaná otázka sa ukladá do bežnej miestnej histórie; platí doterajší jazyk, limit 4 000 znakov, ochrana čistého chatu, Zastaviť a opakovanie uloženia. Nápoveda stále obsahuje štyri možnosti: model môže odpoveď odvodiť či prezradiť a už zobrazené výsledky zostávajú viditeľné. Kvalita a dodržanie režimu vyžadujú neskorší test skutočného modelu, ktorý používateľ výslovne odložil. Automatické testy používajú miestny FakeOllama. Vydaná verzia je v0.37.0, schéma 12.


## Opravy po revízii Astra · v0.26.1

Editory balíčka a témy teraz porovnávajú pôvodnú upravovanú snímku pod zápisovým zámkom. Konflikt zachová návrh a zobrazí upozornenie; pred opätovným otvorením úpravy balíčka alebo premenovania témy skopírujte potrebné zmeny. Varovanie balíčka je aj pri Uložiť. Po potvrdenom uložení balíčka zmení chyba načítania tlačidlo na Obnoviť balíček a opakuje iba čítanie, nie zápis.

Počty, zoradené fronty, hodnotenie a kontroly opakovania kartičiek porovnávajú skutočné časové okamihy vrátane obnovených posunov a mikrosekúnd. Štatistiky a história zdieľajú prevod povolených časov ISO na miestny deň vrátane posunov so sekundami. Uložené časy sa neprepisujú. Presné celočíselné kľúče UTC pokrývajú celý prijatý rozsah; ak systém nezvládne miestny prevod krajného dátumu, použije sa deň UTC obmedzený na podporovaný kalendár. Podporované verzie sú uvedené v príručke obnovy. Vydaná verzia je v0.37.0, schéma 12. Test skutočného modelu zostáva odložený.


## Nový študijný priestor · v0.27.0

Nová kompozícia Dashboardu nahrádza predchádzajúce postupné úpravy: štyri súhrnné dlaždice, výrazná časť sústredenia so živými kruhovými hodinami, karty predmetov s monogramami a mesačný prehľad uložených termínov. Bočný panel používa miestne kreslené ikony a vlastné tmavé farby; zdieľané plochy a párový Dark/Light vzhľad sa menia v celej aplikácii. Táto fáza zavádza Dashboard a spoločný rámec; ostatné stránky nadviažu po vizuálnej spätnej väzbe. [Ukážky a rozsah](../agents/design/study-studio-dashboard/README.md).

Hodiny ukazujú skutočný zostávajúci čas a pôvodný cieľ aktívneho sedenia. Kalendár používa úplnú snímku predmetov; najbližšie skúšky zachovajú presné dátumy a limit piatich položiek. Klávesové hľadanie, chyba uloženia a obnova sústredenia posunú ovládanie do viditeľnej časti kompaktného okna; čakajúci posun zruší navigácia či hľadanie. Zmena rozloženia nečíta dáta. Aktuálna schéma je 12, vydaná verzia v0.37.0. Kontajnerové a simulované mierky neoverujú natívnu platformu; test skutočného modelu zostáva odložený.
