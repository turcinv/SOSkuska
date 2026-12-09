# Nálezy revízie hlavnej vetvy Astra 6.2

[English](../REVIEW_FINDINGS.md) · [Čeština](../cs/REVIEW_FINDINGS.md) · [Slovenčina](REVIEW_FINDINGS.md) · [Русский](../ru/REVIEW_FINDINGS.md)

Záznam revízie Astra 6.2 s nízkym úsilím pre v0.18.0, commit `252acc588700e46f0df5f76c9a31879104924fa2`. Súbor zostane záznamom riešenia; stav meň až po overení opravy. Vetva: `fix/main-review-findings`. Záznam nepovoľuje zlúčenie ani vydanie.

| ID | Priorita | Stav | Nález | Požadované správanie |
| --- | --- | --- | --- | --- |
| A62-01 | P2 | Vydané vo v0.18.1 | Starší formulár predmetu prepíše popis alebo termín zmenený v inom okne. | Porovnať pôvodný obsah pod zápisovým zámkom a zachovať odmietnutý koncept. |
| A62-02 | P2 | Vydané vo v0.18.1 | Staré potvrdenie vymazania odstráni otázku zmenenú v inom okne; témy používajú rovnaký postup. | Atomicky porovnať zobrazený obsah; zmena vyžaduje nové potvrdenie. |
| A62-03 | P2 | Vydané vo v0.18.1 | Návrat do banky otázok rovnakého predmetu stratí rozpísanú otázku. | Zachovať editor, pôvodnú identitu a koncept pri návrate k rovnakému predmetu. |
| A62-04 | P3 | Vydané vo v0.18.1 | Oznámenie zlyhania zálohy zostáva po úspechu dnešnej zálohy v inom okne. | Načítať novšie potvrdenie úspechu a odstrániť len prekonané oznámenie chyby. |

## Riešenie a overenie

Všetky štyri nálezy boli opravené vo vetve `fix/main-review-findings`, zlúčené cez [PR #38](https://github.com/turcinv/SOSkuska/pull/38) a vydané vo [v0.18.1](https://github.com/turcinv/SOSkuska/releases/tag/v0.18.1). Súbor zostáva záznamom riešenia a overenia.

Miestny Docker/Xvfb: prešlo **306 testov** (dve platformové preskočenia) a **18 GUI skriptov**. Nezávislá revízia Sol so stredným úsilím nenašla ďalšie blokujúce problémy. Ručná kontrola hardvéru zostáva samostatná.

- A62-01: `test_subject_draft_does_not_overwrite_concurrent_description_or_exam`; `check_state_fixes.py`.
- A62-02: `test_question_deletion_requires_reconfirmation_after_changed_answers`, `test_topic_rename_invalidates_delete_warning_without_removing_questions`, `test_disappearing_record_clears_old_confirmation_and_does_not_retry_delete`; `check_state_fixes.py`.
- A62-03: `check_state_fixes.py` — nové/upravené koncepty, opakovanie prvého čítania, premenovanie/vymazanie/obnovenie témy, výslovné zrušenie a zmena predmetu.
- A62-04: `test_real_external_worker_success_reconciles_failed_window`, `test_older_or_invalid_receipt_does_not_clear_unresolved_failure`; `check_scheduled_backups.py`.

[Jednotkové testy](../../tests/test_review_findings.py) · [Kontroly stavov GUI](../../soskuska/check_state_fixes.py) · [Kontroly GUI záloh](../../soskuska/check_scheduled_backups.py).


## Úplná revízia main · 26. novembra 2026 · Astra 6.2 medium

`main` · v0.26.0 · `db38e08802058480bbed250c16eeffc23bad143b`

| ID | Priorita | Stav | Nález | Reprodukcia / miesto | Požadované správanie |
| --- | --- | --- | --- | --- | --- |
| A62-05 | P2 | Vydané vo v0.26.1 | Starší editor balíčka pri uložení názvu vráti pôvodný popis, hoci iné okno uložilo nový. | `flashcard_page.py:291`, `storage.py:713`. Otvoriť úpravu balíčka, inde uložiť nový popis, v pôvodnom formulári zmeniť iba názov a uložiť: oba zápisy uspejú a nový popis sa stratí. | Pod zápisovým zámkom porovnať pôvodnú upravovanú snímku a zachovať odmietnutý návrh. |
| A62-06 | P2 | Vydané vo v0.26.1 | Starší formulár premenovania témy prepíše novší názov z iného okna. | `question_bank.py:284`, `storage.py:402`. Otvoriť premenovanie, inde tému premenovať a potom uložiť pôvodný formulár: bez upozornenia prepíše aktuálny názov. | Atomicky porovnať pôvodnú identitu a názov témy; zachovať odmietnutý návrh. |
| A62-07 | P3 | Vydané vo v0.26.1 | Obnovená kartička s prijatým časom mimo UTC môže chýbať vo fronte a odmietať hodnotenie, hoci už je splatná. | `storage.py:687,811,823`, `flashcard_page.py:388`. Čas pred piatimi minútami uložiť s `+10:00`, zálohovať, overiť, obnoviť a otvoriť: front je prázdny a hodnotenie tvrdí, že kartička ešte nie je splatná. | Vo všetkých počtoch, frontoch a kontrolách porovnávať skutočné časové okamihy. |
| A62-08 | P3 | Vydané vo v0.26.1 | Štatistiky vynechajú obnovený dokončený test s prijatým posunom UTC obsahujúcim sekundy. | `study_statistics.py:42,45`, `backup_validation.py:28`. Po obnove času s `+03:00:07` história počíta 1 a Štatistiky za celé obdobie 0; SQLite vracia NULL. | Zjednotiť čítanie časov štatistík s povoleným formátom záloh a histórie pre testy aj opakovania. |
| A62-09 | P3 | Vydané vo v0.26.1 | Návody histórie Tutora a jazykov stále uvádzajú obnovu schémy 9. | `docs/TUTOR_HISTORY.md:31`, `docs/UI_LANGUAGES.md:13` a preklady; `backup.py:102` vyžaduje schému 10. | Opraviť aktuálne požiadavky obnovy v štyroch jazykoch; zachovať historický popis migrácií. |

CI presného commitu prešlo všetkými piatimi úlohami: 322 jednotkových testov na každej platforme a všetkých 23 kontrol rozhrania v Linuxe. Cielené kontroly na dočasných dátach reprodukovali oba formuláre skutočnými tlačidlami Uložiť v Docker/Xvfb a oba časové prípady cez overenie zálohy, obnovu a opätovné otvorenie; hlavný agent ich nezávisle zopakoval. Časové nálezy vyžadujú povolené formáty odlišné od bežného zápisu UTC aplikácie. Širšia revízia pokryla beh, úložisko/migrácie, štúdium, Tutor/režimy, predvoľby, prenosy, CI/balenie Windows a dokumentáciu. Ide o nálezy, nie opravy; aplikačný kód sa nezmenil. Test skutočného modelu zostáva odložený a ručná akceptácia hardvéru/platformy neprebehla.


## Riešenie na opravnej vetve

A62-05 a A62-06 porovnávajú pôvodné upravované snímky pod BEGIN IMMEDIATE. Konflikt zachová návrh, načítanie je výslovné. Potvrdené uloženie balíčka spotrebuje zápis pred obnovením zobrazenia, zablokuje uložený formulár a ponúkne Obnoviť balíček iba na čítanie, aj po zmene v inom okne. A62-07 používa presné celé mikrosekundy UTC pre počty a poradie a časové okamihy pre hodnotenie/opakovanie. A62-08 zdieľa miestny deň s históriou a zachová všetky čítacie dotazy v jednej transakcii bez prepísania časov alebo zmeny schémy 10. Krajné povolené dátumy zostávajú dostupné a pri nemožnom miestnom prevode majú obmedzený náhradný výpis. A62-09 opravuje aktuálne požiadavky obnovy vo všetkých ôsmich návodoch.

Cielené overenie: osem prípadov v `tests/test_astra026_fixes.py` (aj v troch časových pásmach), existujúce regresné testy Štatistík a `check_astra026_fixes.py` v Docker/Xvfb v štyroch jazykoch pri počiatočnej mierke 100/150 %. Kontroly pokrývajú zachovanie cudzích zmien aj návrhov, výslovné načítanie, chybu obnovenia po zápise, nezmenené obnovené riadky, poradie a posuny so sekundami. Úplné a hostované výsledky sú v opravnom PR. Tento záznam nepovoľuje zlúčenie ani vydanie; skutočný model a ručné testy hardvéru/platformy zostávajú odložené.


## Záznam vydania · v0.26.1

A62-05–A62-09 boli zlúčené cez PR #62 a vydané vo v0.26.1. Nezávislá revízia Sol medium prešla; uspelo 330 jednotkových testov (dve platformové výnimky Linuxu), všetkých 24 kontajnerových kontrol rozhrania a všetkých päť CI úloh opravy. Pôvodný kontrolovaný commit aj dôkazy vyššie zostávajú historické. Skutočný model a ručná akceptácia platforiem zostávajú odložené.

## Revízia repozitára · 27. novembra 2026 · Sol (backend codex)

Revízia `main` len na čítanie na `b1591d7` (v0.31.1) vyžiadaná od inej rodiny modelov. Bežala na backende `codex` v Kiro Crew, ale potvrdenie spustenia uvádzalo `claude-sonnet-5.5`, takže rodina modelu nie je potvrdená. Správa bola odseknutá po zistení 7. Každé zistenie nižšie bolo overené čítaním kódu; vlastné reprodukcie recenzenta s dvoma Store neboli znova spustené. Stav sa mení až po overenej oprave.

| ID | Priorita | Stav | Zistenie | Požadované správanie |
| --- | --- | --- | --- | --- |
| S27-01 | P2 | Vydané vo v0.31.2 | Otvorený panel AI generovania po zmene Nastavení ďalej ukazuje starý server/model; Generovať obnoví popis a odošle poznámky v tom istom kliknutí. | Pri zmene nastavení AI otvorené panely obnoviť; ak sa cieľ líši od zobrazeného, vyžadovať ďalšie kliknutie. |
| S27-02 | P2 | Vydané vo v0.31.2 | Zahodenie (a dokončenie) testu ignoruje odpovede, ktoré iné okno uložilo po otvorení potvrdenia. | Porovnať revíziu odpovedí pod `BEGIN IMMEDIATE`; pri konflikte test ponechať a opýtať sa znova. |
| S27-03 | P2 | Vydané vo v0.31.2 | Potvrdenia zmazania predmetu a balíčka porovnávajú len názvy a počty; nahradenie kartičky počet nezmení a staré potvrdenie zmaže náhradu. | Pri oboch kaskádach potvrdzovať podľa identít/revízií podriadených záznamov (alebo revízie obsahu). |
| S27-04 | P3 | Vydané vo v0.31.2 | Uloženie kartičky sa zapíše pred obnovením balíčka; keď obnovenie zlyhá, Uložiť zostane aktívne a druhé kliknutie kartičku znova upraví a znova vynuluje plán. | Použiť vzor opakovania len čítania po zápise. |
| S27-05 | P3 | Vydané vo v0.31.2 | MCP skracuje možnosti odpovedí na 300 znakov, hoci zadávanie povoľuje 500, takže rôzne možnosti môžu vyzerať rovnako. | Vracať celé možnosti v rámci rozpočtu odpovede; zvážiť vyhľadanie otázky podľa ID. |
| S27-06 | P3 | Vydané vo v0.31.2 | Parser poznámok stále prijíma staršie písmeno odpovede zvolené modelom a potichu skracuje príliš dlhé témy. | Vyžadovať aktuálny tvar; príliš dlhé témy hlásiť ako chyby validácie. |
| S27-07 | P3 | Vydané vo v0.31.2 | Keď sa pracovné vlákno generovania nespustí, panel zostane zaneprázdnený a blokuje zmeny nastavení AI aj obnovu. | Zachytiť zlyhanie spustenia, vyčistiť úlohu a zobraziť chybu. |

### Riešenie · vetva `fix/review-s27`

Všetkých sedem bolo opravených s regresným pokrytím: `tests/test_review_s27.py` (S27-02, S27-03, S27-05), `tests/test_note_generation.py` (S27-06), `tests/test_mcp_server.py` (presné vyhľadanie) a GUI kontroly v `check_note_generation.py` (S27-01, S27-07), `check_flashcards.py` (S27-04) a `check_practice.py` (S27-02 v UI). Vrátenie každej opravy spôsobilo zlyhanie jej testu (11 z 11 mutantov zachytených). Linuxový kontajner: 393 jednotkových testov (dva preskočené kvôli platforme) a všetkých 26 GUI skriptov prešlo.

Opakovaná revízia `8fbaea9` na backende codex: S27-01 a S27-04 až S27-07 overené. Dve nadväzujúce veci boli opravené: keď po konflikte v teste zlyhá opätovné načítanie, stránka nechá ovládanie zamknuté a ukáže chybu načítania namiesto tvrdenia, že sú zobrazené aktuálne odpovede; vyhľadanie podľa ID vracia `version` (s kľúčom pre každý proces servera, takže ju nemožno použiť na skúšanie možných odpovedí), ktorú Quiz me pred hodnotením porovná. Dva návrhy boli zámerne odmietnuté: odpoveď zmenená A → B → A alebo kartička upravená a vrátená späť stále zodpovedá potvrdeniu, pretože potvrdenia porovnávajú obsah, ktorý používateľ videl, nie históriu úprav. Zmaže sa presne to, čo bolo zobrazené, a počítadlo revízií by vyžadovalo zmenu schémy.

## Revízia v0.33 · 2. decembra 2026 · subagenti Opus a Sonnet

Šesť revízorov iba na čítanie (traja Opus, traja Sonnet) prešlo v0.32.0..v0.33.1: úložisko a testy, UI a beh, AI návrhy, PDF a pomocné procesy, dokumentáciu a preklady a účinnosť testov (pokusy s vrátením opráv v samostatnom worktree). Rovnaká rodina modelov ako revízie jednotlivých krokov; revízia iným modelom nebola možná. Každé zistenie bolo pred zapísaním reprodukované alebo dohľadané v kóde. Neopravené: nezmeraná cena dopytu Čo sa dnes učiť a dvojité zalamovanie popisov v hlavičke Tutora.

| ID | Priorita | Stav | Zistenie | Oprava |
| --- | --- | --- | --- | --- |
| R33-01 | P2 | Vydané vo v0.33.1 | Návrh skúšky otvorí banku otázok iného predmetu a zahodí v nej otvorenú otázku, tému alebo AI návrhy. | Odmietnuť, kým má táto banka otvorený formulár alebo návrhy, a povedať to tam. |
| R33-02 | P2 | Vydané vo v0.33.1 | PDF s 32 KB sa v čítačke rozbalilo na 735 MB (2,75 GB pri 128 KB). | Obmedziť rozbalený výstup prúdov v pypdf (8 MB). |
| R33-03 | P2 | Vydané vo v0.33.1 | Čítačka PDF kontroluje limit iba medzi stranami a beží ďalej aj po ukončení aplikácie. | Strážne vlákno vráti po 45 s prečítané strany a skončí, keď rodič nebeží. |
| R33-04 | P2 | Vydané vo v0.33.1 | Kľúč duplicitných návrhov ignoruje diakritiku a symboly, takže sa rôzne otázky zlúčia a jedna sa zahodí. | NFKC + casefold; ignorovať iba medzery, úvodzovky a vetnú interpunkciu. |
| R33-05 | P2 | Vydané vo v0.33.1 | Odpoveď modelu v bloku kódu sa na dlhom rade medzier zasekne na sekundy až hodiny, na vlákne Tk. | Odstrániť ohraničenie bez regulárneho výrazu. |
| R33-06 | P3 | Vydané vo v0.33.1 | „Pýta sa na dve veci“ označí anglický člen „a“, vzťažné vety a slová v úvodzovkách a minie niektoré české, slovenské a ruské tvary a dva otázniky. | Skupiny podľa jazyka, ošetrenie vzťažných zámen a úvodzoviek, ďalšie predložky a opytovacie slová. |
| R33-07 | P3 | Vydané vo v0.33.1 | Vynechané znamienko mínus a časť desatinného čísla prejdú kontrolou čísel; pomlčky, dátumy a časy sa čítajú zle. | Časti ponúkať iba pri zoznamoch a dátumoch; čítať pomlčky a rozsahy; prijať dátum alebo čas, ktorého časti sú uvedené. |
| R33-08 | P3 | Vydané vo v0.33.1 | Skratka skúšky prepíše výsledok alebo chybu čítania textom nastavenia; potvrdené Odoslať pri teste odoslanom inde hlási „Výsledok uložený“. | Písať iba do viditeľného, úspešne načítaného nastavenia; pri potvrdenom Odoslať vyvolať PracticeCompletedError. |
| R33-09 | P3 | Vydané vo v0.33.1 | Okrajové prípady pomocníka PDF: FIFO blokuje, bez textu pred limitom hlási „naskenované“, výstup, ktorý nie je objekt, zasekne dotazovanie, poznámky môžu uzavrieť svoj blok. | Kontrola bežného súboru, vlastná správa, kontrola objektu JSON, ošetrený blok. |
| R33-10 | P3 | Vydané vo v0.33.1 | Preklady: anglické názvy tlačidiel v českých, slovenských a ruských príručkách, tvar po 2–4, zlý názov Prehľadu, nezdokumentovaný 7-dňový limit. | Preložené popisy a neutrálne spojenia s číslami; limit zdokumentovať. |

Regresné testy: `tests/test_v033_review.py` a GUI kontroly v `check_question_bank.py` (pôvodná snímka úprav po Zrušiť) a `check_study_today.py` (skratka skúšky zachová koncept iného predmetu).

## Úplná revízia repozitára · 2. decembra 2026 · subagenti Opus

`main` · v0.33.1 · `4a0957a` · vetva `fix/review-f52`

Deväť revízorov Opus iba na čítanie prešlo každý jednu časť celého repozitára: úložisko a doménové pravidlá; zálohu, obnovu a zámky; importy a pomocné procesy; hlavné okno a životný cyklus; študijné stránky; panely s prácou na pozadí; AI, sieť a MCP; prezentáciu a preklady; CI, balenie a nástroje. Štítky v dokumentácii skontroloval skript oproti `APP_VERSION` a verzii schémy. Všetko rovnaká rodina modelov; revízia iným modelom nebola požadovaná. Východiskový stav pred revíziou: 466 jednotkových testov a všetkých 32 spustení GUI skriptov prešlo v linuxovom kontajneri.

Každý nález P2 nižšie revízor reprodukoval a hlavná relácia ho spustila znova, na jednorazových databázach alebo v linuxovom kontajneri (Tk 8.6). Dva majú obmedzenie: pri F52-08 boli spustené zlyhávajúce čítania po obnove, ale zlyhanie pri štarte, ktoré z nich vyplýva, je iba trasa v kóde (`app.py:138` → `:516`); pri F52-09 bol 30-sekundový limit spustený proti miestnemu serveru, kým predpoklad, že skutočná Ollama neposiela hlavičky pred prvým tokenom, overený nebol. Nálezy P3 boli spustené tam, kde poznámky revízora uvádzajú sondu, inak sa opierajú o cestu v kóde. Nič nebežalo na natívnom macOS, Tk 9 ani Windows a nebol použitý žiadny skutočný model. Žiadny nález nedosiahol P1. Ide o nálezy, nie o opravy: kód aplikácie je v tomto commite bez zmeny a pokusy s vrátením opráv plánované pre túto revíziu ešte neprebehli. Tento záznam neoprávňuje na zlúčenie ani na vydanie.

| ID | Priorita | Stav | Zistenie | Požadované správanie |
| --- | --- | --- | --- | --- |
| F52-01 | P2 | Vydané vo v0.33.2 | Ctrl+K, skratka hľadania, najprv spustí vstavané „zmazať do konca riadka“ v poli alebo textovom poli s fokusom (`app.py:127`); zmazaný text sa nedá vrátiť. | Obslúžiť skratku v poliach skôr než vstavanú väzbu; text zachovať. |
| F52-02 | P2 | Vydané vo v0.33.2 | V Kartičkách zahodí + Nová kartička, Upraviť, Zmazať → Zrušiť, Študovať splatné alebo Upraviť balíček v tom istom balíčku jeho AI návrhy a zastaví bežiace generovanie (`flashcard_page.py:94`). | Zachovať návrhy, kým zostáva otvorený rovnaký balíček, alebo akciu odmietnuť ako skratka na Prehľade. |
| F52-03 | P2 | Vydané vo v0.33.2 | Tlačidlá Všetky balíčky a História hodnotení v záhlaví Kartičiek zničia otvorený formulár kartičky alebo balíčka bez opýtania, hoci Obnoviť odmietne (`flashcard_page.py:67`). | Dať im rovnakú ochranu konceptu, akú má Obnoviť. |
| F52-04 | P2 | Vydané vo v0.33.2 | V Mojich predmetoch Zmazať pri inom predmete skryje otvorený formulár úprav a vymaže jeho snímku; Zrušiť ho neobnoví (`subjects.py:146`). | Začatie mazania nikdy nezavrie otvorený editor, rovnako ako v banke otázok. |
| F52-05 | P2 | Vydané vo v0.33.2 | V banke otázok + Nová téma alebo Premenovať tému skryje rozpísanú otázku; Zrušiť ju nevráti a + Nová otázka ju vyprázdni (`question_bank.py:263`). | Formulár otázky ponechať, alebo ho po zatvorení formulára témy obnoviť. |
| F52-06 | P2 | Vydané vo v0.33.2 | Vytvor svoj prvý predmet na Prehľade vymaže rozpísaný nový predmet (`app.py:922`). | Použiť ochranu z Pridať predmet: nikdy nevolať `show_form` cez otvorený koncept. |
| F52-07 | P2 | Vydané vo v0.33.2 | PDF s 8,5 KB, ktoré opakovane volá jeden form XObject, dostane pomocný proces PDF na 1 GB za 5 sekúnd a nad 4 GB pred zásahom strážcu; každý prúd zostáva pod limitom 8 MB (`pdf_text.py:26`). | Obmedziť počet volaní formulárov a text zostavený na stránku; prečítané zachovať. |
| F52-08 | P2 | Vydané vo v0.33.2 | Validácia zálohy prijme dátum skúšky s medzerou a neobmedzený počet sekúnd relácie. Ručne upravená záloha s jedným z nich sa obnoví a čítania Prehľadu potom zlyhávajú (`backup_validation.py`). | Rozhodnuté 2. decembra: odmietať iba to, čo rozbíja čítanie. Nekanonický dátum skúšky a sekundy relácie nad 10^9 sa odmietnu; názvy a texty s medzerami navyše sa ďalej prijímajú, rovnako ako od revízie obnovy sústredenia. Databáza, ktorá dátum s medzerou už obsahuje zo skoršej obnovy, sa neopravuje. |
| F52-09 | P2 | Vydané vo v0.33.2 | 30-sekundový limit socketu obmedzuje aj čakanie na prvý bajt odpovede, takže 300-sekundový limit návrhov a 180-sekundový limit Tutora sa pred začiatkom prúdu nemôžu uplatniť (`ollama_client.py:93,184`). | Na prvý bajt čakať najviac 120 sekúnd v rámci celkového limitu a potom ponechať limit nečinnosti 30 sekúnd. |
| F52-10 | P2 | Vydané vo v0.33.2 | Názvy tém a predmetov v rozbaľovacích ponukách prechádzajú spätným prekladom: téma „Exam questions“ sa v češtine, slovenčine a ruštine zobrazí ako „Topic: Exam otázek“. Uložená hodnota je správna (`localization_widgets.py:25`). | Zostavovať tieto popisy s výslovnými zástupnými znakmi; používateľské názvy nikdy neposielať do vzorov. |
| F52-11 | P2 | Vydané vo v0.33.2 | Hlásenie o chybnej hlavičke CSV a chyby HTTP z Ollamy sa skladajú spájaním, nezodpovedajú žiadnemu vzoru v katalógu a zostávajú po anglicky (`csv_import.py:84`, `ollama_client.py:213`). | Použiť kľúče so zástupnými znakmi vo všetkých štyroch katalógoch; odstrániť mŕtve kľúče s úlomkami. |
| F52-12 | P3 | Otvorené | Neúspešné čítania neponúknu opakovanie: prechod na Prehľad vyhodí chybu bez nastavenia `refresh_pending`; zoznamy predmetov a otázok sa zničia skôr, než sa načítajú; neúspešné obnovenie po potvrdenom uložení neukáže žiadnu správu (`app.py:722,774`, `subjects.py:133,178`, `question_bank.py:423`). Žiadny zápis sa neopakuje. | Čítať pred zničením; chybu zachytiť, ukázať oznámenie a naplánovať opakovanie čítania. |
| F52-13 | P3 | Otvorené | Otvorenie editora inej otázky pri zlyhanom čítaní potichu nastaví otvorenej otázke Bez témy; uloženie potom tému zahodí (`question_bank.py:307`). | Najprv čítať, potom meniť stav formulára; chybu ohlásiť. |
| F52-14 | P3 | Vydané vo v0.33.2 | Po potvrdenom zmazaní kartičky nechá neúspešné čítanie balíčka potvrdzovací panel s nefunkčným Potvrdiť a bez správy, že kartička bola zmazaná (`flashcard_page.py:446`). | Po potvrdení zmazania potvrdzovací panel nahradiť a povedať to. |
| F52-15 | P3 | Vydané vo v0.33.2 | Po neúspešnom načítaní Štatistík vyvolanom zmenou obdobia ukazuje výber nové obdobie nad starou zostavou (`statistics_page.py:26`). Nespustené. | Vrátiť výber na obdobie zobrazenej zostavy. |
| F52-16 | P3 | Vydané vo v0.33.2 | `create_topic` a `create_question` validujú mimo zápisového zámku: súbežné zmazanie dá „názov témy už existuje“ alebo surový `IntegrityError` (`storage.py:432,488`). | Validovať a vkladať pod `BEGIN IMMEDIATE`. |
| F52-17 | P3 | Vydané vo v0.33.2 | Uložené konverzácie Tutora sa radia podľa surového textu `updated_at`, zostávajúci prípad A62-07/08 (`storage.py:268`). | Radiť podľa `study_utc_key`. |
| F52-18 | P3 | Vydané vo v0.33.2 | Otvorenie databázy s aktuálnou schémou vždy berie zápisový zámok a prepíše súbor; čitateľ držaný päť sekúnd spôsobí, že štart zlyhá s „database is locked“ (`storage.py:122`). | Brať zápisový zámok iba vtedy, keď je potrebná migrácia. |
| F52-19 | P3 | Vydané vo v0.33.2 | Obnovené počítadlá nemajú hornú hranicu: na maxime vyhodí uloženie v Nastaveniach `OverflowError`, revízia alebo počet hodnotení hodnotenej kartičky sa zmení na desatinné číslo a neskoršie zálohy tej databázy sú odmietnuté a sekvencia ID spôsobí zlyhanie ďalšieho vloženia (`backup_validation.py`). | Revízia predvolieb, revízia a počet hodnotení kartičky a uložené sekvencie ID nad 2^62 sa odmietnu. Revízia skopírovaná do histórie hodnotení sa nikdy nezvyšuje a obmedzená nie je. |
| F52-20 | P3 | Otvorené | Záloha alebo obnova, ktorej vyprší čas vnútri SQL príkazu, hlási „interrupted“ namiesto správy o vypršaní času (`backup.py:54`). | Hlásiť správu o vypršaní času. |
| F52-21 | P3 | Otvorené | Na Windows môže cieľ končiaci bodkou alebo medzerou prejsť `protect_path` pri sprievodnom súbore, ktorý ešte neexistuje (`backup.py:34`). Nespustené. | Takéto názvy normalizovať alebo odmietnuť. |
| F52-22 | P3 | Otvorené | Chyby zámku mätú: nezapisovateľný priečinok vyhodí surový `PermissionError`, každá chyba zámku hovorí „zatvorte ostatné okná“, štart hlási iba chyby databázy a hodnôt a MCP server vracia všeobecnú chybu nástroja (`database_lock.py:12,36`, `app.py:1214`, `mcp_server.py:59`). | Na tú správu mapovať iba „obsadené“; ostatné hlásiť tým, čím sú. |
| F52-23 | P3 | Otvorené | Denné zálohy na zväzok bez pevných odkazov zlyhajú každý deň s „skontrolujte priečinok a voľné miesto“; sprievodca plánom požiadavku neuvádza (`backup.py:63`). Nespustené. | Zdokumentovať v štyroch jazykoch, alebo pridať náhradnú cestu bez prepísania. |
| F52-24 | P3 | Otvorené | Na Windows sa môže čítanie plánu bez zámku v paneli zraziť s nahradením potvrdenky pomocným procesom (`automatic_backup.py:80`). Nespustené. | Nahradenie krátko opakovať, alebo čítať pod zámkom plánu. |
| F52-25 | P3 | Otvorené | Jediný riadiaci znak kdekoľvek v CSV odmietne celý súbor bez čísla záznamu (`csv_import.py:66`, `flashcard_csv_import.py:39`). | Nechať kontrolu po záznamoch pomenovať záznam. |
| F52-26 | P3 | Otvorené | `WorkerJob` vyhodí `ValueError` namiesto dokumentovaného `OSError` pri argumente obsahujúcom NUL; názvy NUL obsahovať môžu (`worker_job.py:17`). | Vyhodiť dokumentovanú chybu; odmietnuť riadiace znaky v názvoch. |
| F52-27 | P3 | Otvorené | Panely zálohy a plánu rozbaľujú výstup pomocného procesu bez kontroly tvaru; skalár nechá `busy` nastavené a ukončenie odmietnuté. Dopytovanie CSV panela sa natrvalo zastaví, keď `complete()` vyhodí chybu. Skutočné pomocné procesy taký výstup nevytvárajú (`backup_panel.py:171`, `scheduled_backups.py:117`, `csv_import_panel.py:199`). R33-09 to opravil iba vo `WorkerJob`. | Kontrolovať tvar; dopytovanie vždy znova naplánovať. |
| F52-28 | P3 | Vydané vo v0.33.2 | Pripojiť / obnoviť v Tutorovi neošetrí vlákno, ktoré sa nepodarí spustiť; pripojenie, odoslanie, nastavenia AI aj obnova zostanú blokované (`tutor_page.py:224`). Rovnaká trieda ako S27-07. | Vymazať úlohu a ukázať chybu. |
| F52-29 | P3 | Otvorené | Neúspešné prvé čítanie plánu záloh sa nikdy neopakuje a prvé Načítať znova žiada nahradenie konceptu, ktorý neexistuje (`scheduled_backups.py:48`). | Chýbajúci východiskový stav nepovažovať za rozpracovaný. |
| F52-30 | P3 | Vydané vo v0.33.2 | Zastaviť súbežné s dokončenou požiadavkou na návrhy napriek tomu návrhy ukáže (`ai_generation_panel.py:433`). Nespustené. | Výsledok, ktorý príde po Zastaviť, brať ako zastavený. |
| F52-31 | P3 | Otvorené | `csv_import_panel.py:78` siaha do súkromného plátna CustomTkinter mimo `scrolling.py`. | Použiť adaptér posúvania. |
| F52-32 | P3 | Otvorené | Zatvorenie z inej stránky počas ručnej zálohy neukáže nič; správa ide do skrytého stavu Nastavení (`app.py:1181`). | Ukázať ju v hlavnom oznámení ako vetva plánu. |
| F52-33 | P3 | Vydané vo v0.33.2 | Odpoveď, ktorá končí `done_reason: "length"`, sa uloží ako úplná a použije ako kontext (`ollama_client.py:294`). | Brať ju ako odseknutú odpoveď. |
| F52-34 | P3 | Otvorené | Návrhy neposielajú `num_ctx`; s malým predvoleným kontextom môžu dlhé poznámky vytlačiť pokyny (`note_generation.py:24`). Nespustené. | Poslať veľkosť kontextu, alebo obmedziť poznámky odhadom tokenov. |
| F52-35 | P3 | Otvorené | Kontroly návrhov: rok nasledovaný trojciferným počtom sa číta ako jedno číslo a ruské „а“ sa neberie ako spojka (`note_generation.py:109,208`). R33-06 je pre ruštinu neúplný. | Ponúknuť časti oddelené medzerou; pridať spojku. |
| F52-36 | P3 | Otvorené | MCP: zdroj mení chyby obsadené, chýba a schéma na všeobecnú chybu zdroja, id nad 64 bitov sa stane „internal error“ a Precvičiť ma sa ponúka pod `--no-answers`, hoci odpovede potrebuje (`mcp_server.py:164,180`). | Hlásiť jasné chyby; prompt neponúkať. |
| F52-37 | P3 | Otvorené | Únik z ohradenia poznámok nezachytí plnošírkové, cyrilické ani nulovej šírky podobné znaky uzatváracej značky (`note_generation.py:91`). Vplyv na model nespustený. | Pred porovnaním normalizovať, alebo použiť značku pre každú požiadavku. |
| F52-38 | P3 | Opravené, nevydané | Dve preložené správy menujú tlačidlá po anglicky („Use Tutor choices“, „Connect“); správne Použiť voľby Tutor a Pripojiť / obnoviť. R33-10 opravil sprievodcov, nie katalógy. | Použiť lokalizované popisy. |
| F52-39 | P3 | Otvorené | Počty používajú jeden tvar podstatného mena, takže čeština, slovenčina a ruština čítajú zle po 2–4 a 21–24 („3 témat“, „21 вопросов“). | Použiť neutrálnu formuláciu počtov. |
| F52-40 | P3 | Otvorené | Český štítok skúšky ukazuje „ČER“ pre jún aj júl (`app.py:517`). | Použiť odlišné skratky. |
| F52-41 | P3 | Vydané vo v0.33.2 | `tools/compare_ai_eval.py` volá `long_answer` bez nesprávnych možností, takže pri otázkach nikdy nepočíta dlhé odpovede. Zaznamenané evaluácie tým nie sú dotknuté. | Odovzdať nesprávne možnosti. |
| F52-42 | P3 | Otvorené | CI: `tools/` sa nikdy nekompiluje; 10 minút GUI úlohy zahŕňa neobmedzený krok apt (dva staršie behy `main` tam boli zrušené); nový push zruší bežiace zostavenie `main`; balík pre Windows sa zostavuje na staršej opravnej verzii Pythonu než linuxové testy (`ci.yml`). | Kompilovať `tools`; obmedziť krok apt; nerušiť `main`; rozdiel zaznamenať. |
| F52-43 | P3 | Otvorené | Dôkazy o balíku pre Windows: licenčné texty sa kopírujú, iba ak existujú, a nikdy sa nekontrolujú, správa neuvádza commit, odtlačok ani verzie a chyby spätných volaní v okennej aplikácii kontrola nevidí (`build_windows.py:30`, `check_windows_bundle.py`). Obsah balíka nebol prezretý. | Zlyhať pri chýbajúcich textoch; zaznamenať commit, odtlačok a verzie. |
| F52-44 | P3 | Otvorené | Nepripnuté vstupy zostavenia (rozsah Pillow, tranzitívne balíky, hooky, základný obraz) dovolia, aby opakovaný beh rovnakého commitu vytvoril iný balík. | Obmedziť zostavenie, alebo zaznamenať `pip freeze`. |
| F52-45 | P3 | Otvorené | Ochrana vzorovej databázy MCP porovnáva cesty presne; iná veľkosť písmen alebo podpriečinok dátového priečinka prejde. Bežná databáza je stále odmietnutá (`make_mcp_acceptance_db.py:42`). | Porovnávať bez ohľadu na veľkosť písmen a odmietnuť celý priečinok. |
| F52-46 | P3 | Vydané vo v0.33.2 | `.codegraph/`, `.claude/`, `.agent/` a `*.db` nie sú v `.gitignore` repozitára. | Pridať ich. |
| F52-47 | P3 | Otvorené | Sprievodcovia uvádzajú staré hodnoty ako súčasné vo všetkých štyroch jazykoch: „Schema remains 8“, „Current schema is 9“, „Published version is v0.18.1“, kontrolný zoznam „targets v0.19.0“; českým, slovenským a ruským lekciám z relácií chýbajú štyri anglické sekcie; traja sprievodcovia obsahujú cesty z počítača jedného vývojára. | Zjednotiť s kódom; doplniť sekcie; použiť neutrálne cesty. |
| F52-48 | P3 | Otvorené | Vyčlenené z F52-08. Obnovenú otázku alebo kartičku, ktorej text má medzery navyše, CSV import nerozpozná ako duplicitu, pretože porovnáva uložený text presne (`storage.py:510,882`). Validácia zálohy taký text podľa rozhodnutia z 2. decembra ďalej prijíma. | Porovnávať v kontrole duplicít importu orezaný text. |

### Riešenie · vetva `fix/review-f52`

Táto časť rastie s každou opravou; stav vyššie sa mení až po overení opravy.

F52-08 a F52-19 sú opravené v `backup_validation.py`, s regresnými testami v `tests/test_review_f52.py`. Prvá, prísnejšia verzia F52-08 odmietala aj názvy a texty, ktoré neboli v uloženom tvare. Rozbila `test_accepted_backup_subject_spacing_survives_focus_snapshot` v `tests/test_focus.py`, ktorý vyžaduje, aby názov predmetu s dvoma medzerami zostal prijatý, a databáze, ktorá taký názov už obsahuje, by znemožnila obnoviť vlastné nové zálohy. Potom bolo zvolené užšie pravidlo: odmietať iba to, čo rozbíja čítanie. Testy pokrývajú obe strany: dátum skúšky s medzerou, pretekajúce sekundy relácie a počítadlá na hranici celého čísla sa odmietnu; názvy a texty s medzerami, 24-hodinová relácia, veľké použiteľné počítadlá a každá zmrazená fixtúra schémy po migrácii sa ďalej prijímajú. Po odobratí každej novej kontroly zlyhal práve jej test. Tri nové správy o odmietnutí majú kľúče vo všetkých štyroch katalógoch rozhrania a test zlyhá, ak niektorý chýba. Miestny beh na macOS: 476 jednotkových testov prešlo (12 preskočených bez voliteľného MCP SDK). Kontajnerová sada a GUI skripty pre tieto zmeny znova nebežali.

Pôvodný mutačný beh Opus ohlásil na `cee0359` 106 skúšok. Testy zachytili 74 mutácií, 31 prešlo a jedna bola ekvivalentná. Po pokračovaní testy zachytili 21 cielených vypnutí opráv. Po novom zachytia aj tri predtým preživšie mutácie týkajúce sa nedokončených testov v Štatistikách, trvalého súboru zámku databázy a pozície správnej odpovede dodanej modelom.

F52-07 obmedzuje množstvo načítaného textu a počet vykreslení objektov XObject na strane. Pri prerušení sa načítaný text zachová. F52-09 zavádza najviac 120 sekúnd na prvý bajt a 30 sekúnd na ďalšie čítanie v rámci pôvodného celkového limitu. F52-11 prekladá chyby hlavičky CSV a stavy HTTP so zachovaním technických údajov. F52-33 ponechá odpoveď ukončenú pre limit dĺžky neúplnú. Tutor zachová prijatý text a panel návrhov odporučí požiadať o menej položiek.

- Ctrl+K presunie kurzor do vyhľadávania a zachová text. Dotknuté akcie zachovajú rozpísané formuláre predmetov, otázok, balíčkov a kartičiek. Návrhy AI zostávajú k dispozícii pri práci v tom istom balíčku (F52-01–06).
- Ponuky tém a predmetov zobrazujú uložené názvy doslova. Štatistiky pri chybe ponechajú obdobie zobrazeného prehľadu a zopakujú načítanie požadovaného obdobia. Po odstránení kartičky možno znova načítať zoznam (F52-10, F52-14–15).
- Pri vytváraní tém a otázok sa väzby overujú pod zámkom zápisu. Otvorenie databázy s aktuálnou schémou zámok zápisu nepotrebuje. História Tutora zoraďuje rozhovory podľa skutočného času bez ohľadu na časové pásmo (F52-16–18).
- Tutor umožní zopakovať pripojenie po zlyhaní spustenia pracovnej úlohy. Zastavenie zahodí aj návrhy AI čakajúce vo fronte. Nástroj na vyhodnotenie porovnáva dĺžky možností a Git ignoruje miestne metadáta agentov a databázy (F52-28, F52-30, F52-41, F52-46).

Overenie pokračovania v Linuxe zahŕňalo 487 jednotkových testov s dvoma preskočenými platformovými testami a všetkých 32 skriptov GUI pod Xvfb. Protokol Ollamy overil miestny testovací server. Natívne GUI v macOS, vstup Tk 9, Windows a skutočný model Ollama zostávajú neoverené. Sol 6.2 nezávisle skontroloval `3b16262`. Následná oprava zatvorí formulár po odstránení upravovaného predmetu, upraví hlásenie o limite v návrhoch a presunie fokus do vyhľadávania v otvorenom balíčku po Ctrl/Cmd+K.

Týchto 22 opráv bolo zlúčených cez [PR #101](https://github.com/turcinv/SOSkuska/pull/101) a vydaných vo v0.33.2. Zostávajúce nálezy P3 eviduje tabuľka.
