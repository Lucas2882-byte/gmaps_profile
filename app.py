import streamlit as st
from detector import analyze_profile, pretty_result

st.set_page_config(page_title="Google Maps: Profil limité ?",
                   page_icon="🗺️",
                   layout="centered")

st.title("🗺️ Détecteur de profil limité — Google Maps")
st.write(
    "Collez l'URL d'un profil contributeur Google Maps (page d’avis). "
    "L’application tente de déterminer si le compte est en **mode profil limité**."
)

example = "https://www.google.com/maps/contrib/111880575266081835425/reviews"
url = st.text_input("URL du profil (contrib/.../reviews)", value="", placeholder=example)

col1, col2 = st.columns([1,1])
with col1:
    hl = st.selectbox("Langue préférée pour l'analyse (en-tête HTTP Accept-Language)",
                      ["fr-FR,fr;q=0.9", "en-US,en;q=0.9", "auto"], index=0)
with col2:
    timeout = st.number_input("Délai réseau (s)", min_value=3, max_value=30, value=10, step=1)

if st.button("Analyser", type="primary"):
    if not url.strip():
        st.error("Veuillez renseigner une URL.")
        st.stop()
    with st.spinner("Analyse en cours…"):
        result = analyze_profile(url.strip(), accept_language=None if hl == "auto" else hl, timeout=timeout)
    st.success("Analyse terminée")
    st.markdown(pretty_result(result), unsafe_allow_html=True)
    st.download_button("Télécharger le rapport JSON",
                       data=json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8"),
                       file_name="rapport_profil_google_maps.json",
                       mime="application/json")

st.markdown("---")
with st.expander("💡 Conseils / limites"):
    st.markdown("""
- Google peut afficher des pages de **consentement** ou des versions différentes selon la région. 
  Dans ce cas, réessayez avec l’option de langue *fr-FR* ou *en-US*.
- La détection repose sur des **heuristiques** (mots-clés comme « profil limité », « restricted profile », etc.).
  Google peut changer son HTML à tout moment — vérifiez toujours le résultat humainement.
- Vous pouvez coller une URL *contrib/.../reviews* **avec** ou **sans** paramètres (`@lat,lng,zoom…`).
- Si l’analyse retourne *Inconnu*, utilisez le **panneau « Détails »** pour inspecter le titre/texte.
    """)
