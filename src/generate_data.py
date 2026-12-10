import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42
N_PEDIDOS = 210
N_DUPLICADOS = 15
SAIDA = Path(__file__).resolve().parent.parent / "data" / "sales.csv"

CATALOGO = {
    "Luminária Smart": ("Casa Inteligente", 189.90),
    "Smart Speaker Mini": ("Casa Inteligente", 399.90),
    "Mochila Urban": ("Utilidades", 249.90),
    "Suporte para Notebook": ("Utilidades", 146.90),
    "Cadeira Ergo": ("Móveis", 1259.90),
    "Mesa Office": ("Móveis", 849.90),
    "Headset Cloud": ("Acessórios", 265.90),
    "Mouse Precision": ("Acessórios", 151.91),
    "Webcam Full HD": ("Acessórios", 197.91),
    "Teclado Mecânico Pro": ("Acessórios", 346.39),
    "Notebook Pulse 14": ("Eletrônicos", 3324.90),
}
PESOS = [10, 7, 10, 10, 5, 5, 9, 10, 7, 7, 3]

CIDADES = [
    "São Paulo", "Rio de Janeiro", "Belo Horizonte", "Curitiba",
    "Salvador", "Recife", "Fortaleza", "Brasília",
]
PESOS_CIDADES = [26, 16, 12, 11, 10, 9, 8, 8]
CANAIS = ["site", "marketplace", "loja física", "aplicativo"]

GRAFIAS_CONCLUIDO = ["CONCLUIDO", "Concluido", "concluido", " concluido", "concluido "]
GRAFIAS_CANCELADO = ["cancelado", "Cancelado", "CANCELADO", " cancelado"]


def data_aleatoria(rng: random.Random) -> date:
    inicio = date(2025, 1, 1)
    return inicio + timedelta(days=rng.randint(0, 364))


def preco_com_variacao(rng: random.Random, preco: float) -> float:
    fator = rng.choices([1.0, 0.9, 1.05], weights=[70, 20, 10])[0]
    return round(preco * fator, 2)


def gerar() -> list[list]:
    rng = random.Random(SEED)
    produtos = list(CATALOGO)
    linhas = []

    for i in range(1, N_PEDIDOS + 1):
        produto = rng.choices(produtos, weights=PESOS)[0]
        categoria, preco = CATALOGO[produto]
        cancelado = rng.random() < 0.20
        status = rng.choice(GRAFIAS_CANCELADO if cancelado else GRAFIAS_CONCLUIDO)
        linhas.append([
            f"PED-{i:04d}",
            data_aleatoria(rng).isoformat(),
            produto,
            categoria,
            f"CLI-{rng.randint(1, 85):03d}",
            rng.choices(CIDADES, weights=PESOS_CIDADES)[0],
            rng.choice(CANAIS),
            rng.randint(1, 5),
            preco_com_variacao(rng, preco),
            status,
        ])

    for linha in rng.sample([l for l in linhas if "ancel" in l[9].lower()], 2):
        linha[1] = "data-invalida"

    linhas += [list(l) for l in rng.sample(linhas, N_DUPLICADOS)]
    rng.shuffle(linhas)
    linhas.sort(key=lambda l: l[0])
    return linhas


def main() -> None:
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    cabecalho = [
        "pedido_id", "data", "produto", "categoria", "cliente_id",
        "cidade", "canal", "quantidade", "preco_unitario", "status",
    ]
    linhas = gerar()
    with SAIDA.open("w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f)
        escritor.writerow(cabecalho)
        escritor.writerows(linhas)
    print(f"[Sucesso] {len(linhas)} linhas salvas em '{SAIDA}'")


if __name__ == "__main__":
    main()
