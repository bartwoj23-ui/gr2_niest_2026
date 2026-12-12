from datetime import datetime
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
    # Jawne typy kolumn zgodne z pandas 3.x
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


def wykonaj_zlecenie(
    df: pd.DataFrame,
    operacja: str,
    pozycje: list[dict[str, object]],
) -> pd.DataFrame:
    """
    Wykonuje listę pozycji (np. [{'nazwa': '...', 'ilosc': 5}]) atomowo na kopii DataFrame.
    Jeśli którakolwiek pozycja wywoła ValueError, stan początkowy nie ulega zmianie.
    """
    if not pozycje:
        raise ValueError("Brak pozycji w zleceniu do zatwierdzenia.")

    wynik = df.copy()
    for poz in pozycje:
        nazwa = str(poz["nazwa"])
        ilosc = int(poz["ilosc"])
        if operacja == "Przyjęcie":
            wynik = przyjecie(wynik, nazwa, ilosc)
        elif operacja == "Wydanie":
            wynik = wydanie(wynik, nazwa, ilosc)
        else:
            raise ValueError(f"Nieznany typ operacji: {operacja}")

    return wynik


def laczna_liczba_sztuk(df: pd.DataFrame) -> int:
    """Zwraca łączną liczbę wszystkich sztuk w magazynie."""
    if df.empty:
        return 0
    return int(df["liczba"].sum())


def policz_niskie_stany(df: pd.DataFrame, prog: int = 8) -> int:
    """Zwraca liczbę pozycji asortymentowych ze stanem mniejszym niż prog."""
    if df.empty:
        return 0
    return int((df["liczba"] < int(prog)).sum())


def filtruj_towary(
    df: pd.DataFrame,
    fraza: str = "",
    tylko_niskie: bool = False,
    prog: int = 8,
) -> pd.DataFrame:
    """Zwraca przefiltrowaną kopię DataFrame według nazwy i progu niskiego stanu."""
    wynik = df.copy()

    fraza_czyszczona = fraza.strip().lower()
    if fraza_czyszczona:
        maska_nazwy = wynik["nazwa"].str.lower().str.contains(fraza_czyszczona, regex=False)
        wynik = wynik.loc[maska_nazwy].copy()

    if tylko_niskie:
        maska_stanu = wynik["liczba"] < int(prog)
        wynik = wynik.loc[maska_stanu].copy()

    return wynik.reset_index(drop=True)


def generuj_paragon_zbiorczy(
    df_po_operacji: pd.DataFrame,
    nr_dokumentu: int,
    operacja: str,
    pozycje: list[dict[str, object]],
) -> str:
    """Tworzy tekstowy paragon / kwit magazynowy dla jednej lub wielu pozycji w pamięci."""
    teraz = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    typ_dokumentu = "PZ (Przyjęcie zewnętrzne)" if operacja == "Przyjęcie" else "WZ (Wydanie zewnętrzne)"
    lacznie_w_ruchu = sum(int(p["ilosc"]) for p in pozycje)
    lacznie_w_magazynie = laczna_liczba_sztuk(df_po_operacji)

    linie = [
        "================================================",
        "         MAGAZYN SPOŻYWCZY - KWIT / PARAGON     ",
        "================================================",
        f"Nr dokumentu : #{nr_dokumentu:04d}",
        f"Data i czas  : {teraz}",
        f"Typ ruchu    : {typ_dokumentu}",
        "------------------------------------------------",
        "POZYCJE DOKUMENTU:",
    ]

    for idx, poz in enumerate(pozycje, start=1):
        nazwa = str(poz["nazwa"]).strip()
        ilosc = int(poz["ilosc"])
        maska = df_po_operacji["nazwa"] == nazwa
        stan_po = (
            int(df_po_operacji.loc[maska, "liczba"].iloc[0])
            if maska.any()
            else 0
        )
        linie.append(f"{idx}. {nazwa}")
        linie.append(f"   Ruch: {ilosc} szt. | Stan po operacji: {stan_po} szt.")

    linie.extend(
        [
            "------------------------------------------------",
            f"Liczba pozycji na dokumencie : {len(pozycje)}",
            f"Suma sztuk na dokumencie     : {lacznie_w_ruchu} szt.",
            f"Łączny stan magazynu po      : {lacznie_w_magazynie} szt.",
            "================================================",
            "Dokument wygenerowany w pamięci (Etap 1).",
        ]
    )
    return "\n".join(linie)


def generuj_raport_dziennika(historia: list[dict[str, object]]) -> str:
    """Tworzy tekstowy raport z całej historii ruchów magazynowych w bieżącej sesji."""
    teraz = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    linie = [
        "================================================",
        "      DZIENNIK RUCHÓW MAGAZYNOWYCH (SESJA)      ",
        "================================================",
        f"Wygenerowano : {teraz}",
        f"Liczba wpisów: {len(historia)}",
        "------------------------------------------------",
    ]

    if not historia:
        linie.append("Brak zarejestrowanych operacji w tej sesji.")
    else:
        for wpis in historia:
            linie.append(
                f"[{wpis['czas']}] Dok #{wpis['nr_dok']:04d} | {wpis['typ']} | "
                f"{wpis['towar']} | {wpis['ilosc']} szt. (stan po: {wpis['stan_po']} szt.)"
            )

    linie.append("================================================")
    return "\n".join(linie)
