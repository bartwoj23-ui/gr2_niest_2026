import streamlit as st
from magazyn import (
    generuj_paragon,
    generuj_towary,
    laczna_liczba_sztuk,
    przyjecie,
    wydanie,
)

st.set_page_config(
    page_title="Magazyn spożywczy — Etap 1",
    page_icon="📦",
    layout="centered",
)

st.title("Magazyn spożywczy — obsługa przyjęć i wydań")
st.caption("Etap 1: dane wyłącznie w pamięci sesji, paragon generowany w pamięci do pobrania.")

# Generujemy dane tylko raz na daną sesję użytkownika
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

if "licznik_operacji" not in st.session_state:
    st.session_state["licznik_operacji"] = 0

if "ostatni_paragon" not in st.session_state:
    st.session_state["ostatni_paragon"] = None

if "ostatni_nazwa_pliku" not in st.session_state:
    st.session_state["ostatni_nazwa_pliku"] = "paragon.txt"

df_aktualny = st.session_state["towary"]
istniejace_nazwy = df_aktualny["nazwa"].tolist()

# Formularz operacji magazynowej
with st.form("formularz_operacji", clear_on_submit=False):
    st.subheader("Rejestracja operacji")

    tryb_wpisu = st.radio(
        "Wybór towaru",
        options=["Wybierz z listy", "Wpisz nowy towar"],
        horizontal=True,
    )

    if tryb_wpisu == "Wybierz z listy" and istniejace_nazwy:
        towar = st.selectbox("Towar", options=istniejace_nazwy)
    else:
        towar = st.text_input(
            "Towar", placeholder="np. Herbata czarna ekspresowa (100 szt.)"
        )

    ilosc = st.number_input("Ilość", min_value=1, step=1, value=1)
    operacja = st.radio(
        "Rodzaj operacji",
        options=["Przyjęcie", "Wydanie"],
        horizontal=True,
    )

    zatwierdz = st.form_submit_button("Zatwierdź operację")

if zatwierdz:
    try:
        if operacja == "Przyjęcie":
            nowy_df = przyjecie(st.session_state["towary"], towar, int(ilosc))
            komunikat = f"Przyjęto {int(ilosc)} szt. towaru: {towar.strip()}."
        else:
            nowy_df = wydanie(st.session_state["towary"], towar, int(ilosc))
            komunikat = f"Wydano {int(ilosc)} szt. towaru: {towar.strip()}."

        st.session_state["towary"] = nowy_df
        st.session_state["licznik_operacji"] += 1
        nr_op = st.session_state["licznik_operacji"]

        st.session_state["ostatni_paragon"] = generuj_paragon(
            df_po_operacji=nowy_df,
            nr_operacji=nr_op,
            operacja=operacja,
            nazwa=towar,
            ilosc=int(ilosc),
        )
        prefiks = "PZ" if operacja == "Przyjęcie" else "WZ"
        st.session_state["ostatni_nazwa_pliku"] = f"paragon_{prefiks}_{nr_op:04d}.txt"

        st.success(komunikat)
    except ValueError as blad:
        st.error(str(blad))

# Sekcja pobierania paragonu dla ostatniej udanej operacji
if st.session_state["ostatni_paragon"] is not None:
    st.subheader("Paragon ostatniej operacji")
    with st.expander("Podgląd paragonu", expanded=False):
        st.code(st.session_state["ostatni_paragon"], language="text")

    st.download_button(
        label="Pobierz paragon (.txt)",
        data=st.session_state["ostatni_paragon"].encode("utf-8"),
        file_name=st.session_state["ostatni_nazwa_pliku"],
        mime="text/plain",
    )

# Aktualny stan magazynu pod formularzem
st.subheader("Aktualny stan magazynu")
st.metric("Łączna liczba sztuk", laczna_liczba_sztuk(st.session_state["towary"]))
st.dataframe(st.session_state["towary"], use_container_width=True, hide_index=True)
