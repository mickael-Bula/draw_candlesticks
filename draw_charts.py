import os
import mplfinance as mpf
import pandas_ta as ta
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine


def plot_chart(
        horizontal_lines: list,
        db_engine: Engine,
        table_name: str,
        period_calcul: str = "1y",
        period_affichage: str = "6M",
        save_path: str = None,
        chart_title: str = None
):
    """
    Génère un graphique de chandeliers en utilisant les données de la base de données.
    """
    print(f"Récupération des données depuis la table {table_name}...")

    def get_date_offset(period_str: str):
        unit = period_str[-1].lower()
        value = int(period_str[:-1])
        if unit == 'y':
            return pd.DateOffset(years=value)
        elif unit == 'm':
            return pd.DateOffset(months=value)
        else:
            return pd.to_timedelta(period_str)

    date_calcul = pd.to_datetime('today') - get_date_offset(period_calcul)
    date_affichage = pd.to_datetime('today') - get_date_offset(period_affichage)

    query = text(f"""
        SELECT * FROM "{table_name}"
        WHERE date >= :start_date
        ORDER BY date ASC
    """)

    with db_engine.connect() as conn:
        prices = pd.read_sql(query, conn, params={'start_date': date_calcul}, index_col='date', parse_dates=['date'])

    if prices.empty:
        print(f"Attention : La table {table_name} ne contient aucune donnée pour la période demandée.")
        return

    prices.columns = prices.columns.str.capitalize().str.replace('Adj_close', 'Adj Close')
    prices.index.name = "Date"

    if 'Volume' in prices.columns:
        prices['Volume'] = prices['Volume'].fillna(0)

    if len(prices) < 100:
        print(
            f"Attention : La table {table_name} ne contient pas assez de données "
            f"pour calculer les indicateurs. ({len(prices)} < 100). "
            f"Veuillez augmenter la période de calcul."
        )
        return

    prices['SMA_50'] = prices['Close'].rolling(window=50).mean()
    prices['SMA_100'] = prices['Close'].rolling(window=100).mean()

    bbands_df = ta.bbands(prices['Close'], length=20, std=2)
    if bbands_df is not None:
        prices['BBL_20_2.0'] = bbands_df['BBL_20_2.0']
        prices['BBM_20_2.0'] = bbands_df['BBM_20_2.0']
        prices['BBU_20_2.0'] = bbands_df['BBU_20_2.0']

    prices['RSI_14'] = ta.rsi(prices['Close'])

    prices_display = prices[prices.index >= date_affichage].dropna()

    if prices_display.empty:
        print(
            f"Attention : Le DataFrame pour l'affichage est vide après le calcul des indicateurs. "
            f"Veuillez ajuster la période d'affichage. "
        )
        return

    if '_hourly' in table_name:
        interval_deduit = '1h'
    elif '_weekly' in table_name:
        interval_deduit = '1wk'
    else:
        interval_deduit = '1d'

    show_volume = 'Volume' in prices_display.columns and interval_deduit != '1h'

    add_plot = []

    if 'SMA_50' in prices_display.columns:
        add_plot.append(mpf.make_addplot(prices_display['SMA_50'], panel=0, label='SMA 50'))
    if 'SMA_100' in prices_display.columns:
        add_plot.append(mpf.make_addplot(prices_display['SMA_100'], panel=0, label='SMA 100'))

    if 'BBL_20_2.0' in prices_display.columns:
        add_plot.extend([
            mpf.make_addplot(prices_display['BBL_20_2.0'], panel=0, color='cornflowerblue', linestyle='solid'),
            mpf.make_addplot(prices_display['BBM_20_2.0'], panel=0, color='cornflowerblue',
                             label='Bollinger Bands (20, 2)', linestyle='solid'),
            mpf.make_addplot(prices_display['BBU_20_2.0'], panel=0, color='cornflowerblue', linestyle='solid'),
        ])

    if 'RSI_14' in prices_display.columns:
        # Assurez-vous que l'indice de panneau est correct
        rsi_panel_index = 2 if show_volume else 1
        add_plot.append(mpf.make_addplot(prices_display['RSI_14'], panel=rsi_panel_index, ylabel='RSI', color='blue'))

    panel_ratios = [5]

    if show_volume:
        panel_ratios.append(1)

    if 'RSI_14' in prices_display.columns:
        panel_ratios.append(1)

    final_title = chart_title if chart_title else f"{table_name} ({interval_deduit})"
    fig, axes = mpf.plot(
        prices_display,
        type='candle',
        volume=show_volume,
        style='yahoo',
        title=final_title,
        addplot=add_plot,
        figratio=(15, 10),
        figscale=1.5,
        panel_ratios=panel_ratios,
        returnfig=True
    )

    last_rsi_series = prices_display.get('RSI_14', pd.Series(dtype='float64'))
    last_rsi_value = last_rsi_series.iloc[-1] if not last_rsi_series.empty else None

    if last_rsi_value is not None and not pd.isna(last_rsi_value):
        rsi_ax = None
        for ax in axes:
            if hasattr(ax, 'get_ylabel') and ax.get_ylabel() == 'RSI':
                rsi_ax = ax
                break

        if rsi_ax:
            # Définir les limites de l'axe Y du panneau RSI
            rsi_ax.set_ylim(0, 100)

            # Efface la légende générée par mplfinance pour le RSI
            if rsi_ax.legend_ is not None:
                rsi_ax.legend_.remove()

            # Utilisation de `text()` pour afficher la valeur en gras
            # Le positionnement `y` est ajusté de 1.0 à 0.95 pour ajouter une marge
            rsi_ax.text(
                1.0, 0.95,
                f'{last_rsi_value:.2f}',
                transform=rsi_ax.transAxes,
                ha='right',
                va='top',
                fontsize='x-small',
                weight='bold',
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="black", lw=1, alpha=0.8)
            )
            # Ajout les lignes horizontales au RSI pour les niveaux du surachat et de survente
            rsi_ax.axhline(y=30, color='red', linestyle='solid', linewidth=1)
            rsi_ax.axhline(y=70, color='red', linestyle='solid', linewidth=1)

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
