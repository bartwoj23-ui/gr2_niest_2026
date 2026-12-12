import random
import pandas as pd


def generuj_towary(seed: int = 42) -> pd.DataFrame:
    """Generuje początkowy stan magazynu spożywczego w postaci DataFrame."""
    rng = random.Random(seed)

    # 7 przykładowych towarów dla magazynu spożywczego
    nazwy_towarow = [
        "Mąka pszenna typ 500 (1 kg)",
        "Cukier biały kryształ (1 kg)",
        "Olej rzepakowy (1 l)",
        "Ryż biały długoziarnisty (1 kg)",
        "Makaron świderki (500 g)",
        "Mleko UHT 3,2% (1 l)",
        "Konserwa pomidorowa (400 g)",
    ]

    wiersze = [
        {"nazwa": nazwa, "liczba": rng.randint(5, 40)}
        for nazwa in nazwy_towarow
    ]

    df = pd.DataFrame(wiersze, columns=["nazwa", "liczba"])
    # Zapewniamy poprawne typy danych w pandas 3.x
    df["nazwa"] = df["nazwa"].astype("string")
    df["liczba"] = df["liczba"].astype("int64")
    return df


def przyjecie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Zwiększa stan towaru o n sztuk lub dopisuje nowy towar do kopii DataFrame."""
    nazwa_czyszczona = nazwa.strip()
    if not nazwa_czyszczona:
        raise ValueError("Nazwa towaru nie może być pusta.")
    if n <= 0:
        raise ValueError("Ilość przyjęcia musi być większa od zera.")

    wynik = df.copy()
    maska = wynik["nazwa"] == nazwa_czyszczona

    if maska.any():
        # Bezpieczne przypisanie po masce w pandas 3.x (bez przypisań łańcuchowych)
        wynik.loc[maska, "liczba"] = wynik.loc[maska, "liczba"] + int(n)
        return wynik

    nowy_wiersz = pd.DataFrame(
        [{"nazwa": nazwa_czyszczona, "liczba": int(n)}],
        columns=["nazwa", "liczba"],
    )
    nowy_wiersz["nazwa"] = nowy_wiersz["nazwa"].astype("string")
    nowy_wiersz["liczba"] = nowy_wiersz["liczba"].astype("int64")

    return pd.concat([wynik, nowy_wiersz], ignore_index=True)


def wydanie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Zmniejsza stan towaru o n sztuk na kopii DataFrame; przy stanie 0 wiersz zostaje."""
    nazwa_czyszczona = nazwa.strip()
    if not nazwa_czyszczona:
        raise ValueError("Nazwa towaru nie może być pusta.")
    if n <= 0:
        raise ValueError("Ilość wydania musi być większa od zera.")

    wynik = df.copy()
    maska = wynik["nazwa"] == nazwa_czyszczona

    if not maska.any():
        raise ValueError(f"Towar '{nazwa_czyszczona}' nie istnieje w magazynie.")

    aktualny_stan = int(wynik.loc[maska, "liczba"].iloc[0])
    if n > aktualny_stan:
        raise ValueError(
            f"Za mało towaru '{nazwa_czyszczona}': dostępnych jest {aktualny_stan} szt., "
            f"a próba wydania dotyczy {n} szt."
        )

    wynik.loc[maska, "liczba"] = aktualny_stan - int(n)
    return wynik


def laczna_liczba_sztuk(df: pd.DataFrame) -> int:
    """Dodatkowa funkcja: zwraca łączną liczbę wszystkich sztuk w magazynie."""
    if df.empty:
        return 0
    return int(df["liczba"].sum())
