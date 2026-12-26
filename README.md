# MacroValue Radar

Application web française de recherche boursière : **Radar Sociétal → Filtre Buffett → Timing Mathématique**. Le texte de ChatGPT sert à identifier des entreprises ; les chiffres proviennent de Yahoo Finance, sans clé API.

## Arborescence

```text
MacroValue-Radar/
├── app.py             # Interface Streamlit, cache et graphiques Plotly
├── analyzer.py        # Extraction, collecte, score et indicateurs
├── requirements.txt   # Dépendances directes épinglées
└── README.md
```

## Lancer localement

Python **3.11 ou 3.12** recommandé. Depuis ce dossier :

```bash
python -m venv .venv
```

Activation sous Windows PowerShell :

```powershell
.venv\Scripts\Activate.ps1
```

Activation sous macOS / Linux :

```bash
source .venv/bin/activate
```

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Déployer sur Streamlit Community Cloud

1. Déposer ces quatre fichiers à la racine d'un dépôt GitHub.
2. Se connecter à [Streamlit Community Cloud](https://share.streamlit.io/) et créer une application depuis ce dépôt.
3. Choisir la branche et `app.py` comme fichier principal, puis Python 3.11 ou 3.12 dans les paramètres avancés.
4. Déployer : `requirements.txt` est installé automatiquement. Aucun secret nécessaire.

L'accès sortant à Yahoo Finance est nécessaire. Une panne, une limitation de débit ou un symbole retiré produit un avertissement par entreprise. Le cache Streamlit dure une heure et peut être vidé depuis le menu de l'application. Ne pas utiliser cette source comme flux de cotation garanti.

## Utilisation

Copier le Prompt Radar depuis la barre latérale, préciser une tendance dans ChatGPT et coller sa réponse. Les symboles entre crochets sont extraits et dédupliqués. La liste manuelle ajoute des symboles ; cocher « Remplacer » pour ignorer ceux du texte. Les formats comme `TATE.L`, `BRK-B` ou `0700.HK` sont acceptés, sans garantir leur existence. Les entrées mal formées sont ignorées. Limite : 25 symboles par analyse.

Le bouton de démonstration préremplit une hypothèse pédagogique allulose / nutrition avec `[INGR]`, `[ADM]`, `[TATE.L]`, `[DXCM]`, `[NVO]`. Cliquer ensuite sur le bouton d'analyse : **la démo nécessite Internet** et n'invente aucune donnée fondamentale. Les expositions indirectes ne prouvent pas un bénéfice économique lié à l'allulose.

## Méthodologie explicite

| Critère | Maximum | Règle |
|---|---:|---|
| ROE | 30 | `30 × clip(ROE / 0,15, 0, 1)` |
| Marge opérationnelle | 20 | `20 × clip(marge / 0,15, 0, 1)` |
| Dette / capitaux propres | 25 | 25 sous 80 %, puis linéaire jusqu'à 0 à 200 % ; négatif : 0 |
| PER historique | 25 | 25 entre 5 et 22 inclus ; 0 ailleurs |

Les valeurs ROE et marge Yahoo sont des fractions (0,15 = 15 %), alors que `debtToEquity` est déjà en pourcentage (80 = 80 %). Donnée absente : zéro point, sans renormalisation ; la couverture indique la somme des poids disponibles. Un score partiel n'est pas directement comparable à un score complet. Le FCF est affiché dans `financialCurrency`, parfois différente de la devise du cours. Un PER très bas n'est pas automatiquement attractif.

Deux ans de clôtures quotidiennes sont demandés pour amorcer la MM200 ; seuls les douze derniers mois disponibles sont affichés. MM200 = moyenne de 200 séances complètes. RSI 14 = lissage de Wilder, initialisé sur 14 variations ; série plate : 50, sans perte : 100. Historique insuffisant : indicateur absent. Les cours ne sont pas ajustés des dividendes (`auto_adjust=False`).

Le RSI et la MM200 utilisent la **dernière clôture disponible**. L'écart vaut `(prix courant / MM200 − 1) × 100`, avec repli sur la dernière clôture si le prix courant manque. Les dates d'observation peuvent donc différer ; le prix Yahoo n'est pas un flux temps réel garanti.

1. RSI > 70 : **Surchauffe**, prioritaire.
2. Sinon RSI < 45 **ou** prix au-dessous de / jusqu'à 3 % au-dessus de la MM200 : **Zone d'opportunité**.
3. Sinon : **Neutre** ; aucun indicateur : **Indisponible**.

Le graphique comparatif représente le score contre **100 − RSI**, un indicateur de timing, sans prévision de rendement. Une forte baisse peut signaler une détérioration durable de l'entreprise.

## Limites et données

Ce score simplifié n'est pas une méthode officielle de Warren Buffett et ne calcule pas de valeur intrinsèque. Il ne remplace pas l'étude des comptes, de la concurrence, du management et des risques. Les ratios de secteurs différents, surtout financiers, sont difficilement comparables. Données susceptibles d'être retardées, incomplètes ou affectées par des opérations sur titres. Vérifier les unités de cotation (par exemple GBp) et les publications originales. Aucun conseil d'investissement personnalisé.

Consulter les conditions Yahoo Finance et [yfinance](https://ranaroussi.github.io/yfinance/) avant toute utilisation commerciale. Documentation de l'interface : [Streamlit](https://docs.streamlit.io/develop/api-reference/data/st.dataframe).
