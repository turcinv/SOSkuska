"""Shared search key for every text search in the app. No Tk, no I/O."""
import unicodedata


def fold(text):
    """Case-, width- and accent-insensitive key: 'Český' and 'cesky' match.

    NFKD also applies compatibility mappings (full-width letters, ligatures), and
    casefold handles cases such as 'ß' → 'ss'. Removing combining marks folds
    Czech/Slovak accents and also Cyrillic 'ё' → 'е' and 'й' → 'и'.
    """
    decomposed = unicodedata.normalize('NFKD', text.casefold())
    return ''.join(c for c in decomposed if not unicodedata.combining(c))


def matches(query, *texts):
    """True when the trimmed query occurs in any text, or the query is blank."""
    key = fold(query.strip())
    return not key or any(key in fold(text) for text in texts)
