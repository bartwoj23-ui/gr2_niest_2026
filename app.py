import streamlit as st
from magazyn import generuj_towary, laczna_liczba_sztuk, przyjecie, wydanie

st.set_page_config(
    page_title="Magazyn spożywczy — Etap 1",
    page_icon="📦",
    layout="centered",
)

st.title("Magazyn spożywczy — obsługa przyjęć i wydań")
st.caption("Etap 1: dane wyłącznie w pamięci sesji (bez zapisu do pliku i bazy danych).")

# Generujemy dane tylko raz na daną sesję użytkownika
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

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
        towar = st.text_input("Towar", placeholder="np. Herbata czarna ekspresowa (100 szt.)")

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
            st.session_state["towary"] = przyjecie(
                st.session_state["towary"], towar, int(ilosc)
            )
            st.success(f"Przyjęto {int(ilosc)} szt. towaru: {towar.strip()}.")
        else:
            st.session_state["towary"] = wydanie(
                st.session_state["towary"], towar, int(ilosc)
            )
            st.success(f"Wydano {int(ilosc)} szt. towaru: {towar.strip()}.")
    except ValueError as blad:
        st.error(str(blad))

# Aktualny stan magazynu pod formularzem
st.subheader("Aktualny stan magazynu")
st.metric("Łączna liczba sztuk", laczna_liczba_sztuk(st.session_state["towary"]))
st.dataframe(st.session_state["towary"], use_container_width=True, hide_index=True)
