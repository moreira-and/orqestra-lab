# orqestra-lab

## Submodules

Este repositório usa Git submodules para versionar repositórios filhos dentro de `services/`.

Submodules configurados:

| Submodule | Caminho | Repositório |
|---|---|---|
| Airflow Lab | `services/airflow-lab` | https://github.com/moreira-and/airflow-lab |
| Trino Lab | `services/trino-lab` | https://github.com/moreira-and/trino-lab |
| PromptOps | `services/promptops` | https://github.com/moreira-and/promptops |

Cada submodule aponta para um commit específico do repositório filho. Isso garante reprodutibilidade.

A branch `main` está configurada em `.gitmodules` para permitir atualização explícita via:

```bash
make update-submodules
```

### Clone correto

```bash
git clone --recurse-submodules <url-deste-repo>
cd <repo>
make init
```

Se o clone já foi feito sem submodules:

```bash
make init
```

### Atualizar submodules para latest main

```bash
make update-submodules
```

Depois revisar:

```bash
git status
git diff --submodule
```

Se estiver correto:

```bash
git add .gitmodules services scripts Makefile README.md
git commit -m "chore: update submodules"
```

### Status dos submodules

```bash
make status-submodules
```

### Observação importante

Submodules não seguem `main` dinamicamente em runtime. O repo orquestrador registra commits específicos dos repositórios filhos. Atualizar para o latest da `main` é uma ação explícita e versionada.
