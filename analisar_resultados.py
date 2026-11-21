import csv
import os
import glob
import statistics

from collections import Counter
from datetime import datetime

import matplotlib.pyplot as plt


PASTA_RESULTADOS = os.path.join("data", "resultados")


def localizar_csv():

    arquivos = glob.glob(
        os.path.join(
            PASTA_RESULTADOS,
            "gestuos_metrics_*.csv"
        )
    )

    if not arquivos:
        raise FileNotFoundError(
            "Nenhum arquivo CSV encontrado em data/resultados."
        )

    return max(arquivos, key=os.path.getmtime)


def carregar_dados(caminho):

    dados = []

    with open(
        caminho,
        mode="r",
        newline="",
        encoding="utf-8"
    ) as arquivo:

        leitor = csv.DictReader(arquivo)

        for linha in leitor:

            try:

                linha["fps"] = float(linha["fps"])
                linha["inference_ms"] = float(linha["inference_ms"])
                linha["processing_ms"] = float(linha["processing_ms"])

                linha["hand_detected"] = (
                    linha["hand_detected"].strip().lower() == "true"
                )

                linha["candidate_count"] = int(
                    linha["candidate_count"] or 0
                )

                dados.append(linha)

            except (ValueError, KeyError) as erro:

                print(f"Registro ignorado: {erro}")

    if not dados:
        raise ValueError("O CSV não possui registros válidos.")

    return dados


def calcular_percentil(valores, percentil):

    valores = sorted(valores)

    if not valores:
        return 0

    posicao = (len(valores) - 1) * percentil / 100

    inferior = int(posicao)
    superior = min(inferior + 1, len(valores) - 1)

    fracao = posicao - inferior

    return (
        valores[inferior] * (1 - fracao)
        + valores[superior] * fracao
    )


def estatisticas(valores):

    return {
        "media": statistics.mean(valores),
        "mediana": statistics.median(valores),
        "minimo": min(valores),
        "maximo": max(valores),
        "p95": calcular_percentil(valores, 95)
    }


def analisar(dados):

    fps = [linha["fps"] for linha in dados]

    inferencia = [
        linha["inference_ms"] for linha in dados
    ]

    processamento = [
        linha["processing_ms"] for linha in dados
    ]

    total = len(dados)

    maos_detectadas = sum(
        linha["hand_detected"] for linha in dados
    )

    taxa_deteccao = (
        maos_detectadas / total
    ) * 100

    eventos = [
        linha["event"]
        for linha in dados
        if linha["event"]
    ]

    distribuicao = Counter(eventos)

    inicio = datetime.fromisoformat(
        dados[0]["timestamp"]
    )

    fim = datetime.fromisoformat(
        dados[-1]["timestamp"]
    )

    duracao = (fim - inicio).total_seconds()

    return {
        "total": total,
        "duracao": duracao,
        "fps": estatisticas(fps),
        "inferencia": estatisticas(inferencia),
        "processamento": estatisticas(processamento),
        "maos_detectadas": maos_detectadas,
        "taxa_deteccao": taxa_deteccao,
        "eventos": distribuicao,
        "total_eventos": len(eventos),
        "dados_fps": fps,
        "dados_inferencia": inferencia,
        "dados_processamento": processamento
    }


def gerar_relatorio(resultado, arquivo_csv):

    caminho = os.path.join(
        PASTA_RESULTADOS,
        "relatorio_experimental.txt"
    )

    with open(
        caminho,
        "w",
        encoding="utf-8"
    ) as arquivo:

        arquivo.write("GESTUOS - RELATORIO EXPERIMENTAL\n")
        arquivo.write("=" * 45 + "\n\n")

        arquivo.write(f"Arquivo analisado: {arquivo_csv}\n")
        arquivo.write(f"Duracao: {resultado['duracao']:.2f} segundos\n")
        arquivo.write(f"Registros: {resultado['total']}\n\n")

        arquivo.write("DESEMPENHO\n")
        arquivo.write("-" * 45 + "\n")

        for nome, chave in [
            ("FPS", "fps"),
            ("Inferencia (ms)", "inferencia"),
            ("Processamento (ms)", "processamento")
        ]:

            dados = resultado[chave]

            arquivo.write(f"\n{nome}\n")
            arquivo.write(f"Media: {dados['media']:.2f}\n")
            arquivo.write(f"Mediana: {dados['mediana']:.2f}\n")
            arquivo.write(f"Minimo: {dados['minimo']:.2f}\n")
            arquivo.write(f"Maximo: {dados['maximo']:.2f}\n")
            arquivo.write(f"P95: {dados['p95']:.2f}\n")

        arquivo.write("\nDETECCAO DE MAOS\n")
        arquivo.write("-" * 45 + "\n")

        arquivo.write(
            f"Maos detectadas: {resultado['maos_detectadas']}\n"
        )

        arquivo.write(
            f"Taxa de deteccao: {resultado['taxa_deteccao']:.2f}%\n"
        )

        arquivo.write("\nEVENTOS RECONHECIDOS\n")
        arquivo.write("-" * 45 + "\n")

        arquivo.write(
            f"Total: {resultado['total_eventos']}\n\n"
        )

        for gesto, quantidade in resultado["eventos"].most_common():

            arquivo.write(
                f"{gesto}: {quantidade}\n"
            )

    print(f"\nRelatorio salvo: {caminho}")


def gerar_graficos(resultado):

    pasta = PASTA_RESULTADOS

    # Gráfico 1: FPS
    plt.figure(figsize=(12, 5))

    plt.plot(resultado["dados_fps"])

    plt.axhline(
        resultado["fps"]["media"],
        linestyle="--",
        label="FPS medio"
    )

    plt.title("GestuOS - FPS ao longo da execucao")
    plt.xlabel("Quadros")
    plt.ylabel("FPS")
    plt.legend()
    plt.grid(True)

    plt.tight_layout()

    plt.savefig(
        os.path.join(pasta, "grafico_fps.png")
    )

    plt.close()

    # Gráfico 2: Latência
    plt.figure(figsize=(12, 5))

    plt.plot(
        resultado["dados_inferencia"],
        label="Inferencia"
    )

    plt.plot(
        resultado["dados_processamento"],
        label="Processamento"
    )

    plt.title("GestuOS - Tempos de processamento")
    plt.xlabel("Quadros")
    plt.ylabel("Tempo (ms)")
    plt.legend()
    plt.grid(True)

    plt.tight_layout()

    plt.savefig(
        os.path.join(pasta, "grafico_latencia.png")
    )

    plt.close()

    # Gráfico 3: Distribuição de gestos
    eventos = resultado["eventos"]

    plt.figure(figsize=(9, 5))

    if eventos:

        nomes = list(eventos.keys())
        quantidades = list(eventos.values())

        plt.bar(nomes, quantidades)

        plt.title("GestuOS - Distribuicao dos gestos")
        plt.xlabel("Gestos")
        plt.ylabel("Quantidade")

        plt.xticks(rotation=30)

    else:

        plt.text(
            0.5,
            0.5,
            "Nenhum evento registrado",
            ha="center",
            va="center"
        )

    plt.tight_layout()

    plt.savefig(
        os.path.join(pasta, "grafico_gestos.png")
    )

    plt.close()

    print("Graficos gerados com sucesso.")


def exibir_resultados(resultado):

    print("\n")
    print("=" * 50)
    print("GESTUOS - ANALISE EXPERIMENTAL")
    print("=" * 50)

    print(f"\nRegistros: {resultado['total']}")
    print(f"Duracao: {resultado['duracao']:.2f} segundos")

    print("\nDESEMPENHO")

    print(
        f"FPS medio: {resultado['fps']['media']:.2f}"
    )

    print(
        f"FPS mediano: {resultado['fps']['mediana']:.2f}"
    )

    print(
        f"Inferencia media: {resultado['inferencia']['media']:.2f} ms"
    )

    print(
        f"Inferencia P95: {resultado['inferencia']['p95']:.2f} ms"
    )

    print(
        f"Processamento medio: {resultado['processamento']['media']:.2f} ms"
    )

    print(
        f"Taxa de deteccao: {resultado['taxa_deteccao']:.2f}%"
    )

    print("\nEVENTOS")

    print(
        f"Total de eventos: {resultado['total_eventos']}"
    )

    for gesto, quantidade in resultado["eventos"].most_common():

        print(f"{gesto}: {quantidade}")

    print("\n" + "=" * 50)


def main():

    try:

        arquivo_csv = localizar_csv()

        print(f"Analisando: {arquivo_csv}")

        dados = carregar_dados(arquivo_csv)

        resultado = analisar(dados)

        exibir_resultados(resultado)

        gerar_relatorio(
            resultado,
            arquivo_csv
        )

        gerar_graficos(resultado)

        print("\nAnalise finalizada!")

    except Exception as erro:

        print(f"\nErro durante a analise: {erro}")


if __name__ == "__main__":

    main()