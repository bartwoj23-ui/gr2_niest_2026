from datetime import datetime
import pandas as pd
import streamlit as st
from magazyn import (
    filtruj_towary,
    generuj_paragon_zbiorczy,
    generuj_raport_dziennika,
    generuj_towary,
    laczna_liczba_sztuk,
    policz_niskie_stany,
    wykonaj_zlecenie,
)

st.set_page_config(
    page_title="Magazyn spożywczy — Etap 1",
    page_icon="📦",
    layout="wide",
)

st.title("Magazyn spożywczy — system obsługi przyjęć i wydań")
st.caption("Etap 1: dane w pamięci sesji (bez zapisu do pliku i bazy danych).")

# Inicjalizacja stanu sesji (tylko raz na sesję)
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

if "koszyk" not in st.session_state:
    st.session_state["koszyk"] = []

if "licznik_dokumentow" not in st.session_state:
    st.session_state["licznik_dokumentow"] = 0

if "historia_operacji" not in st.session_state:
    st.session_state["historia_operacji"] = []

if "ostatni_paragon" not in st.session_state:
    st.session_state["ostatni_paragon"] = None

if "ostatni_nazwa_pliku" not in st.session_state:
    st.session_state["ostatni_nazwa_pliku"] = "paragon.txt"

df_aktualny = st.session_state["towary"]

# Pasek boczny: ustawienia alertów i reset sesji
with st.sidebar:
    st.header("Ustawienia magazynu")
    prog_niskiego_stanu = st.number_input(
        "Próg niskiego stanu (szt.)",
        min_value=1,
        max_value=100,
        value=8,
        step=1,
    )

    st.divider()
    st.subheader("Reset danych sesji")
    st.write("Przywraca stan początkowy (`seed=42`) i czyści historię w pamięci.")
    if st.button("Przywróć stan początkowy", use_container_width=True):
        st.session_state["towary"] = generuj_towary(seed=42)
        st.session_state["koszyk"] = []
        st.session_state["licznik_dokumentow"] = 0
        st.session_state["historia_operacji"] = []
        st.session_state["ostatni_paragon"] = None
        st.session_state["ostatni_nazwa_pliku"] = "paragon.txt"
        st.rerun()

# Karty KPI u góry strony
kpi1, kpi2, kpi3, kpi4 = st.columns(4)
kpi1.metric("Pozycje asortymentowe", len(df_aktualny))
kpi2.metric("Łączna liczba sztuk", laczna_liczba_sztuk(df_aktualny))
kpi3.metric(
    f"Niski stan (< {int(prog_niskiego_stanu)} szt.)",
    policz_niskie_stany(df_aktualny, prog=int(prog_niskiego_stanu)),
)
kpi4.metric("Dokumenty w sesji", st.session_state["licznik_dokumentow"])

st.divider()

# Dwie główne kolumny: po lewej operacje i paragon, po prawej stan magazynu i wykres
lewa_kol, prawa_kol = st.columns([1.05, 1.15], gap="large")

with lewa_kol:
    st.subheader("1. Rejestracja operacji magazynowej")

    istniejace_nazwy = df_aktualny["nazwa"].tolist()
    tryb_wpisu = st.radio(
        "Źródło nazwy towaru",
        options=["Wybierz z listy", "Wpisz nowy towar"],
        horizontal=True,
    )

    with st.form("formularz_operacji", clear_on_submit=False):
        if tryb_wpisu == "Wybierz z listy" and istniejace_nazwy:
            towar = st.selectbox("Towar", options=istniejace_nazwy)
        else:
            towar = st.text_input(
                "Towar",
                placeholder="np. Herbata czarna ekspresowa (100 szt.)",
            )

        ilosc = st.number_input("Ilość", min_value=1, step=1, value=1)
        operacja = st.radio(
            "Rodzaj operacji",
            options=["Przyjęcie", "Wydanie"],
            horizontal=True,
        )

        col_btn1, col_btn2 = st.columns(2)
        zatwierdz_od_razu = col_btn1.form_submit_button(
            "Zatwierdź pojedynczo",
            type="primary",
            use_container_width=True,
        )
        dodaj_do_koszyka = col_btn2.form_submit_button(
            "Dodaj do zlecenia",
            use_container_width=True,
        )

    # Obsługa dodania pozycji do zlecenia wielopozycyjnego
    if dodaj_do_koszyka:
        nazwa_czyszczona = towar.strip()
        if not nazwa_czyszczona:
            st.error("Podaj nazwę towaru przed dodaniem do zlecenia.")
        else:
            st.session_state["koszyk"].append(
                {
                    "nazwa": nazwa_czyszczona,
                    "ilosc": int(ilosc),
                }
            )
            st.info(f"Dodano do zlecenia: {nazwa_czyszczona} ({int(ilosc)} szt.).")

    # Obsługa natychmiastowego zatwierdzenia pojedynczej pozycji
    if zatwierdz_od_razu:
        pozycje_do_realizacji = [{"nazwa": towar, "ilosc": int(ilosc)}]
        try:
            nowy_df = wykonaj_zlecenie(
                st.session_state["towary"],
                operacja=operacja,
                pozycje=pozycje_do_realizacji,
            )
            st.session_state["towary"] = nowy_df
            st.session_state["licznik_dokumentow"] += 1
            nr_dok = st.session_state["licznik_dokumentow"]

            nazwa_czyszczona = towar.strip()
            maska = nowy_df["nazwa"] == nazwa_czyszczona
            stan_po = int(nowy_df.loc[maska, "liczba"].iloc[0])

            st.session_state["historia_operacji"].append(
                {
                    "nr_dok": nr_dok,
                    "czas": datetime.now().strftime("%H:%M:%S"),
                    "typ": "PZ" if operacja == "Przyjęcie" else "WZ",
                    "towar": nazwa_czyszczona,
                    "ilosc": int(ilosc),
                    "stan_po": stan_po,
                }
            )

            st.session_state["ostatni_paragon"] = generuj_paragon_zbiorczy(
                df_po_operacji=nowy_df,
                nr_dokumentu=nr_dok,
                operacja=operacja,
                pozycje=pozycje_do_realizacji,
            )
            prefiks = "PZ" if operacja == "Przyjęcie" else "WZ"
            st.session_state["ostatni_nazwa_pliku"] = f"paragon_{prefiks}_{nr_dok:04d}.txt"

            st.success(
                f"Zatwierdzono dokument #{nr_dok:04d} ({operacja}): "
                f"{nazwa_czyszczona} — {int(ilosc)} szt."
            )
        except ValueError as blad:
            st.error(str(blad))

    # Sekcja zlecenia wielopozycyjnego (jeśli w koszyku są pozycje)
    if st.session_state["koszyk"]:
        st.markdown("#### Zlecenie wielopozycyjne (w pamięci)")
        df_koszyk = pd.DataFrame(st.session_state["koszyk"])
        st.dataframe(df_koszyk, use_container_width=True, hide_index=True)

        typ_zlecenia = st.radio(
            "Wykonaj całe zlecenie jako:",
            options=["Przyjęcie", "Wydanie"],
            horizontal=True,
            key="typ_zlecenia_zbiorczego",
        )

        k_col1, k_col2 = st.columns(2)
        if k_col1.button(
            "Zatwierdź zlecenie i utwórz paragon",
            type="primary",
            use_container_width=True,
        ):
            try:
                pozycje_zlecenia = list(st.session_state["koszyk"])
                nowy_df = wykonaj_zlecenie(
                    st.session_state["towary"],
                    operacja=typ_zlecenia,
                    pozycje=pozycje_zlecenia,
                )
                st.session_state["towary"] = nowy_df
                st.session_state["licznik_dokumentow"] += 1
                nr_dok = st.session_state["licznik_dokumentow"]

                teraz_str = datetime.now().strftime("%H:%M:%S")
                prefiks = "PZ" if typ_zlecenia == "Przyjęcie" else "WZ"

                for poz in pozycje_zlecenia:
                    nazwa_p = str(poz["nazwa"]).strip()
                    maska = nowy_df["nazwa"] == nazwa_p
                    stan_po = int(nowy_df.loc[maska, "liczba"].iloc[0])
                    st.session_state["historia_operacji"].append(
                        {
                            "nr_dok": nr_dok,
                            "czas": teraz_str,
                            "typ": prefiks,
                            "towar": nazwa_p,
                            "ilosc": int(poz["ilosc"]),
                            "stan_po": stan_po,
                        }
                    )

                st.session_state["ostatni_paragon"] = generuj_paragon_zbiorczy(
                    df_po_operacji=nowy_df,
                    nr_dokumentu=nr_dok,
                    operacja=typ_zlecenia,
                    pozycje=pozycje_zlecenia,
                )
                st.session_state["ostatni_nazwa_pliku"] = (
                    f"paragon_{prefiks}_{nr_dok:04d}.txt"
                )
                st.session_state["koszyk"] = []
                st.success(
                    f"Zrealizowano zlecenie zbiorcze #{nr_dok:04d} ({typ_zlecenia})."
                )
            except ValueError as blad:
                st.error(str(blad))

        if k_col2.button("Wyczyść zlecenie", use_container_width=True):
            st.session_state["koszyk"] = []
            st.rerun()

    # Sekcja pobierania paragonu
    if st.session_state["ostatni_paragon"] is not None:
        st.divider()
        st.subheader("2. Paragon ostatniej operacji")
        with st.expander("Podgląd paragonu", expanded=True):
            st.code(st.session_state["ostatni_paragon"], language="text")

        st.download_button(
            label="Pobierz paragon (.txt)",
            data=st.session_state["ostatni_paragon"].encode("utf-8"),
            file_name=st.session_state["ostatni_nazwa_pliku"],
            mime="text/plain",
            use_container_width=True,
        )

with prawa_kol:
    st.subheader("3. Aktualny stan magazynu")

    f_col1, f_col2 = st.columns([2, 1])
    szukana_fraza = f_col1.text_input(
        "Szukaj towaru",
        placeholder="Wpisz fragment nazwy, np. Mąka...",
    )
    tylko_niskie = f_col2.checkbox("Tylko niski stan", value=False)

    df_widok = filtruj_towary(
        st.session_state["towary"],
        fraza=szukana_fraza,
        tylko_niskie=tylko_niskie,
        prog=int(prog_niskiego_stanu),
    )

    st.dataframe(df_widok, use_container_width=True, hide_index=True)

    st.subheader("Wykres stanów magazynowych")
    if not df_widok.empty:
        wykres_df = df_widok.set_index("nazwa")[["liczba"]]
        st.bar_chart(wykres_df)
    else:
        st.info("Brak towarów spełniających kryteria filtrowania.")

st.divider()

# Sekcja dziennika operacji w sesji
st.subheader("4. Dziennik operacji w bieżącej sesji (PZ / WZ)")
if st.session_state["historia_operacji"]:
    df_historia = pd.DataFrame(st.session_state["historia_operacji"])
    df_historia = df_historia.rename(
        columns={
            "nr_dok": "Nr dok.",
            "czas": "Godzina",
            "typ": "Typ",
            "towar": "Towar",
            "ilosc": "Ilość (szt.)",
            "stan_po": "Stan po (szt.)",
        }
    )
    st.dataframe(df_historia, use_container_width=True, hide_index=True)

    raport_txt = generuj_raport_dziennika(st.session_state["historia_operacji"])
    st.download_button(
        label="Pobierz cały dziennik operacji (.txt)",
        data=raport_txt.encode("utf-8"),
        file_name="dziennik_magazynowy_sesja.txt",
        mime="text/plain",
    )
else:
    st.info("Nie wykonano jeszcze żadnej operacji w tej sesji.")
