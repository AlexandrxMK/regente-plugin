---
nome: Bugs e inconsistências
tipo: varredura
prefixo: BUG
foco: erros reais e comportamentos que contradizem o restante do código
---

# Modo Bugs e inconsistências

## O que procurar (foco)
- **Erro de lógica:** condição invertida, `and`/`or` trocado, comparação errada (`<` vs `<=`),
  off-by-one em laço, fatia ou intervalo de datas, divisão inteira onde precisa de decimal,
  arredondamento de dinheiro com float.
- **Caso não tratado:** lista vazia, `None`/`null`/`undefined`, zero, negativo, texto vazio, chave
  ausente em dict/objeto, fuso horário, virada de dia/mês, duplicado.
- **Erro engolido:** `except: pass`, `catch {}`, promessa sem `await`/`.catch`, retorno de erro ignorado.
- **Estado e concorrência:** variável mutável compartilhada, cache que não invalida, corrida entre
  ler e gravar, evento registrado duas vezes, timer que não é limpo.
- **Inconsistência com o resto do código:** a mesma regra calculada de dois jeitos diferentes;
  constante/limite diferente do usado em outro lugar; função chamada com argumentos na ordem errada
  ou com unidade errada (centavos vs reais, ms vs s); campo com nome diferente entre quem grava e quem lê;
  tela/rota que não segue o padrão das irmãs; texto ou mensagem que contradiz o comportamento.
- **Contrato quebrado:** função que promete (nome, docstring, tipo) algo que não faz; retorno de tipo
  diferente em caminhos diferentes.
- **Recurso:** arquivo/conexão não fechados, vazamento de memória em laço longo.

## Como julgar a gravidade
- **crítica:** perde ou corrompe dados, dinheiro errado, derruba o sistema em uso normal.
- **alta:** resultado errado em caso comum, ou funcionalidade principal quebrada para parte dos usuários.
- **média:** resultado errado em caso de borda plausível; erro escondido que dificulta diagnóstico.
- **baixa:** caso raro, impacto cosmético, ou inconsistência sem efeito visível hoje.

## Regras deste modo
- Diga a **entrada concreta** que dispara o erro e o resultado errado vs. o esperado
  (ex.: "com `itens=[]`, `media()` divide por zero em `calc.py:41`").
- Inconsistência precisa citar os **dois lados**: `arquivo:linha` de um jeito e `arquivo:linha` do outro.
- Não é bug: estilo, nome ruim, falta de comentário, código que poderia ser mais rápido (isso é Melhorias).
