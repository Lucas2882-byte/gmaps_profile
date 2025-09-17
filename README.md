# Détecteur de *profil limité* — Google Maps (Streamlit)

Cette app Streamlit analyse une URL _contrib/.../reviews_ d'un profil Google Maps et tente d'indiquer si le compte est en **mode profil limité** (accès restreint / contributions non publiques).

## 🚀 Lancer localement

```bash
pip install -r requirements.txt
streamlit run app.py
```

Puis ouvrez le lien local fourni par Streamlit.

## 🧠 Comment ça marche

- Télécharge la page avec des en-têtes réalistes (User-Agent, Accept-Language).
- Cherche des **mots‑clés** indicatifs (FR/EN) dans le texte (« profil limité », « restricted profile », …).
- Prend en compte le code HTTP (404/410 ⇒ plutôt limité) et quelques signaux faibles d’un profil normal (présence d’« avis », « reviews », « photos »).
- Renvoie un **statut**: *Profil limité (probable)*, *Profil non limité (probable)*, ou *Statut inconnu* avec une **explication** et un **extrait** s’il y a correspondance.

> ⚠️ **Limites**: Google peut modifier le HTML/les libellés à tout moment, ou renvoyer des pages de consentement selon la région. Le résultat est **indicatif** — vérifiez toujours manuellement.

## 🧪 Tests rapides

Vous pouvez ajouter des échantillons HTML sous `tests/fixtures/` et écrire des tests unitaires simples pour `detector.analyze_profile`.

## 📦 Déploiement sur Streamlit Community Cloud

1. Créez un dépôt GitHub, envoyez ces fichiers (`app.py`, `detector.py`, `requirements.txt`, `README.md`).
2. Allez sur [share.streamlit.io](https://share.streamlit.io) et **New app**.
3. Sélectionnez le dépôt, branche et chemin `app.py`.
4. Déployez.

## 🔗 Exemple d’URL attendue

- `https://www.google.com/maps/contrib/XXXXXXXXXXXXXX/reviews`
- Vous pouvez inclure les paramètres `@lat,lng,zoom` — ils seront ignorés.
