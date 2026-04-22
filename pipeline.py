import pandas as pd
import os

def run_pipeline(wb_file, fao_file):
    print("Pipeline started...")

    # ======================
    # LOAD DATA
    # ======================
    wb = pd.read_csv(wb_file)
    fao = pd.read_csv(fao_file)

    print("Loaded world_bank rows:", len(wb))
    print("Loaded fao rows:", len(fao))

    # ======================
    # CLEAN COLUMN NAMES
    # ======================
    wb.columns = [col.lower().strip() for col in wb.columns]
    fao.columns = [col.lower().strip() for col in fao.columns]

    print("WB columns after cleaning:", wb.columns.tolist())

    # ======================
    # UNIVERSAL COLUMN MAPPING
    # ======================
    def map_column(df, possible_names):
        for name in possible_names:
            if name in df.columns:
                return name
        return None

    # WB mapping
    price_col_wb = map_column(wb, ["price", "value", "rate"])
    date_col_wb = map_column(wb, ["date", "year", "time"])
    commodity_col_wb = map_column(wb, ["commodity", "item", "product"])

    # FAO mapping
    price_col_fao = map_column(fao, ["price", "value", "rate"])
    date_col_fao = map_column(fao, ["date", "year", "time"])
    commodity_col_fao = map_column(fao, ["commodity", "item", "product"])

    # ======================
    # VALIDATION
    # ======================
    if price_col_wb is None or date_col_wb is None:
        raise ValueError("WB dataset missing required columns")

    if price_col_fao is None or date_col_fao is None:
        raise ValueError("FAO dataset missing required columns")

    # ======================
    # RENAME TO STANDARD
    # ======================
    wb = wb.rename(columns={
        price_col_wb: "price",
        date_col_wb: "date"
    })

    fao = fao.rename(columns={
        price_col_fao: "price",
        date_col_fao: "date"
    })

    # ======================
    # HANDLE COMMODITY
    # ======================
    if commodity_col_wb:
        wb["commodity"] = wb[commodity_col_wb]
    else:
        wb["commodity"] = "world_bank"

    if commodity_col_fao:
        fao["commodity"] = fao[commodity_col_fao]
    else:
        fao["commodity"] = "fao_market"

    # ======================
    # CLEAN DATA
    # ======================
    wb["date"] = pd.to_datetime(wb["date"], errors="coerce")
    fao["date"] = pd.to_datetime(fao["date"], errors="coerce")

    wb["price"] = pd.to_numeric(wb["price"], errors="coerce")
    fao["price"] = pd.to_numeric(fao["price"], errors="coerce")

    wb["commodity"] = wb["commodity"].astype(str).str.lower().str.strip()
    fao["commodity"] = fao["commodity"].astype(str).str.lower().str.strip()

    # ======================
    # MERGE DATA
    # ======================
    df = pd.concat([wb, fao], ignore_index=True)

    print("Total rows after merge:", len(df))

    df = df.dropna(subset=["price", "date"])

    if df.empty:
        print("No valid data after cleaning.")
        return []

    # ======================
    # FEATURE ENGINEERING
    # ======================
    df = df.sort_values(by=["commodity", "date"])

    df["price_change"] = df.groupby("commodity")["price"].pct_change()

    df["rolling_mean"] = df.groupby("commodity")["price"].transform(
        lambda x: x.rolling(3).mean()
    )

    df["volatility"] = df.groupby("commodity")["price_change"].transform(
        lambda x: x.rolling(3).std()
    )

    df["z_score"] = (df["price"] - df["rolling_mean"]) / df["volatility"]

    df = df.fillna(0)

    # ======================
    # SIGNAL GENERATION
    # ======================
    signals = []

    for _, row in df.iterrows():
        signal_type = None

        if row["z_score"] > 1.0:
            signal_type = "price shock"
        elif row["price_change"] > 0.05:
            signal_type = "demand surge"
        elif row["volatility"] > 0.05:
            signal_type = "unstable market"

        if signal_type:
            signals.append({
                "dataset_id": "samruddhi_test",
                "commodity": row["commodity"],
                "region": "global",
                "signal_type": signal_type,
                "confidence": round(abs(row["z_score"]), 2),
                "timestamp": str(row["date"]),
                "source": "signal_engine_v3",
                "reason": f"z={row['z_score']:.2f}, vol={row['volatility']:.2f}"
            })

    print("Total signals generated:", len(signals))

    # ======================
    # SAVE OUTPUT
    # ======================
    os.makedirs("outputs", exist_ok=True)

    pd.DataFrame(signals).to_json("outputs/signals.json", orient="records", indent=2)

    print("Saved signals.json successfully")

    return signals