# AI Tutor s Ollamou (v0.7.0)

[English](../AI_TUTOR.md) · [Čeština](AI_TUTOR.md) · [Slovenčina](../sk/AI_TUTOR.md) · [Русский](../ru/AI_TUTOR.md)

## AI studovna

Mochi ukazuje, kdy studovna čeká, píše odpověď nebo uložila dokončenou odpověď. Pomocí tlačítek **Vysvětlit jednoduše**, **Dát nápovědu** a **Procvičit mě** připravíte rozepsanou otázku v prázdném poli. Doplňte téma a zvolte **Odeslat**.

## v0.23.0 — vzhled statistik a AI Tutora

AI Tutor odděluje ovládání serveru/modelu/jazyka a uložené historie do karet, vedle sebe v širokém okně a pod sebou v kompaktním. Výběr modelu má celý řádek. Vlastník konverzace, přepis, otázka a Odeslat/Zastavit sdílejí ohraničenou plochu pro čtení a psaní. Zpráva o obnově se opakuje u tlačítek opakování, zahození a přerušení, aby bylo potvrzení čitelné po posunu stránky. Navigace a změna velikosti zachovají koncepty, prvky, výběr historie a běžící úlohy. Připojení je výslovné; otevření historie zůstává offline.

V AI Tutor rozbal **Nastavení připojení** a připoj vlastní server přes **Připojit / obnovit**, vyber model a jazyk odpovědi a zadej otázku. Odpověď přichází průběžně; Stop ji zastaví. Ostatní obrazovky zůstávají použitelné během generování i bez Ollamy. Chat se ukládá do místní databáze a lze jej otevřít po restartu; viz průvodce historií.

## První použití

1. Nainstaluj a spusť Ollamu podle [oficiálního návodu](https://docs.ollama.com/quickstart); pro Windows je dostupný [samostatný návod](https://docs.ollama.com/windows), pro Linux [instalace a spuštění](https://docs.ollama.com/linux). Vyber místní model odpovídající paměti počítače. SOSkúška modely sama nestahuje ani neinstaluje.
2. Ověř v Ollamě, že je alespoň jeden model dostupný. Pro běžné studium mimo AI Tutor Ollamu nepotřebuješ.
3. Spusť SOSkúška a otevři AI studovnu a rozbal **Nastavení připojení**. Výchozí adresa je `http://127.0.0.1:11434`. Connect / refresh načte modely; při prázdném seznamu nejprve připrav model v Ollamě a obnov připojení.
4. Vyber model a jazyk: Automatic, English, Czech, Slovak nebo Russian. Automatic požádá model o jazyk poslední otázky, přesnost závisí na modelu. Zadej otázku a zvol Send.
5. Stop ponechá už přijatý text. Po chybě můžeš zkusit další otázku; neúplné odpovědi se neposílají jako kontext dalšího dotazu. New chat vyžaduje druhé potvrzení, pokud existuje chat. Návrat na obrazovku nebo Send/Connect toto potvrzení zruší.

## Soukromí a limity

AI studovna kontaktuje Ollamu po výběru **Připojit**, **Odeslat** nebo **Získat rozbor**. Spuštění aplikace ani navigace nic neodesílá. Na zvolený server jde otázka, omezená historie chatu a úryvky z výslovně vybraného předmětu. Výslovně připravený koncept z dokončené otázky obsahuje vybraný snímek a odešle se po Send. Režim nápovědy zahrnuje pouze otázku a možnosti; ostatní režimy také vaši odpověď, uložený klíč a vysvětlení. Ostatní předměty, výsledky testů ani PDF soubory se nepřikládají. Výchozí server je místní; při změně adresy rozhoduje zvolený server/model o zpracování dat. Před připojením k jinému serveru je potřeba New chat. Automatický přechod na cloud neexistuje.

V poli **Studijní předmět** vyberte předmět, jehož uložené materiály má Mochi použít. Po volbě **Odeslat** dostane zobrazený server Ollama výběr z popisu předmětu, otázek s uloženými odpověďmi a vysvětleními a kartiček. Aplikace hledá výrazy z vaší otázky až v 80 posledních otázkách a 80 posledních kartičkách. Odešle nejvýše osm úryvků v rozsahu do 4 800 znaků. Historie uchovává napsanou otázku a odpověď. Nový chat nebo otevření jiné uložené konverzace výběr předmětu zruší.

Otázka připravená z výsledků testu používá zobrazený návrh. Výběr předmětu je vypnutý až do odeslání nebo nahrazení návrhu.

Konverzace se ukládají do místní databáze. Volby spojení lze uložit zvlášť přes [Settings](SETTINGS.md). Limit je 12 dotazů na chat, otázka 4 000 znaků, odpověď 16 000 znaků. Kontext zahrnuje nejvýše šest posledních úplných dvojic, celkem 24 000 znaků; starší obsah model nemusí znát. Bloky kódu mezi značkami v odpovědích AI mají neproporcionální písmo a vlastní pozadí. Dlouhé řádky se při zobrazení zalamují a uložená odpověď zachovává původní text. Ostatní Markdown a LaTeX se zobrazují jako prostý text. Nejde o ověřené správné odpovědi ani automatické hodnocení učiva.

Adresa podporuje HTTP/HTTPS bez vložených přihlašovacích údajů, cesty, query a fragmentu. Certifikáty HTTPS se ověřují, přesměrování a systémové HTTP proxy se nepoužívají. Autentizované servery zatím nejsou podporované. Požadavek chatu čeká na první bajt odpovědi až 120 sekund. Potom spojení může být nečinné nejvýše 30 sekund a celý požadavek má limit 180 sekund. Systémové DNS nebo připojování může oddálit zastavení. Chyba spojení neznamená jistotu, že Ollama není nainstalovaná.


API: [models](https://docs.ollama.com/api/tags) · [chat](https://docs.ollama.com/api/chat) · [streaming](https://docs.ollama.com/api/streaming).

## Uložené konverzace AI Tutor

AI Tutor nyní ukládá konverzace lokálně včetně původního serveru/modelu a stavu odpovědi. Historii lze otevřít bez sítě, výslovně se připojit pro pokračování nebo vybranou konverzaci po potvrzení smazat. Vydáno ve v0.12.0 se schématem 7, které transakčně migruje původní studijní data. [Uložené konverzace AI Tutor](TUTOR_HISTORY.md).


## Ústní zkouška

Otevřete **Ústní zkoušku**, zvolte předmět a spusťte zkoušku. Odpovězte vlastními slovy až na tři otázky. Před vyžádáním rozboru se připojte k Ollamě a vyberte model. **Získat rozbor** odešle otázku, správnou odpověď, uložené vysvětlení a vaši odpověď na server a model zobrazené nad tlačítkem. Nejistý rozbor porovnejte se správnou odpovědí. Rozbor můžete uložit jako upravitelnou kartičku do místního balíčku.

## Kartičky z chatu

V nabídce **Odpověď pro kartičku** vyberte dokončenou odpověď z chatu a zvolte **Uložit jako kartičku**. Upravte obě strany, vyberte balíček a kartičku uložte. Funguje to i offline z uložené konverzace.

## Vysvětlení otázek · v0.25.0

Dokončené výsledky Practice včetně historie nabízejí **Vysvětlit tuto otázku**. Otevřete místní náhled a zvolte **Připravit v Tutorovi**. Použije se uložený snímek otázky, čtyři možnosti, vaše odpověď nebo Unanswered, uložený klíč a vysvětlení, i po smazání původního obsahu. Náhled ani příprava nic nepřipojují a neodesílají. V Tutorovi zkontrolujte server, model a jazyk, podle potřeby výslovně použijte Connect a poté Send. Upravitelný koncept využívá běžnou místní historii, Stop a opakování uložení.

Tutor musí být nečinný, v čistém New chat s prázdným dotazem a bez čekajícího potvrzení či neuložené odpovědi. Stávající práce zůstává zachována; dokončete ji nebo výslovně potvrďte New chat a opakujte akci. Celý dotaz přes 4 000 znaků je odmítnut s uvedením délky, bez zkracování. Klíč i AI se mohou mýlit; skóre ani zdrojová data se nemění. Automatic požaduje jazyk dodané otázky; výslovná volba jazyka má přednost. Pokyny dotazu jsou anglicky, obsah uživatele se nemění. Tato funkce nevyžadovala migraci databáze.

Implementace: `question_explanation.py` sestavuje omezený dotaz ze snímku, `practice_page.py` řídí náhled a kontrolu aktuálního výsledku, `tutor_page.py` chrání vložení konceptu. Send uloží dotaz před HTTP. Automatické testy používají dočasná data a místní FakeOllama; kvalita modelu a nativní ověření platformy/DPI zůstávají ruční.


## Studijní režimy AI · v0.26.0

V dokončeném výsledku otevřete **Vysvětlit tuto otázku** a před **Připravit v Tutorovi** vyberte **Studijní režim**. **Vysvětlit odpověď** zachová dosavadní vysvětlení; **Vysvětlit jednoduše** požaduje krátké kroky pro začátečníka a příklad; **Dát nápovědu** požaduje jednu pojmovou nápovědu a z dotazu vynechá vaši odpověď, uložený klíč i vysvětlení; **Procvičit mě** klade jednu novou doplňující otázku a před zpětnou vazbou čeká na odpověď. Jde o neformální procvičování bez zápisu bodovaného testu nebo změny zdrojů.

Změna režimu obnoví přesný místní náhled a zneplatní jeho předchozí akci přípravy. Připojení, odeslání a vytvoření konverzace vyžadují stávající výslovné ovládání. Odeslaný dotaz se ukládá do běžné místní historie; platí dosavadní jazyk, limit 4 000 znaků, ochrana čistého chatu, Zastavit a opakování uložení. Nápověda stále obsahuje čtyři možnosti: model může odpověď odvodit či prozradit a již zobrazené výsledky zůstávají viditelné. Kvalita a dodržení režimu vyžadují pozdější test skutečného modelu, který uživatel výslovně odložil. Automatické testy používají místní FakeOllama. Vydaná verze je v0.37.0, schéma 12.

## Kratší odpovědi · v0.33

Tutor nyní odpovídá stručně: nejdřív přímá odpověď, pak několik krátkých kroků a jeden konkrétní příklad. Když požádáte o nápovědu, dá jen další krok a počká. **Procvičit mě** položí vždy jednu novou otázku na jiný detail stejného tématu a před krátkou zpětnou vazbou počká na vaši odpověď. Režim **Vysvětlit odpověď** si ponechává dřívější prompt. Odpovědi dál závisí na zvoleném modelu; důležitá fakta si ověřte.
