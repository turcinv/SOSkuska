# Statistiky (v0.6.0)

[English](../STATISTICS.md) · [Čeština](STATISTICS.md) · [Slovenčina](../sk/STATISTICS.md) · [Русский](../ru/STATISTICS.md)

## v0.23.0 — vzhled statistik a AI Tutora

Statistiky seskupují výběr období a Obnovit do záhlaví. Tři souhrnné karty jsou vedle sebe v širokém okně, jinak pod sebou. Aktivita předmětů a dnů zůstává níže s čitelně zalomenými popisky. Změna velikosti zachová existující přehled bez dotazu na databázi; chyba obnovení ponechá předchozí snímek. Definice, vážená úspěšnost a počty vlastních hodnocení se nemění.

Vyberte den v grafu a zobrazí se uložený čas soustředění, dokončené testy a opakování kartiček. Na graf můžete přejít klávesou Tab a mezi dny se pohybovat šipkami doleva a doprava.

V nabídce **Statistics** zvol Last 7 days, Last 30 days nebo All time. Přehled ukazuje uložený čas a sezení, otázkami váženou úspěšnost dokončených testů, počty vlastních hodnocení kartiček, čas podle předmětu a denní aktivitu. Refresh nebo návrat na obrazovku načte nový snímek. Nejde o měření zvládnutí učiva.

## Význam čísel

- Focus: pouze uložená nenulová sezení; běžící a neuložený čas se nezahrnuje. Dny s učením znamenají dny s uloženým časem.
- Practice Tests: jen dokončené pokusy, podle data dokončení. Úspěšnost = správné odpovědi / všechny otázky; každá otázka má stejnou váhu a nezodpovězená je nesprávná. Rozpracované a zahozené pokusy se nezapočítají. Bez dokončeného testu se nezobrazuje vymyšlené procento.
- Flashcards: počet uložených hodnocení Again / Hard / Good / Easy, včetně opakování téže kartičky. Jde o vlastní hodnocení, nikoli přesnost nebo zvládnutí učiva. Testy ani kartičky nepřidávají čas do Focus.

## Období a historie

Období zahrnuje dnešek a předchozích 6 nebo 29 místních kalendářních dní. All time zahrnuje vše až do dneška, denní graf však pouze posledních 30 dní. Budoucí kalendářní dny se nezapočítají. Sezení používají uložené místní datum; testy a hodnocení převádějí UTC čas do aktuálního systémového pásma. Změna pásma může přesunout historickou událost mezi dny. Sezení přes půlnoc zůstává celé ve dni uložení.

Historie zahrnuje i záznamy nad limit posledních 20 hodnocení na obrazovce Flashcards. Smazání předmětu, kartičky či balíčku neodstraní uložené historické výsledky. Živé předměty se seskupují podle ID a aktuálního názvu; záznamy bez dostupného předmětu podle uloženého názvu, původní bez názvu jako Unassigned sessions. Po smazání mohou stejně pojmenované předměty splynout do jednoho řádku. Každý přehled zobrazuje až 50 skupin s aktivitou pro vybranou metriku. Celkové součty a podíly času zahrnují veškerou odpovídající aktivitu.

V části Pokrok podle předmětu porovnejte předměty za vybrané období. Uložený čas soustředění ukazuje čas, počet sezení a podíl předmětu na celkovém uloženém čase. Úspěšnost v testech ukazuje správné odpovědi ze všech otázek a počet dokončených testů. Nejméně úspěšné předměty jsou nahoře.

Tlačítko **Procvičit toto téma** v mapě znalostí otevře nastavení testu pro daný předmět a téma. Zobrazí se, pokud má odpovídající téma v bance otázky. Mapa zachovává názvy z dokončených testů. Přejmenované téma se pod novým názvem může objevit až po dalším dokončeném testu.

Mapa znalostí seskupuje témata do propojených větví podle předmětů. Výběrem předmětu jeho větev sbalíte nebo rozbalíte. Uzel tématu zobrazuje podíl správných odpovědí za vybrané období. Značka **✓** znamená, že byly všechny otázky správně, **!** označuje chybné nebo nezodpovězené otázky. U předmětu je počet témat s každou značkou včetně témat na dalších stránkách nebo skrytých filtrem chyb. Výběrem tématu zobrazíte počty a dostupná tlačítka pro procvičení nebo prohlížení výsledků.

V poli **Hledat témata na mapě** najdete téma nebo předmět na všech stránkách vybraného období. Vyberte výsledek, aby se rozbalila jeho větev a zobrazil uzel tématu. Šipkami nahoru a dolů označte výsledek a otevřete ho klávesou Enter.

Zaškrtněte **Pouze témata s chybami**, aby se zobrazila témata s chybnými nebo nezodpovězenými otázkami za vybrané období. Hledání používá stejný filtr. Pokud banka otázek obsahuje otázky k tématu, můžete po jeho otevření zvolit **Procvičit toto téma**.

Zvolte **Otevřít kartičky** u tématu na mapě znalostí a zobrazí se jeho balíčky. V úpravách existujícího balíčku vyberte v poli **Téma (volitelné)** téma ze stejného předmětu. Nový balíček vytvořený z filtrovaného seznamu se přiřadí automaticky. Smazáním tématu se zruší přiřazení a balíček i kartičky zůstanou uložené. Zkratky pro otázky i kartičky hledají existující téma podle předmětu a názvu uloženého v testu.

Volba **Otevřít otázky** zobrazí téma v bance otázek, i když zatím nemá žádné otázky. Uložené téma musí odpovídat existujícímu předmětu a tématu. U výsledku bez tématu zkratka vybere **Bez tématu**. Vyhledávací dotaz zůstane zachován.

## Implementace a omezení

`statistics_page.py` zobrazuje přehled a `study_statistics.py` spouští dotazy přes `Store.statistics()`. Dotazy sdílejí jednu čtecí transakci. Statistiky používají stávající databázové schéma a závislosti. Přehled aktualizujte ručně nebo opětovným otevřením stránky. Při chybě načtení zůstane vidět předchozí přehled s výzvou k opakování.

Export, vlastní rozsah dat, filtr předmětu a pokročilé grafy zatím nejsou součástí funkce. AI Tutor má volitelný chat s místní historií přes Ollamu.
