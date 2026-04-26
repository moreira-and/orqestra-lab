# etlkit

`etlkit` e um framework pequeno para pipelines batch e micro-batch.

O uso principal e intencionalmente simples:

```python
from etlkit import Pipeline

pipeline = Pipeline(
    name="customers",
    fetcher=fetcher,
    transformer=transformer,
    validator=validator,
    repository=repository,
)

summary = pipeline.run()
```

## Conceitos

- `Fetcher.fetch()`: produz batches.
- `Transformer.transform(data)`: transforma um batch.
- `Validator.validate(data)`: separa validos e invalidos.
- `Repository.save(data)`: grava dados validos.
- `Quarantine.save(data)`: grava dados invalidos, se configurado.
- `SchemaManager.prepare()`: prepara recursos externos, se configurado.

## Regras

- Nao existe pasta `shared`.
- Novo codigo deve usar `etlkit.Pipeline`.
- Use `etlkit.transforms` para transformacoes reutilizaveis.
- Use `etlkit.validation` para validadores reutilizaveis.
- Use `etlkit.infrastructure` para banco, SQLAlchemy e Postgres.
- Use `etlkit.testing` para testes sem banco.

## Exemplo minimo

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
    name="example",
    fetcher=InMemoryFetcher([1, 2, 3]),
    transformer=PassthroughTransformer(),
    validator=AcceptAllValidator(),
    repository=repository,
).run()
```

Guia completo: [`docs/etlkit-framework-guide.md`](../docs/etlkit-framework-guide.md).
