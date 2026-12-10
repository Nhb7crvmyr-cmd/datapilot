from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "data" / "sales.csv"
SAIDA = RAIZ / "data_processed" / "sales_clean.csv"

COLUNAS_ESPERADAS = [
    "pedido_id", "data", "produto", "categoria", "cliente_id",
    "cidade", "canal", "quantidade", "preco_unitario", "status",
]


def preparar(df: pd.DataFrame) -> pd.DataFrame:
    faltando = set(COLUNAS_ESPERADAS) - set(df.columns)
    if faltando:
        raise ValueError(f"Colunas ausentes no CSV: {sorted(faltando)}")

    df = df.copy()

    df["data"] = pd.to_datetime(df["data"], errors="coerce")

    df["mes"] = df["data"].dt.to_period("M").astype("string")
    df.loc[df["data"].isna(), "mes"] = pd.NA

    df["status"] = df["status"].str.strip().str.lower()

    df = df.drop_duplicates()
    df = df.drop_duplicates(subset="pedido_id", keep="first")

    df["receita"] = (df["quantidade"] * df["preco_unitario"]).round(2)
    return df.reset_index(drop=True)


def carregar_limpo(caminho: Path = SAIDA) -> pd.DataFrame:
    return pd.read_csv(caminho, sep=";", decimal=",", parse_dates=["data"])


def main() -> None:
    df = pd.read_csv(ENTRADA)
    print("--- Diagnóstico inicial ---")
    print(df.head())
    print(f"Formato: {df.shape}")
    print(f"Linhas duplicadas: {df.duplicated().sum()}")
    print(f"Status distintos: {sorted(df['status'].unique())}")
    print("-" * 30)

    limpo = preparar(df)
    print(f"Depois da limpeza: {limpo.shape}")
    print(f"Datas inválidas (NaT): {limpo['data'].isna().sum()}")
    print(f"Status: {limpo['status'].value_counts().to_dict()}")

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    limpo.to_csv(SAIDA, index=False, sep=";", decimal=",")
    print(f"\n[Sucesso] O dado limpo foi salvo em '{SAIDA.relative_to(RAIZ)}'")


if __name__ == "__main__":
    main()
