# Formato dos achados (varredor → verificador → relatório)

## Candidato (varredor) — uma linha JSON por achado, em `candidatos-<lote>.jsonl`
```json
{"arquivo": "src/pedidos.py", "linha": 41, "linha_fim": 44, "modo": "bugs",
 "categoria": "divisao-por-zero", "gravidade": "alta", "confianca": "alta",
 "titulo": "media() quebra com lista vazia",
 "porque": "Com itens=[] divide por len(itens)=0; o relatório diário chama sem filtrar.",
 "evidencia": "pedidos.py:41 `return total / len(itens)`; chamado em relatorio.py:88 sem checar vazio",
 "sugestao": "Retornar 0 (ou None) quando a lista estiver vazia e tratar no relatório."}
```
- `arquivo`: caminho relativo à raiz do projeto. `linha`/`linha_fim`: onde está o problema.
- `modo`: a que modo o achado pertence — `seguranca`, `bugs`, `melhorias` ou `testes`.
  Se for do foco do run, use o modo do run; se for "de passagem", use o modo a que ele pertence.
- `gravidade`: `critica` | `alta` | `media` | `baixa` (critérios no arquivo do modo).
- `confianca`: `alta` (li o fluxo inteiro), `media`, `baixa` (suspeita; precisa confirmar).
- `evidencia`: o trecho e o caminho (`arquivo:linha` → `arquivo:linha`). **Sem evidência, não entra.**
- Um problema = um achado. O mesmo problema em 5 lugares = 1 achado citando os 5 lugares.
- Proibido: achado genérico ("falta validação em geral"), sem linha, ou baseado só no nome da função.

## Veredito (verificador) — uma linha JSON por candidato, em `veredictos-<lote>.jsonl`
```json
{"id": "C-007", "veredito": "confirmado", "gravidade": "alta",
 "motivo": "relatorio.py:88 chama media() com a lista do dia; em dia sem pedidos ela vem vazia."}
```
- `veredito`: `confirmado` | `refutado` | `incerto`.
- `gravidade`: a gravidade correta segundo o verificador (pode subir ou descer).
- `motivo`: por que confirma ou derruba, com `arquivo:linha` (ex.: "refutado: ORM parametriza em db.py:12").
- Opcional: `"duplicata_de": "C-003"` se for o mesmo problema de outro candidato.
- **Confirmação parcial:** se só parte do candidato se sustenta, confirme **apenas essa parte** e reescreva
  o achado com os campos opcionais `titulo`, `porque`, `sugestao`, `arquivo`, `linha`, `linha_fim`
  (ex.: o candidato fala de 2 problemas e só 1 é real, ou o problema real está em outra linha).
  Se o que sobra é só endurecimento sem caminho de ataque, `gravidade: "baixa"` — ou `refutado`, se não sobra nada útil.

## Relatório final (`regente.py relatorio`)
- Só entram os `confirmado`. Os `incerto` vão para um apêndice "não confirmados" (não contam).
- Seção 1: achados do **foco** do modo, por gravidade. Seção 2: achados **de passagem**.
- Cada achado ganha um ID estável (`SEG-001`, `BUG-004`…) para você aprovar por número.
