# etlkit Minimal Framework Guide

Este documento e a referencia oficial para humanos e agentes de IA usarem,
manterem e evoluirem o `etlkit`.

O objetivo do framework e simples: permitir que uma equipe junior crie,
entenda, teste e debuge pipelines de dados sem precisar decifrar uma
arquitetura sofisticada.

## 1. Diagnostico Cruel Do Codigo Anterior

O codigo anterior tinha problemas reais:

- `Fetcher` e `Extractor` disputavam o mesmo papel.
- `Loader`, `Repository` e `Persistor` disputavam o mesmo papel.
- `Provisioner` e `Ensurer` eram nomes ruins para preparacao de schema.
- `Contract` foi usado como sufixo demais; em Python isso vira ruido.
- O runner ficava misturado com contratos.
- Havia chamadas a metodos protegidos de outros componentes.
- A pasta `shared` virou deposito de qualquer coisa.
- `utils.py` escondia regra com contexto real.
- Decorators de stage pareciam elegantes, mas dificultavam entender o fluxo.
- Imports globais carregavam dependencias pesadas cedo demais.
- Testar exigia conhecer classes base em vez de objetos simples.

O maior risco para juniors era este: para criar um pipeline simples, a pessoa
precisava aprender nomes demais antes de escrever codigo util.

## 2. Design Minimalista

Estrutura recomendada:

```text
etlkit/
  pipeline.py
  exceptions.py
  transforms.py
  validation.py
  domain/
  infrastructure/
  observability/
  testing/
  contracts/        # compatibilidade; nao e caminho principal
  application/      # compatibilidade; nao e caminho principal
  infra/            # compatibilidade; nao usar em codigo novo
```

Nao existe `shared`. Se algo parece "shared", encontre o contexto correto.

Exemplos:

- regra de data: `domain/`
- SQLAlchemy: `infrastructure/`
- Postgres: `infrastructure/`
- Pandera: `validation.py`
- transformacao pandas: `transforms.py`
- fakes de teste: `testing/`
- logging/metricas: `observability/`

## 3. API Principal

Novo codigo deve importar do topo:

```python
from etlkit import Pipeline, ValidationResult
```

API esperada:

```python
pipeline.run()
fetcher.fetch()
transformer.transform(data)
validator.validate(data)
repository.save(data)
```

Contratos implicitos por duck typing:

```python
class MyFetcher:
    def fetch(self):
        yield batch


class MyTransformer:
    def transform(self, data):
        return data


class MyValidator:
    def validate(self, data):
        return ValidationResult(valid=data)


class MyRepository:
    def save(self, data):
        ...
```

Nao precisa herdar de classe base.

## 4. Pipeline Runner

O fluxo e fixo e explicito:

```text
prepare -> fetch -> transform -> validate -> quarantine -> save
```

Codigo:

```python
from etlkit import Pipeline

summary = Pipeline(
    name="customers",
    fetcher=fetcher,
    transformer=transformer,
    validator=validator,
    repository=repository,
    quarantine=quarantine,
    schema_manager=schema_manager,
).run()
```

`quarantine` e `schema_manager` sao opcionais.

O retorno e um `PipelineSummary`:

```python
summary.pipeline_name
summary.run_id
summary.batches_fetched
summary.batches_succeeded
summary.batches_skipped
summary.batches_failed
summary.duration_seconds
```

Payloads `None` e vazios sao ignorados e contam como skipped.

## 5. Logs

O runner escreve logs claros:

```text
pipeline=customers stage=transform status=started run_id=... batch=1
pipeline=customers stage=transform status=success run_id=... batch=1 duration_seconds=0.02
pipeline=customers stage=save status=error run_id=... batch=1 error_type=...
```

Isso e facil de buscar em producao.

## 6. Error Policy

Padrao:

```python
from etlkit import ErrorPolicy

ErrorPolicy.FAIL_FAST
```

Para continuar apos erro de batch:

```python
Pipeline(
    name="customers",
    fetcher=fetcher,
    repository=repository,
    error_policy=ErrorPolicy.CONTINUE,
)
```

Use `CONTINUE` apenas quando o processo aceita resultado parcial.

## 7. Exemplo Minimo Em Memoria

```python
from etlkit import Pipeline
from etlkit.testing import (
    AcceptAllValidator,
    CollectingRepository,
    InMemoryFetcher,
    PassthroughTransformer,
)

repository = CollectingRepository[int]()

summary = Pipeline(
    name="numbers",
    fetcher=InMemoryFetcher([1, 2, 3]),
    transformer=PassthroughTransformer(),
    validator=AcceptAllValidator(),
    repository=repository,
).run()

assert repository.items == [1, 2, 3]
assert summary.batches_succeeded == 3
```

## 8. Exemplo Batch Pipeline

```python
from etlkit import Pipeline, ValidationResult


class ListFetcher:
    def fetch(self):
        yield [1, 2, 3]
        yield [4, 5, 6]


class DoubleValues:
    def transform(self, values: list[int]) -> list[int]:
        return [value * 2 for value in values]


class PositiveValidator:
    def validate(self, values: list[int]):
        valid = [value for value in values if value > 0]
        invalid = [value for value in values if value <= 0]
        return ValidationResult(valid=valid, invalid=invalid)


class ListRepository:
    def __init__(self):
        self.saved = []

    def save(self, values: list[int]) -> None:
        self.saved.extend(values)


repository = ListRepository()

Pipeline(
    name="numbers",
    fetcher=ListFetcher(),
    transformer=DoubleValues(),
    validator=PositiveValidator(),
    repository=repository,
).run()
```

## 9. Exemplo Fetch SQLAlchemy

Use o adapter pronto:

```python
from etlkit.infrastructure import DatabaseAlias, SqlStreamingFetcher

fetcher = SqlStreamingFetcher(
    database_alias=DatabaseAlias.POSTGRES,
    query="select id, name, email from raw.customers",
    chunksize=20_000,
)
```

Ou implemente direto:

```python
import pandas as pd
from sqlalchemy import text


class SqlAlchemyFetcher:
    def __init__(self, engine, query: str, chunksize: int = 10_000):
        self.engine = engine
        self.query = query
        self.chunksize = chunksize

    def fetch(self):
        with self.engine.connect() as conn:
            yield from pd.read_sql(
                text(self.query),
                conn,
                chunksize=self.chunksize,
            )
```

## 10. Exemplo Transformer Pandas

```python
class NormalizeCustomers:
    def transform(self, df):
        result = df.copy()
        result.columns = [column.strip().lower() for column in result.columns]

        if "email" in result.columns:
            result["email"] = result["email"].astype("string").str.strip().str.lower()

        return result
```

Tambem existem transformacoes reutilizaveis:

```python
from etlkit.transforms import NormalizeDates, NormalizeStrings, TransformationPipeline

transformer = TransformationPipeline(
    [
        NormalizeStrings(pa_schema=schema),
        NormalizeDates(pa_schema=schema),
    ]
)
```

## 11. Exemplo Validator Com Pandera

```python
import pandera as pa

from etlkit.validation import PanderaValidator

schema = pa.DataFrameSchema(
    {
        "id": pa.Column(int, nullable=False),
        "email": pa.Column(str, nullable=True),
    }
)

validator = PanderaValidator(schema)
```

O validator retorna `ValidationResult(valid=..., invalid=...)`. Linhas invalidas
recebem a coluna `_validation_errors`.

## 12. Exemplo Pandas -> Postgres

```python
from etlkit import Pipeline
from etlkit.infrastructure import (
    DatabaseAlias,
    PostgresFullRefreshRepository,
    SqlStreamingFetcher,
)
from etlkit.validation import PanderaValidator

pipeline = Pipeline(
    name="customers_full_load",
    fetcher=SqlStreamingFetcher(
        database_alias=DatabaseAlias.POSTGRES,
        query="select id, name, email from raw.customers",
        chunksize=20_000,
    ),
    transformer=NormalizeCustomers(),
    validator=PanderaValidator(schema),
    repository=PostgresFullRefreshRepository(
        database_alias=DatabaseAlias.POSTGRES,
        schema="dw",
        table="customers",
    ),
)

summary = pipeline.run()
```

## 13. Quarentena

```python
pipeline = Pipeline(
    name="customers",
    fetcher=fetcher,
    transformer=transformer,
    validator=validator,
    repository=valid_repository,
    quarantine=invalid_repository,
)
```

A quarentena so recebe dados invalidos quando eles existem.

## 14. Schema Manager

```python
from etlkit.infrastructure import PostgresSchemaManager

schema_manager = PostgresSchemaManager(
    database_alias=DatabaseAlias.POSTGRES,
    pa_schema=schema,
    schema="dw",
    table="customers",
)

Pipeline(
    name="customers",
    fetcher=fetcher,
    repository=repository,
    schema_manager=schema_manager,
).run()
```

## 15. Estrutura Para Time Junior

Onboarding recomendado:

1. Ler `etlkit/README.md`.
2. Ler este documento.
3. Abrir `etlkit/pipeline.py`.
4. Rodar um teste com `etlkit.testing`.
5. Copiar um exemplo e trocar fetcher/repository.

Regras de revisao:

- O pipeline deve caber na tela.
- Cada classe deve ter uma responsabilidade.
- Se o nome precisa de explicacao longa, o nome esta ruim.
- Se uma pasta parece lixeira, ela deve ser removida.
- Se um junior nao consegue debugar, simplifique.

## 16. O Que Nao Fazer

Nao faca:

- Criar `shared/`, `common/`, `helpers/`, `misc/` ou `utils.py` gigante.
- Criar plugin system antes de haver necessidade real.
- Criar factories que apenas chamam construtores.
- Criar classe base para tudo.
- Criar decorator magico para esconder fluxo do pipeline.
- Misturar fetch, transform, validate e save na mesma classe.
- Criar conexao global de banco no import do modulo.
- Importar pandas/sqlalchemy/pandera no `etlkit/__init__.py`.
- Criar novo sufixo `Contract` para codigo novo.

## 17. Plano De Evolucao Saudavel

Fase 1: simples.

- Usar `Pipeline`.
- Manter poucos adapters.
- Ter exemplos reais.
- Ter testes com fakes.

Fase 2: extensoes.

- Melhorar adapters Postgres.
- Adicionar retries em `infrastructure/http/` se houver uso real.
- Adicionar metricas em `observability/`.
- Criar mais exemplos de carga incremental.

Fase 3: modulos extras.

- Separar `etlkit-postgres`, `etlkit-pandera` e `etlkit-sql` apenas se houver
  estabilidade de API.
- Nao fragmentar cedo demais.

## 18. Guia Para IA E Copilots

Antes de alterar:

1. Leia `etlkit/pipeline.py`.
2. Confirme se o codigo novo pertence a `domain`, `infrastructure`,
   `observability`, `transforms`, `validation` ou `testing`.
3. Nao recrie `shared`.
4. Prefira objetos simples com metodos `fetch`, `transform`, `validate` e `save`.
5. Nao adicione abstracao se uma funcao ou classe pequena resolve.

Checklist antes de finalizar uma mudanca:

- `import etlkit` continua leve.
- Nao ha imports para pacote generico de compartilhados.
- O pipeline principal usa `Pipeline`.
- O teste nao precisa de banco real.
- O README ou este guia foi atualizado quando a API mudou.
