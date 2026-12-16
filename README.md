# Da cerimônia à declaração: o afora e as garantias de runtime para backends TypeScript

Trabalho de Conclusão de Curso de **Alan Reis Anjos** (Ciência da Computação, Universidade Tiradentes, 2026), com orientação de Luiz Gomes da Cunha Neto, sobre o [afora](https://github.com/afora-framework/core), um framework TypeScript open source para backends.

| Arquivo | O que é |
| --- | --- |
| [`tcc/tcc-afora-sbc.pdf`](tcc/tcc-afora-sbc.pdf) | O artigo do TCC, no modelo da SBC (versão de 15/12/2026, com os três ciclos da avaliação com agentes) |
| [`tcc/tcc-afora-completo.pdf`](tcc/tcc-afora-completo.pdf) | Relatório técnico: a versão estendida, com os detalhes de medição, histórico e uso real, atualizada em 15/12/2026 com a primeira rodada da avaliação com agentes |
| [`tcc/metrics/`](tcc/metrics/) | Os scripts e as saídas de todas as medições citadas no texto |
| `tcc/*.tex`, `tcc/fig*`, `tcc/build/figs.py` | Fontes LaTeX e o gerador das figuras |

## Reproduzir as medições

Os scripts importam o código do afora por caminho relativo. Para rodá-los, copie a pasta `tcc/` para a raiz de um clone de [`afora-framework/core`](https://github.com/afora-framework/core) no commit `cc1dbc2` (versão 27.0.0-rc.4) e siga [`tcc/metrics/README.md`](tcc/metrics/README.md), que lista cada comando e a saída correspondente.

Nada nesta pasta chama um modelo de linguagem. A avaliação com agentes chamou, e as execuções estão no repositório do afora:

- [resultados e relato das rodadas](https://github.com/afora-framework/core/tree/c07391e/examples/agent-built);
- [planos das rodadas da 27.1.0-beta.4 e da 27.1.0-beta.5](https://github.com/afora-framework/core/issues/325), publicados antes de cada disparo;
- transcrições da [27.1.0-beta.4](https://github.com/afora-framework/core/releases/tag/eval-agent-built-2026-12-14), da 27.1.0-beta.5 ([afora](https://github.com/afora-framework/core/releases/tag/eval-agent-built-2026-12-15) e [linha de base](https://github.com/afora-framework/core/releases/tag/eval-agent-built-2026-12-15-baseline)) e da [27.1.0-rc.1](https://github.com/afora-framework/core/releases/tag/eval-agent-built-27.1.0-rc.1).

O script [`tcc/metrics/eval-v4.py`](tcc/metrics/eval-v4.py) recalcula, a partir dessas execuções, os números citados no artigo.
