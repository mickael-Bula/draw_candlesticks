from draw_charts import plot_chart

if __name__ == "__main__":
    ticker = "^FCHI"

    # Les valeurs horizontal_lines seront récupérées depuis la BDD
    horizontal_lines = [
        (7900, 'red', 'LAST HIGH'),
        (7400, 'black', 'BUY LIMIT'),
    ]

    # Horaire : deux dernières semaines
    plot_chart(
        ticker,
        horizontal_lines,
        period_calcul="1mo",  # Calcule les indicateurs sur 1 mois
        period_affichage="15D",  # Affiche les deux dernières semaines
        interval="1h",
        save_path="images/fchi_hourly.png",
        chart_title="CAC40 (Horaire)"
    )

    # Quotidien : dernière année
    plot_chart(
        ticker,
        horizontal_lines,
        period_calcul="9mo",
        period_affichage="6M",  # N'affiche que les 6 derniers mois
        interval="1d",
        save_path="images/fchi_daily.png",
        chart_title="CAC40 (Quotidien)"
    )

    # Hebdomadaire : 5 ans
    plot_chart(
        ticker,
        horizontal_lines,
        period_calcul="5y",     # Période longue permettant de calculer la moyenne mobile 100
        period_affichage="3Y",  # N'affiche que les 3 dernières années (format pandas)
        interval="1wk",
        save_path="images/fchi_weekly.png",
        chart_title = "CAC40 (Hebdomadaire)"
    )
