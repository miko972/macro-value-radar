"""Interface Streamlit de MacroValue Radar."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analyzer import analyze_ticker, extract_tickers

st.set_page_config(page_title="MacroValue Radar", page_icon="📡", layout="wide")

PROMPT = """Agis comme un analyste des tendances sociétales. Pour la tendance [À PRÉCISER],
identifie les changements d'usages, les moteurs structurels et les risques.
Cartographie les entreprises cotées exposées, directement ou indirectement,
en distinguant exposition démontrée et hypothèse à vérifier. Fournis des sources
datées et les contre-arguments. Pour chaque entreprise, donne le symbole exact
Yahoo Finance entre crochets, par exemple [INGR] ou [TATE.L], avec sa place de
cotation. N'invente ni chiffres ni symboles et signale les incertitudes.
Ne formule pas de recommandation d'achat : propose une liste à approfondir."""

DEMO = """Tendance exploratoire : allulose, réduction du sucre et nutrition métabolique.
Les consommateurs recherchent des produits moins sucrés sans sacrifier le goût.
L'adoption de l'allulose dépend toutefois des autorisations locales, de son coût
et des capacités industrielles. Cette hypothèse doit être confrontée à des sources récentes.

• Ingredion [INGR] : ingrédients et reformulation ; vérifier le poids réel des édulcorants.
• Archer-Daniels-Midland [ADM] : ingrédients et nutrition ; exposition diversifiée,
  sans présumer d'une activité allulose significative.
• Tate & Lyle [TATE.L] : solutions de goût et de texture ; vérifier le portefeuille actuel.
• Dexcom [DXCM] : suivi continu du glucose, exposition indirecte à la santé métabolique.
• Novo Nordisk [NVO] : traitements du diabète et de l'obésité, exposition indirecte ;
  concurrence, remboursement et réglementation constituent des risques majeurs.

Exemple pédagogique, sans chiffres de marché préchargés : les données seront
récupérées sur Yahoo Finance. Aucun lien causal avec les performances boursières
n'est établi. Vérifier les publications des entreprises et les autorisations sanitaires.
"""


@st.cache_data(ttl=3600, max_entries=200, show_spinner=False)
def cached_analysis(symbol):
    return analyze_ticker(symbol)


def load_demo():
    st.session_state.radar = DEMO
    st.session_state.manual = ""
    st.session_state.replace = False
    st.session_state.pop("results", None)


def fmt(value, suffix="", percent=False):
    return "—" if value is None else f"{value * 100 if percent else value:,.2f}{suffix}".replace(",", " ")


with st.sidebar:
    st.title("📡 MacroValue Radar")
    st.markdown("**1. Radar Sociétal** → repérer les usages émergents.\n\n"
                "**2. Filtre Buffett** → comparer qualité et valorisation.\n\n"
                "**3. Timing Mathématique** → observer RSI et MM200.")
    st.divider()
    st.subheader("Prompt Radar")
    st.caption("Copiez ce prompt dans ChatGPT, puis collez sa réponse ici.")
    st.code(PROMPT, language=None, wrap_lines=True)
    st.button("Charger une démo (Tendance Allulose & Nutrition)", on_click=load_demo, width="stretch")
    st.caption("Données Yahoo Finance · cache de 1 heure · aucune clé API nécessaire.")

st.title("MacroValue Radar")
st.markdown("### Des tendances de société aux entreprises à étudier")
st.caption("Un radar de recherche fondé sur la rentabilité, la solidité et le prix payé.")
st.text_area("Résultat du Prompt Radar", key="radar", height=240,
             placeholder="Collez une analyse contenant des symboles comme [INGR], [ADM]…")
st.text_input("Tickers manuels (facultatif, séparés par des virgules)", key="manual", placeholder="INGR, ADM, TATE.L")
st.checkbox("Remplacer les tickers du texte par la liste manuelle", key="replace")
if st.button("Lancer l'analyse Buffett & Technique", type="primary", width="stretch"):
    symbols = extract_tickers(st.session_state.radar, st.session_state.manual, st.session_state.replace)
    if not symbols:
        st.warning("Aucun ticker reconnu. Utilisez [TICKER] ou une liste séparée par des virgules.")
    elif len(symbols) > 25:
        st.warning("Limitez chaque analyse à 25 tickers pour préserver la disponibilité du service.")
    else:
        results = []
        progress = st.progress(0, text="Connexion à Yahoo Finance…")
        for index, symbol in enumerate(symbols):
            try:
                result = cached_analysis(symbol)
            except Exception:
                result = {"ticker": symbol, "error": "Service temporairement indisponible. Réessayez plus tard."}
            results.append(result)
            progress.progress((index + 1) / len(symbols), text=f"{symbol} · {index + 1}/{len(symbols)}")
        progress.empty()
        st.session_state.results = results
        st.session_state.analyzed_symbols = symbols

if "results" in st.session_state:
    st.caption("Résultats de : " + ", ".join(st.session_state.analyzed_symbols) + ". Relancez après toute modification des entrées.")
    valid = sorted([r for r in st.session_state.results if "error" not in r], key=lambda r: r["score"], reverse=True)
    for result in st.session_state.results:
        if "error" in result:
            st.warning(f"{result['ticker']} : {result['error']}")
    if valid:
        best = valid[0]
        opportunities = [r for r in valid if r["timing"] == "Zone d'opportunité"]
        a, b, c = st.columns(3)
        a.metric("Meilleur Score Buffett", f"{best['score']:.1f} / 100", best["ticker"], delta_color="off")
        b.metric("Opportunités techniques détectées", len(opportunities))
        c.metric("Entreprises analysées", len(valid))
        st.caption("Un score incomplet peut être sous-estimé. Une zone technique ne prédit pas un rendement.")
        rows = [{"Ticker": r["ticker"], "Entreprise": r["name"], "Secteur": r["sector"], "Place": r["exchange"],
                 "Prix": r["price"], "Devise": r["currency"], "Score Buffett": r["score"], "Couverture (%)": r["coverage"],
                 "PER": r["pe"], "ROE (%)": None if r["roe"] is None else r["roe"] * 100,
                 "Marge (%)": None if r["margin"] is None else r["margin"] * 100, "Dette/FP (%)": r["debt"],
                 "FCF": r["fcf"], "Devise FCF": r["financial_currency"], "MM200": r["mm200"],
                 "Écart MM200 (%)": r["distance"], "RSI 14": r["rsi"], "Timing": r["timing"]} for r in valid]
        st.subheader("Comparaison fondamentale et technique")
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                     column_config={"Score Buffett": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f"),
                                    "RSI 14": st.column_config.NumberColumn(format="%.1f"),
                                    "Prix": st.column_config.NumberColumn(format="%.2f"),
                                    "Écart MM200 (%)": st.column_config.NumberColumn(format="%.2f")})
        points = pd.DataFrame([{"Ticker": r["ticker"], "Score Buffett": r["score"], "Timing (100 − RSI)": 100 - r["rsi"],
                               "Statut": r["timing"], "Couverture (%)": r["coverage"]} for r in valid if r["rsi"] is not None])
        if not points.empty:
            fig = px.scatter(points, x="Score Buffett", y="Timing (100 − RSI)", color="Statut", text="Ticker",
                             hover_data=["Couverture (%)"], range_x=[-3, 103], range_y=[-3, 103],
                             color_discrete_map={"Zone d'opportunité": "#059669", "Neutre": "#64748b", "Surchauffe": "#e45756"})
            fig.update_traces(marker_size=14, textposition="top center")
            fig.update_layout(template="plotly_white", height=450)
            st.plotly_chart(fig, width="stretch")
            st.caption("Axe vertical = 100 − RSI : plus haut signifie un RSI plus bas, sans estimation de potentiel de hausse. Le statut tient aussi compte de la MM200.")
        else:
            st.info("Aucun RSI disponible pour le graphique comparatif.")
        for r in valid:
            with st.expander(f"{r['ticker']} · {r['name']} · {r['score']:.1f}/100 · {r['timing']}"):
                st.caption(f"{r['sector']} · {r['exchange']} · Récupération : {r['fetched_at']}")
                for warning in r["warnings"]:
                    st.warning(warning)
                cols = st.columns(4)
                cols[0].metric(f"Prix ({r['currency']})", fmt(r["price"]))
                cols[1].metric("ROE", fmt(r["roe"], " %", True))
                cols[2].metric("Marge opérationnelle", fmt(r["margin"], " %", True))
                cols[3].metric("PER", fmt(r["pe"]))
                st.write(f"**Dette / capitaux propres :** {fmt(r['debt'], ' %')} · **Free cash flow :** {fmt(r['fcf'])} {r['financial_currency']}")
                st.write(f"**MM200 :** {fmt(r['mm200'])} · **Écart :** {fmt(r['distance'], ' %')} · **RSI 14 :** {fmt(r['rsi'])}")
                st.caption(f"RSI et MM200 à la clôture du {r['price_date'] or 'date inconnue'}. Écart calculé au prix courant Yahoo, ou à la clôture si absent ; ces observations peuvent être décalées.")
                st.dataframe(pd.DataFrame(r["parts"].items(), columns=["Critère", "Points"]), hide_index=True, width="stretch")
                if not r["history"].empty:
                    hist = r["history"]
                    chart = go.Figure()
                    chart.add_trace(go.Scatter(x=hist.index, y=hist["Close"], name="Clôture", line_color="#2563eb"))
                    chart.add_trace(go.Scatter(x=hist.index, y=hist["MM200"], name="MM200", line=dict(color="#f59e0b", dash="dash")))
                    chart.update_layout(template="plotly_white", height=350, yaxis_title=r["currency"], hovermode="x unified", margin=dict(t=20))
                    st.plotly_chart(chart, width="stretch", key=f"history_{r['ticker']}")
                    st.caption("Clôtures non ajustées des dividendes ; les opérations sur titres peuvent affecter les indicateurs.")
    else:
        st.error("Aucune donnée exploitable. Vérifiez les symboles ou réessayez ultérieurement.")

with st.expander("Comprendre les règles du radar"):
    st.markdown("""- **ROE : 30 points**, progression linéaire de 0 à 15 %, puis plafond.
- **Marge : 20 points**, progression linéaire de 0 à 15 %, puis plafond.
- **Dette/FP : 25 points** sous 80 %, puis décroissance linéaire jusqu'à zéro à 200 %. Un ratio négatif reçoit zéro.
- **PER : 25 points** entre 5 et 22 inclus, zéro ailleurs.
- **Données absentes : zéro point**, sans renormalisation ; la couverture pondérée est affichée.
- **Timing :** surchauffe si RSI > 70 (prioritaire) ; sinon opportunité si RSI < 45 ou prix ≤ MM200 × 1,03 ; sinon neutre. Sans indicateurs : indisponible.

Ce filtre simplifié inspiré de l'investissement value n'est pas une méthode officielle de Warren Buffett.
Il ne mesure ni le moat, ni la qualité du management, ni la valeur intrinsèque. Les comparaisons sectorielles,
notamment banques et assurances, demandent une analyse adaptée. Outil pédagogique d'aide à la recherche,
sans conseil d'investissement personnalisé. Les données Yahoo peuvent être retardées ou incomplètes.""")
