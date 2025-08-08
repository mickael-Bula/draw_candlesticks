from database import get_db_engine
from draw_charts import plot_chart


def main() -> None:
    """
    Fonction principale pour charger les données depuis la base.
    """
    db_engine = get_db_engine()

    # Les valeurs horizontal_lines seront récupérées depuis la BDD
    horizontal_lines = [
        (7900, 'red', 'LAST HIGH'),
        (7400, 'black', 'BUY LIMIT'),
    ]

    # Horaire : deux dernières semaines
    plot_chart(
        horizontal_lines,
        db_engine=db_engine,
        table_name="cac_hourly",
        period_calcul="1M",  # Calcule les indicateurs sur 1 mois
        period_affichage="15D",  # Affiche les deux dernières semaines
        save_path="images/fchi_hourly.png",
        chart_title="CAC40 (Horaire)"
    )

    # Quotidien : dernière année
    plot_chart(
        horizontal_lines,
        db_engine=db_engine,
        table_name="cac_daily",
        period_calcul="9M",
        period_affichage="6M",  # N'affiche que les 6 derniers mois
        save_path="images/fchi_daily.png",
        chart_title="CAC40 (Quotidien)"
    )

    # Hebdomadaire : 5 ans
    plot_chart(
        horizontal_lines,
        db_engine=db_engine,
        table_name="cac_weekly",
        period_calcul="5y",     # Période longue permettant de calculer la moyenne mobile 100
        period_affichage="3Y",  # N'affiche que les 3 dernières années (format pandas)
        save_path="images/fchi_weekly.png",
        chart_title="CAC40 (Hebdomadaire)"
    )


if __name__ == "__main__":
    main()
