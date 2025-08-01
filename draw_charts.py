import yfinance as yf
import pandas as pd
import numpy as np
import os
import mplfinance as mpf
import pandas_ta as ta


def plot_chart(
        ticker: str,
        horizontal_lines: list,
        period_calcul: str = "1y",
        period_affichage: str = "6M",
        interval: str = "1d",
        save_path: str = None,
        chart_title: str = None
):
    """
    Génère un graphique de chandeliers avec des indicateurs.
    Calcule les indicateurs sur une période plus longue pour éviter les données NaN.

    Args:
        ticker (str): Symbole du ticker boursier (ex: "FCHI.PA").
        horizontal_lines (list): Liste de tuples (valeur, couleur, étiquette) pour les lignes horizontales.
        period_calcul (str): Période de l'historique des données pour le calcul (ex: "1y").
        period_affichage (str): Période du graphique à afficher (ex: "6M").
        interval (str): Intervalle des bougies (ex: "1wk").
        save_path (str, optional): Chemin pour sauvegarder l'image. Si None, le graphique s'affiche.
        chart_title (str, optional): Titre personnalisé du graphique.
    """
    # Téléchargement des données sur la période de calcul complète
    prices = yf.download(ticker, period=period_calcul, interval=interval, group_by="ticker", auto_adjust=False)

    if isinstance(prices.columns, pd.MultiIndex):
        try:
            prices = prices[ticker]
        except KeyError:
            prices.columns = prices.columns.swaplevel(0, 1)
            prices = prices[ticker]

    if 'Adj Close' in prices.columns:
        prices = prices.drop(columns=['Adj Close'])

    expected_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
    prices = prices[[col for col in expected_cols if col in prices.columns]]
    prices.dropna(inplace=True)

    # --- AJOUT DES INDICATEURS SUR LA PÉRIODE COMPLÈTE ---
    prices['SMA_50'] = prices['Close'].rolling(window=50).mean()
    prices['SMA_100'] = prices['Close'].rolling(window=100).mean()

    bbands_df = ta.bbands(prices['Close'], length=20, std=2)
    prices['BBL_20_2.0'] = bbands_df['BBL_20_2.0']
    prices['BBM_20_2.0'] = bbands_df['BBM_20_2.0']
    prices['BBU_20_2.0'] = bbands_df['BBU_20_2.0']

    prices['RSI_14'] = ta.rsi(prices['Close'])
    macd_df = ta.macd(prices['Close'])
    prices['MACD_line'] = macd_df['MACD_12_26_9']
    prices['MACDH_hist'] = macd_df['MACDh_12_26_9']
    prices['MACDS_signal'] = macd_df['MACDs_12_26_9']

    # --- PRÉPARATION DU DATAFRAME POUR L'AFFICHAGE ---
    prices_display = prices.last(period_affichage).copy().dropna()

    # Création de la liste d'indicateurs pour le tracé
    add_plot = [
        mpf.make_addplot(prices_display['SMA_50'], label='SMA 50'),
        mpf.make_addplot(prices_display['SMA_100'], label='SMA 100'),
    ]

    add_plot.extend([
        mpf.make_addplot(prices_display['BBL_20_2.0'], color='cornflowerblue', linestyle='solid'),
        mpf.make_addplot(prices_display['BBM_20_2.0'], color='cornflowerblue', label='Bollinger Bands (20, 2)',
                         linestyle='solid'),
        mpf.make_addplot(prices_display['BBU_20_2.0'], color='cornflowerblue', linestyle='solid'),
    ])

    # Le RSI et les lignes du MACD sont maintenant les seuls éléments de ce bloc
    add_plot.extend([
        mpf.make_addplot(prices_display['RSI_14'], panel=2, ylabel='RSI'),
        mpf.make_addplot(prices_display['MACD_line'], panel=3, ylabel='MACD', color='blue'),
        mpf.make_addplot(prices_display['MACDS_signal'], panel=3, color='red'),
        mpf.make_addplot(prices_display['MACDH_hist'], type='bar', panel=3, color='grey', alpha=0.5),
    ])

    # Tracé du graphique
    final_title = chart_title if chart_title else f"{ticker} ({interval})"
    fig, axes = mpf.plot(
        prices_display,
        type='candle',
        volume=True,
        style='yahoo',
        title=final_title,
        addplot=add_plot,
        figratio=(15, 10),
        figscale=1.5,
        panel_ratios=(5, 1, 1, 1),
        returnfig=True
    )

    # --- AJOUT DE LA VALEUR DU RSI, FIX DE L'AXE Y ET LIGNES HORIZONTALES ---
    last_rsi = prices_display['RSI_14'].iloc[-1]

    rsi_ax = None
    if axes:
        for ax in axes:
            if ax and ax.get_ylabel() == 'RSI':
                rsi_ax = ax
                break

    if not pd.isna(last_rsi) and rsi_ax:
        # Fix de l'axe Y et des graduations pour le RSI
        rsi_ax.set_ylim(0, 100)
        rsi_ax.set_yticks([0, 30, 50, 70, 100])

        # Dessin des lignes horizontales directement sur l'axe du RSI
        rsi_ax.axhline(70, color='red', linestyle='solid')
        rsi_ax.axhline(30, color='green', linestyle='solid')

        rsi_label = f"{last_rsi:.2f}"
        rsi_ax.annotate(rsi_label,
                        xy=(1, last_rsi),
                        xycoords=('axes fraction', 'data'),
                        fontsize=9,
                        ha='right',
                        va='center',
                        fontweight='bold')

    # --- AJOUT DES LIGNES HORIZONTALES SUR LE GRAPHIQUE PRINCIPAL ---
    if horizontal_lines:
        main_ax = axes[0]
        for y, color, label in horizontal_lines:
            main_ax.axhline(y=y, color=color, linestyle="solid", linewidth=1, label=label)
        main_ax.legend()

    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path, bbox_inches="tight")
    else:
        mpf.show()
