# Štatistiky (v0.6.0)

[English](../STATISTICS.md) · [Čeština](../cs/STATISTICS.md) · [Slovenčina](STATISTICS.md) · [Русский](../ru/STATISTICS.md)

## v0.23.0 — vzhľad štatistík a AI Tutora

Štatistiky zoskupujú výber obdobia a Obnoviť do záhlavia. Tri súhrnné karty sú vedľa seba v širokom okne, inak pod sebou. Aktivita predmetov a dní zostáva nižšie s čitateľne zalomenými popismi. Zmena veľkosti zachová existujúci prehľad bez dotazu do databázy; chyba obnovenia ponechá predchádzajúcu snímku. Definície, vážená úspešnosť a počty vlastných hodnotení sa nemenia.

Vyberte deň v grafe a zobrazí sa uložený čas sústredenia, dokončené testy a opakovania kartičiek. Na graf môžete prejsť klávesom Tab a medzi dňami sa pohybovať šípkami doľava a doprava.

V ponuke **Statistics** zvoľ Last 7 days, Last 30 days alebo All time. Prehľad ukazuje uložený čas a relácie, úspešnosť dokončených testov váženú otázkami, počty vlastných hodnotení kartičiek, čas podľa predmetu a dennú aktivitu. Refresh alebo návrat na obrazovku načíta novú snímku. Nejde o meranie zvládnutia učiva.

## Význam čísel

- Focus: iba uložené nenulové relácie; bežiaci a neuložený čas sa nezahŕňa. Dni s učením znamenajú dni s uloženým časom.
- Practice Tests: len dokončené pokusy, podľa dátumu dokončenia. Úspešnosť = správne odpovede / všetky otázky; každá otázka má rovnakú váhu a nezodpovedaná je nesprávna. Rozpracované a zahodené pokusy sa nezapočítajú. Bez dokončeného testu sa nezobrazuje vymyslené percento.
- Flashcards: počet uložených hodnotení Again / Hard / Good / Easy vrátane opakovaní tej istej kartičky. Ide o vlastné hodnotenie, nie presnosť či zvládnutie učiva. Testy ani kartičky nepridávajú čas do Focus.

## Obdobia a história

Obdobie zahŕňa dnešok a predchádzajúcich 6 alebo 29 miestnych kalendárnych dní. All time zahŕňa všetko až do dneška, denný graf však iba posledných 30 dní. Budúce kalendárne dni sa nezapočítajú. Relácie používajú uložený miestny dátum; testy a hodnotenia prevádzajú UTC čas do aktuálneho systémového pásma. Zmena pásma môže presunúť historickú udalosť medzi dňami. Relácia cez polnoc zostáva celá v dni uloženia.

História zahŕňa aj záznamy nad limit posledných 20 hodnotení na obrazovke Flashcards. Zmazanie predmetu, kartičky či balíčka neodstráni uložené historické výsledky. Živé predmety sa zoskupujú podľa ID a aktuálneho názvu; záznamy bez dostupného predmetu podľa uloženého názvu, pôvodné bez názvu ako Unassigned sessions. Po zmazaní môžu rovnako pomenované predmety splynúť do jedného riadka. Každý prehľad zobrazuje až 50 skupín s aktivitou pre vybranú metriku. Celkové súčty a podiely času zahŕňajú všetku zodpovedajúcu aktivitu.

V časti Pokrok podľa predmetu porovnajte predmety za vybrané obdobie. Uložený čas sústredenia ukazuje čas, počet sedení a podiel predmetu na celkovom uloženom čase. Úspešnosť v testoch ukazuje správne odpovede zo všetkých otázok a počet dokončených testov. Najmenej úspešné predmety sú hore.

Tlačidlo **Precvičiť túto tému** v mape znalostí otvorí nastavenie testu pre daný predmet a tému. Zobrazí sa, ak má zodpovedajúca téma v banke otázky. Mapa zachováva názvy z dokončených testov. Premenovaná téma sa pod novým názvom môže objaviť až po ďalšom dokončenom teste.

Mapa znalostí zoskupuje témy do prepojených vetiev podľa predmetov. Výberom predmetu jeho vetvu zbalíte alebo rozbalíte. Uzol témy zobrazuje podiel správnych odpovedí za vybrané obdobie. Značka **✓** znamená, že boli všetky otázky správne, **!** označuje nesprávne alebo nezodpovedané otázky. Pri predmete je počet tém s každou značkou vrátane tém na ďalších stránkach alebo skrytých filtrom chýb. Výberom témy zobrazíte počty a dostupné tlačidlá na precvičenie alebo prezeranie výsledkov.

V poli **Hľadať témy na mape** nájdete tému alebo predmet na všetkých stranách vybraného obdobia. Vyberte výsledok, aby sa rozbalila jeho vetva a zobrazil uzol témy. Šípkami nahor a nadol označte výsledok a otvorte ho klávesom Enter.

Začiarknite **Len témy s chybami**, aby sa zobrazili témy s nesprávnymi alebo nezodpovedanými otázkami za vybrané obdobie. Vyhľadávanie používa rovnaký filter. Ak banka otázok obsahuje otázky k téme, po jej otvorení môžete zvoliť **Precvičiť túto tému**.

Zvoľte **Otvoriť kartičky** pri téme na mape znalostí a zobrazia sa jej balíčky. V úpravách existujúceho balíčka vyberte v poli **Téma (nepovinná)** tému z rovnakého predmetu. Nový balíček vytvorený z filtrovaného zoznamu sa priradí automaticky. Odstránením témy sa zruší priradenie a balíček aj kartičky zostanú uložené. Skratky pre otázky aj kartičky hľadajú existujúcu tému podľa predmetu a názvu uloženého v teste.

Voľba **Otvoriť otázky** zobrazí tému v banke otázok, aj keď zatiaľ nemá žiadne otázky. Uložená téma musí zodpovedať existujúcemu predmetu a téme. Pri výsledku bez témy skratka vyberie **Bez témy**. Vyhľadávací dopyt zostane zachovaný.

## Implementácia a obmedzenia

`statistics_page.py` zobrazuje prehľad a `study_statistics.py` spúšťa dotazy cez `Store.statistics()`. Dotazy zdieľajú jednu čítaciu transakciu. Štatistiky používajú existujúcu databázovú schému a závislosti. Prehľad aktualizujte ručne alebo opätovným otvorením stránky. Pri chybe načítania zostane viditeľný predchádzajúci prehľad s výzvou na opakovanie.

Export, vlastný rozsah dátumov, filter predmetu a pokročilé grafy zatiaľ nie sú súčasťou funkcie. AI Tutor má voliteľný chat s miestnou históriou cez Ollamu.
