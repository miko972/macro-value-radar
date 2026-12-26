"""Données Yahoo Finance et heuristiques transparentes de MacroValue Radar."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf

TICKER_PATTERN = r"[A-Z0-9^][A-Z0-9.^=\-]{0,19}"


def extract_tickers(text: str, manual: str = "", replace: bool = False) -> list[str]:
    """Fusion ordonnée sans doublons ; le mode replace ignore le texte radar."""
    found = [] if replace else re.findall(r"\[(" + TICKER_PATTERN + r")\]", text.upper())
    found += [part.strip().upper() for part in manual.split(",") if part.strip()]
    return list(dict.fromkeys(t for t in found if re.fullmatch(TICKER_PATTERN, t)))


def number(value: Any) -> float | None:
    try:
        result = float(value)
        return result if np.isfinite(result) else None
    except (TypeError, ValueError, OverflowError):
        return None


def buffett_score(info: dict) -> tuple[float, dict, float]:
    """Les données absentes valent zéro ; aucune renormalisation trompeuse."""
    roe, margin, debt, pe = [number(info.get(k)) for k in
                             ("returnOnEquity", "operatingMargins", "debtToEquity", "trailingPE")]
    parts = {
        "Rentabilité /30": 0 if roe is None else 30 * np.clip(roe / .15, 0, 1),
        "Marges /20": 0 if margin is None else 20 * np.clip(margin / .15, 0, 1),
        "Solidité /25": 0 if debt is None or debt < 0 else 25 * (1 if debt < 80 else np.clip((200 - debt) / 120, 0, 1)),
        "Valorisation /25": 25 if pe is not None and 5 <= pe <= 22 else 0,
    }
    coverage = sum(weight for value, weight in zip((roe, margin, debt, pe), (30, 20, 25, 25)) if value is not None)
    return round(float(sum(parts.values())), 1), {k: round(float(v), 1) for k, v in parts.items()}, coverage


def technical_indicators(history: pd.DataFrame) -> pd.DataFrame:
    data = history.copy()
    close = pd.to_numeric(data["Close"], errors="coerce")
    data["MM200"] = close.rolling(200, min_periods=200).mean()
    delta = close.diff()
    gains, losses = delta.clip(lower=0), -delta.clip(upper=0)
    # Wilder : moyenne initiale sur 14 variations, puis récurrence alpha=1/14.
    rsi = pd.Series(np.nan, index=close.index, dtype=float)
    if len(close) > 14:
        gain, loss = gains.iloc[1:15].mean(), losses.iloc[1:15].mean()
        for i in range(14, len(close)):
            if i > 14:
                gain = (gain * 13 + gains.iloc[i]) / 14
                loss = (loss * 13 + losses.iloc[i]) / 14
            rsi.iloc[i] = 50 if gain == loss == 0 else (100 if loss == 0 else 100 - 100 / (1 + gain / loss))
    data["RSI"] = rsi
    return data


def timing_status(rsi: float | None, distance: float | None) -> str:
    if rsi is not None and rsi > 70:
        return "Surchauffe"
    if (rsi is not None and rsi < 45) or (distance is not None and distance <= 3):
        return "Zone d'opportunité"
    return "Neutre" if rsi is not None or distance is not None else "Indisponible"


def analyze_ticker(symbol: str) -> dict:
    warnings = []
    info, history = {}, pd.DataFrame()
    try:
        ticker = yf.Ticker(symbol)
    except Exception:
        return {"ticker": symbol, "error": "Impossible d'initialiser ce symbole."}
    try:
        info = ticker.get_info() or {}
    except Exception:
        warnings.append("Fondamentaux indisponibles : service Yahoo inaccessible ou symbole invalide.")
    try:
        # Amorçage de la MM200 avant la fenêtre affichée de 12 mois.
        history = ticker.history(period="2y", interval="1d", auto_adjust=False, timeout=15)
        if not history.empty and "Close" in history:
            history = history.loc[~history.index.duplicated()].sort_index()
            history["Close"] = pd.to_numeric(history["Close"], errors="coerce")
            history = history.dropna(subset=["Close"])
            history = technical_indicators(history)
            history = history.loc[history.index >= history.index.max() - pd.DateOffset(years=1)]
        else:
            history = pd.DataFrame()
    except Exception:
        history = pd.DataFrame()
    if history.empty:
        warnings.append("Historique indisponible ; indicateurs techniques non calculables.")
    keys = ("shortName", "longName", "trailingPE", "returnOnEquity", "operatingMargins", "freeCashflow", "currentPrice", "regularMarketPrice")
    if history.empty and not any(info.get(k) is not None for k in keys):
        return {"ticker": symbol, "error": "Aucune donnée exploitable : symbole invalide, retiré ou service indisponible."}
    score, parts, coverage = buffett_score(info)
    if coverage < 100:
        warnings.append(f"Couverture du score : {coverage:.0f} %. Les critères absents reçoivent zéro point.")
    # RSI sur clôtures ; écart calculé avec le prix courant, sinon dernière clôture.
    close = number(history["Close"].iloc[-1]) if not history.empty else None
    mm = number(history["MM200"].iloc[-1]) if not history.empty else None
    rsi = number(history["RSI"].iloc[-1]) if not history.empty else None
    price = number(info.get("currentPrice")) or number(info.get("regularMarketPrice")) or close
    distance = (price / mm - 1) * 100 if price is not None and mm is not None and mm > 0 else None
    return dict(ticker=symbol, name=info.get("longName") or info.get("shortName") or symbol,
                sector=info.get("sector") or "Non renseigné", exchange=info.get("fullExchangeName") or info.get("exchange") or "—",
                currency=info.get("currency") or "—", price=price, pe=number(info.get("trailingPE")),
                roe=number(info.get("returnOnEquity")), margin=number(info.get("operatingMargins")),
                fcf=number(info.get("freeCashflow")), debt=number(info.get("debtToEquity")),
                financial_currency=info.get("financialCurrency") or "—", score=score, parts=parts, coverage=coverage,
                close=close, mm200=mm, rsi=rsi, distance=distance, timing=timing_status(rsi, distance),
                history=history, warnings=warnings,
                price_date=str(history.index[-1].date()) if not history.empty else None,
                fetched_at=datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC"))
