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

    if 'Volume' in prices.columns:
        prices['Volume'] = pd.to_numeric(prices['Volume'], errors='coerce').fillna(0)

    prices.dropna(inplace=True)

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

    prices_display = prices.last(period_affichage).copy().dropna()

    if prices_display.empty:
        print(
            f"Attention : Le DataFrame pour le ticker {ticker} et l'intervalle {interval} est vide après le calcul des indicateurs. Veuillez ajuster la période d'affichage.")
        return

    show_volume = 'Volume' in prices.columns and interval != '1h'
    if show_volume:
        plot_panel_ratios = (5, 1, 1, 1)
        rsi_panel_index = 2
        macd_panel_index = 3
    else:
        plot_panel_ratios = (5, 1, 1)
        rsi_panel_index = 1
        macd_panel_index = 2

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

    add_plot.extend([
        mpf.make_addplot(prices_display['RSI_14'], panel=rsi_panel_index, ylabel='RSI', color='blue')
    ])

    add_plot.extend([
        mpf.make_addplot(prices_display['MACD_line'], panel=macd_panel_index, ylabel='MACD', color='blue'),
        mpf.make_addplot(prices_display['MACDS_signal'], panel=macd_panel_index, color='red'),
        mpf.make_addplot(prices_display['MACDH_hist'], type='bar', panel=macd_panel_index, color='grey', alpha=0.5),
    ])

    final_title = chart_title if chart_title else f"{ticker} ({interval})"
    fig, axes = mpf.plot(
        prices_display,
        type='candle',
        volume=show_volume,
        style='yahoo',
        title=final_title,
        addplot=add_plot,
        figratio=(15, 10),
        figscale=1.5,
        panel_ratios=plot_panel_ratios,
        returnfig=True
    )

    last_rsi = prices_display['RSI_14'].iloc[-1]

    if not pd.isna(last_rsi) and axes and len(axes) > rsi_panel_index:
        rsi_ax = axes[rsi_panel_index]

        rsi_label = f"{last_rsi:.2f}"
        rsi_ax.annotate(rsi_label,
                        xy=(1, last_rsi),
                        xycoords=('axes fraction', 'data'),
                        fontsize=9,
                        ha='right',
                        va='center',
                        fontweight='bold')

    if horizontal_lines:
        main_ax = axes[0]
        for y, color, label in horizontal_lines:
            main_ax.axhline(y=y, color=color, linestyle="solid", linewidth=2, label=label)
        main_ax.legend()

    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path, bbox_inches="tight")
    else:
        mpf.show()
