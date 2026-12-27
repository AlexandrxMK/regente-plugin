# Regente

Plugin do Claude Code que monta um time de agentes do próprio Claude (Fable, Opus, Sonnet, Haiku).
Você escolhe **o que** o time faz (o **modo**) e **quem** faz cada papel (o **perfil**).

> **Beta (0.1.1).** Até agora foi medido só num bench com projetos sintéticos (até 4.200 linhas), não em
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

```mermaid
flowchart LR
    V["Varredores<br/>leem o código em lotes"] --> C["Candidatos<br/>a achados"]
    C --> X{"Verificador<br/>tenta derrubar<br/>cada um"}
    X -- refutado --> D["Descartado"]
    X -- confirmado --> R["Relatório<br/>SEG-001, BUG-002…"]
    R --> A(["Você aprova<br/>os IDs"])
    A --> P["Implementação:<br/>planeja e implementa"]
    P --> RV["Revisor separado"]
    RV -- ajustes --> P
    RV -- ok --> T["Testadores"]
    T --> E(["Entrega<br/>sem commit"])
```
Nenhum agente altera código antes da sua aprovação; commit, push e deploy continuam com você.

## Perfis
| Perfil | Quando usar |
| --- | --- |
| `ultra-economico` | rotina simples, cota apertada (abra a sessão com `/model sonnet`) |
| `economico` | rotina, com o Opus conferindo |
| `intermediario` | feature média; Sonnet implementa, Opus planeja e revisa |
| `padrao` | Opus alto implementa, outro Opus revisa, Haiku testa (o recomendado) |
| `multi` | feature grande; três Opus separados e vários testadores em paralelo |
| `ultra` | o crítico de verdade; Fable planeja e revisa (exige créditos de uso do Fable) |
| `revezamento` | experimental: demanda grande em sessão longa; a conversa só orquestra e cada parte roda num agente de contexto limpo |
| `revisao-forte` | como o `padrao`, com revisão Fable (exige créditos de uso do Fable) |
| `rapido` | coisa pequena e urgente; tudo Sonnet |
| `misto` | você monta papel a papel |

### Comparativo dos perfis
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/comparativo-escuro.svg">
  <img alt="Comparativo por modo. Segurança (de 6): ultra-economico 5, economico 5, intermediario 6, padrao 6, ultra 5. Bugs (de 8): ultra-economico 7, os outros 6. Melhorias (de 6): ultra-economico, economico e intermediario 6. Testes (de 11): ultra-economico 10, economico 10, intermediario 9, padrao 10. Implementação, nota do juiz de 10: ultra-economico 7, intermediario 8, multi 8, padrao 9 por US$ 2,16, ultra 9 por US$ 10,08." src="assets/comparativo-claro.svg">
</picture>

Cada barra é uma execução no bench, com o custo embaixo. Nas varreduras, todos os perfis acharam quase
tudo, e os baratos custaram bem menos. Na implementação, todos passaram em 100% dos testes ocultos, então
a nota é de um juiz cego (Opus) sobre o que os testes não pegam (concorrência, dinheiro, fuso, mensagens
de erro); ali o `padrao` empata com o `ultra` por um quinto do custo.

<sub>Projetos sintéticos (4.200 linhas; Testes num projeto próprio), uma execução por perfil: diferença de
1 item pode ser acaso. "Não medido" = a execução não rodou (limite de uso ou falta de créditos do Fable).
Custo = equivalente de API informado pelo Claude Code.</sub>

## O que ele nunca faz sozinho
Commit, push, deploy ou qualquer coisa fora da sua máquina; ler `.env`, chaves ou credenciais;
alterar código nos modos de varredura; supor regra de negócio (pergunta antes).

## Licença
MIT. Ver `LICENSE`.
