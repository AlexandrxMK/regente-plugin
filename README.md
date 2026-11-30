# Regente

Plugin do Claude Code que monta um time de agentes do próprio Claude (Fable, Opus, Sonnet, Haiku).
Você escolhe **o que** o time faz (o **modo**) e **quem** faz cada papel (o **perfil**).

> **Beta (0.1).** Até agora foi medido só num bench com projetos sintéticos (até 4.200 linhas), não em
> uso real de outras pessoas. Os perfis com Fable (`ultra`, `revisao-forte`) exigem créditos de uso e
> quase não foram medidos. Relatos de problema e sugestões são bem-vindos nas issues.

## Instalar
Precisa do Claude Code e do Python 3 (só a biblioteca padrão). Dentro do Claude Code:

```
/plugin marketplace add AlexandrxMK/regente-plugin
/plugin install regente@regente
```

Abra uma sessão nova. Para atualizar depois: `/plugin marketplace update regente`.

## Usar
Digite só `/regente` e escolha no menu. Ou direto:

```
/regente <modo> <perfil> <pedido>
/regente seguranca padrao
/regente implementacao padrao adicionar filtro por data na tela de pedidos
```

| Modo | O que faz | Altera código? |
| --- | --- | --- |
| `implementacao` | planeja, implementa, revisa (instância separada) e testa | sim, sem commit/push/deploy |
| `seguranca` | varre o código atrás de vulnerabilidades | não, só relatório |
| `bugs` | erros reais e inconsistências com o resto do código | não, só relatório |
| `melhorias` | duplicação, desempenho, estrutura, legibilidade | não, só relatório |
| `testes` | o que está sem teste ou com teste fraco | não, só relatório |

Nas varreduras, um verificador tenta **derrubar** cada achado, e só os confirmados entram no relatório
(`.regente/runs/<id>/relatorio.md`, fora do git). Você aprova os IDs (`SEG-001`…) e o modo
Implementação corrige só esses.

## Perfis
| Perfil | Quando usar |
| --- | --- |
| `ultra-economico` | rotina simples, cota apertada (abra a sessão com `/model sonnet`) |
| `economico` | rotina, com o Opus conferindo |
| `intermediario` | feature média; Sonnet implementa, Opus planeja e revisa |
| `padrao` | Opus alto implementa, outro Opus revisa, Haiku testa (o recomendado) |
| `multi` | feature grande; três Opus separados e vários testadores em paralelo |
| `ultra` | o crítico de verdade; Fable planeja e revisa (exige créditos de uso do Fable) |
| `revisao-forte` | como o `padrao`, com revisão Fable (exige créditos de uso do Fable) |
| `rapido` | coisa pequena e urgente; tudo Sonnet |
| `misto` | você monta papel a papel |

Num projeto difícil de teste (4.200 linhas), o `padrao` teve a melhor nota de qualidade por ~US$ 2
por feature; os perfis baratos acharam quase tudo nas varreduras por bem menos.

## O que ele nunca faz sozinho
Commit, push, deploy ou qualquer coisa fora da sua máquina; ler `.env`, chaves ou credenciais;
alterar código nos modos de varredura; supor regra de negócio (pergunta antes).

## Licença
MIT. Ver `LICENSE`.
