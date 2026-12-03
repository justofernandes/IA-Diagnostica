"""
Gera os datasets processados e atualiza a procedência.

Entradas:
    data/raw/FACTO.csv
    data/raw/anotacoes_piloto.csv
    data/raw/casos_equipe.csv (opcional)
    data/processed/perguntas.csv

Saídas:
    data/processed/dataset.csv
    data/processed/dataset_treino.csv
    data/raw/procedencia.csv

O dataset não contém identificadores.
A linha N do dataset corresponde à linha N da procedência.
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"

FACTO_FILE = RAW / "FACTO.csv"
ANNOTATIONS_FILE = RAW / "anotacoes_piloto.csv"
QUESTIONS_FILE = PROC / "perguntas.csv"
TEAM_FILE = RAW / "casos_equipe.csv"

FAULT_MAP = {
    "Audio": "falha_audio",
    "Battery": "falha_bateria",
    "CPU/FAN/Heatsink": "superaquecimento",
    "Memory": "falha_ram",
    "Motherboard": "falha_placa_mae",
    "Network": "falha_rede",
    "Storage": "falha_armazenamento",
    "Video Card": "falha_placa_video",
}

SOURCE_TYPE = {
    "survey": "real",
    "forums": "real",
    "synthetic": "sintetico_facto",
}


def read_csv(path):
    """Lê CSV com suporte a UTF-8 e detecção do separador."""
    if not path.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {path}")

    return pd.read_csv(path, sep=None, engine="python", encoding="utf-8-sig")


def parse_symptoms(value):
    """Converte sintomas separados por | em uma lista."""
    if pd.isna(value) or not str(value).strip():
        return []

    return [symptom.strip() for symptom in str(value).split("|") if symptom.strip()]


def normalize_id(series, column_name):
    """Normaliza identificadores numéricos."""
    result = pd.to_numeric(series, errors="coerce")

    if result.isna().any():
        raise ValueError(f"Existem identificadores inválidos na coluna {column_name}.")

    return result.astype(int)


def create_dataset_row(fault, present, absent, symptoms):
    """Cria uma linha com 1, 0 e valores desconhecidos."""
    if fault not in set(FAULT_MAP.values()):
        raise ValueError(f"Classe de falha desconhecida: {fault}")

    present_list = parse_symptoms(present)
    absent_list = parse_symptoms(absent)

    conflicts = set(present_list) & set(absent_list)

    if conflicts:
        raise ValueError(f"Sintomas marcados como presentes e ausentes: {conflicts}")

    unknown = (set(present_list) | set(absent_list)) - set(symptoms)

    if unknown:
        raise ValueError(f"Sintomas não cadastrados: {unknown}")

    row = {"falha": fault, **{symptom: pd.NA for symptom in symptoms}}

    for symptom in present_list:
        row[symptom] = 1

    for symptom in absent_list:
        row[symptom] = 0

    return row


def validate_dataset(dataset, training_dataset):
    """Verifica os critérios mínimos de aceitação."""

    if dataset.empty:
        raise ValueError("O dataset está vazio.")

    if dataset["falha"].isna().any():
        raise ValueError("Existem casos sem classe de falha.")

    counts = dataset["falha"].value_counts()

    print("\nQuantidade por classe:")
    print(counts.to_string())

    expected_classes = set(FAULT_MAP.values())
    missing_classes = expected_classes - set(counts.index)

    if missing_classes:
        raise ValueError(f"Classes ausentes: {sorted(missing_classes)}")

    insufficient = counts[counts < 15]

    if not insufficient.empty:
        raise ValueError(f"Classes com menos de 15 casos:\n{insufficient}")

    features = dataset.columns.drop("falha")

    empty_columns = [col for col in features if dataset[col].isna().all()]

    if empty_columns:
        raise ValueError(f"Colunas totalmente vazias: {empty_columns}")

    constant_columns = [
        col for col in features if training_dataset[col].nunique(dropna=False) <= 1
    ]

    if constant_columns:
        raise ValueError(f"Colunas constantes no treinamento: {constant_columns}")

    invalid_values = [
        col
        for col in features
        if not set(dataset[col].dropna().unique()).issubset({0, 1})
    ]

    if invalid_values:
        raise ValueError(f"Colunas com valores diferentes de 0 e 1: {invalid_values}")

    print("\nValidação concluída:")
    print("- Todas as classes possuem pelo menos 15 casos.")
    print("- Nenhuma característica está totalmente vazia.")
    print("- Nenhuma característica é constante no treinamento.")
    print("- Os sintomas utilizam somente 0, 1 ou vazio.")


def main():
    # 1. Carregar perguntas e características.
    questions = read_csv(QUESTIONS_FILE)

    if "sintoma" not in questions.columns:
        raise ValueError("perguntas.csv precisa possuir a coluna 'sintoma'.")

    symptoms = questions["sintoma"].dropna().tolist()

    if not symptoms or len(symptoms) != len(set(symptoms)):
        raise ValueError("A lista de sintomas está vazia ou possui duplicações.")

    # 2. Carregar FACTO e anotações.
    facto = read_csv(FACTO_FILE)
    annotations = read_csv(ANNOTATIONS_FILE)

    required_facto = {"content", "label", "source"}
    required_annotations = {"id_origem", "presentes", "ausentes", "observacao"}

    if not required_facto.issubset(facto.columns):
        raise ValueError(
            f"Colunas ausentes em FACTO.csv: {required_facto - set(facto.columns)}"
        )

    if not required_annotations.issubset(annotations.columns):
        raise ValueError(
            f"Colunas ausentes nas anotações: "
            f"{required_annotations - set(annotations.columns)}"
        )

    # No FACTO original, o identificador pode aparecer como Unnamed: 0.
    id_column = next(
        (col for col in ["id_origem", "id", "Unnamed: 0"] if col in facto.columns), None
    )

    if id_column is None:
        raise ValueError("Não foi encontrada a coluna de identificador no FACTO.")

    facto = facto.copy()
    annotations = annotations.copy()

    facto[id_column] = normalize_id(facto[id_column], id_column)
    annotations["id_origem"] = normalize_id(annotations["id_origem"], "id_origem")

    if facto[id_column].duplicated().any():
        raise ValueError("O FACTO possui identificadores duplicados.")

    if annotations["id_origem"].duplicated().any():
        raise ValueError("As anotações possuem identificadores duplicados.")

    # 3. Relacionar anotações aos relatos originais.
    facto = facto.set_index(id_column, drop=False)

    missing_ids = set(annotations["id_origem"]) - set(facto.index)

    if missing_ids:
        raise ValueError(
            f"IDs das anotações não encontrados no FACTO: {sorted(missing_ids)}"
        )

    dataset_rows = []
    provenance_rows = []

    for annotation in annotations.itertuples(index=False):
        source_id = annotation.id_origem
        report = facto.loc[source_id]

        original_label = str(report["label"])
        original_source = str(report["source"]).strip().lower()

        if original_label not in FAULT_MAP:
            raise ValueError(f"Rótulo FACTO não reconhecido: {original_label}")

        if original_source not in SOURCE_TYPE:
            raise ValueError(f"Origem FACTO não reconhecida: {original_source}")

        fault = FAULT_MAP[original_label]

        dataset_rows.append(
            create_dataset_row(
                fault, annotation.presentes, annotation.ausentes, symptoms
            )
        )

        provenance_rows.append(
            {
                "fonte": "facto",
                "id_origem": source_id,
                "fonte_facto": original_source,
                "rotulo_origem": original_label,
                "tipo": SOURCE_TYPE[original_source],
                "observacao": annotation.observacao,
                "relato": report["content"],
            }
        )

    # 4. Adicionar casos escritos pela equipe, se existirem.
    if TEAM_FILE.exists():
        team = read_csv(TEAM_FILE)

        required_team = {"falha", "presentes", "ausentes", "observacao", "relato"}

        if not required_team.issubset(team.columns):
            raise ValueError(
                f"Colunas ausentes em casos_equipe.csv: "
                f"{required_team - set(team.columns)}"
            )

        for case in team.itertuples(index=False):
            dataset_rows.append(
                create_dataset_row(case.falha, case.presentes, case.ausentes, symptoms)
            )

            provenance_rows.append(
                {
                    "fonte": "equipe",
                    "id_origem": "",
                    "fonte_facto": "",
                    "rotulo_origem": "",
                    "tipo": "inventado_equipe",
                    "observacao": case.observacao,
                    "relato": case.relato,
                }
            )

    # 5. Montar os DataFrames.
    columns = ["falha", *symptoms]

    dataset = pd.DataFrame(dataset_rows, columns=columns)

    ordem = dataset.sort_values(by="falha").index

    dataset = dataset.loc[ordem].reset_index(drop=True)
    provenance = pd.DataFrame(provenance_rows).iloc[ordem].reset_index(drop=True)

    for symptom in symptoms:
        dataset[symptom] = pd.to_numeric(dataset[symptom], errors="coerce").astype(
            "Int64"
        )

    provenance.insert(0, "id_caso", range(1, len(provenance) + 1))

    # 6. Gerar versão de treinamento.
    training_dataset = dataset.copy()

    for symptom in symptoms:
        training_dataset[symptom] = training_dataset[symptom].fillna(0).astype(int)

    # 7. Validar antes de gravar.
    validate_dataset(dataset, training_dataset)

    if len(dataset) != len(provenance):
        raise ValueError("Dataset e procedência possuem quantidades diferentes.")

    # 8. Salvar os arquivos.
    PROC.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)

    dataset.to_csv(PROC / "dataset.csv", index=False, encoding="utf-8")

    training_dataset.to_csv(PROC / "dataset_treino.csv", index=False, encoding="utf-8")

    provenance.to_csv(RAW / "procedencia.csv", index=False, encoding="utf-8")

    print("\nArquivos gerados com sucesso:")
    print(f"- {PROC / 'dataset.csv'}")
    print(f"- {PROC / 'dataset_treino.csv'}")
    print(f"- {RAW / 'procedencia.csv'}")
    print(f"\nTotal de casos: {len(dataset)}")


if __name__ == "__main__":
    main()
