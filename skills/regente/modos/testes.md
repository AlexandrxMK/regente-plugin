---
nome: Testes
tipo: varredura
prefixo: TST
foco: o que está sem teste, e os testes que existem mas não protegem nada
estado: estavel
---

# Modo Testes

## O que procurar (foco)
- **Sem teste:** função/rota/regra de negócio sem nenhum teste que a exercite. Priorize o que mexe com
  dinheiro, permissão, dados de clientes e o que já quebrou antes (veja o histórico do git se houver).
- **Caminho sem teste:** a função tem teste, mas só do caminho feliz; faltam erro, borda e vazio.
- **Teste fraco:** teste sem asserção, que só confere "não deu exceção", que testa o mock em vez do
  código, ou que passaria mesmo com a função quebrada.
- **Teste frágil:** depende de hora atual, ordem, rede, dado aleatório sem semente, ou de outro teste.
- **Teste quebrado/desligado:** `skip`, `xit`, `@unittest.skip`, comentado.

## Checklist obrigatório para cada função de teste (leia uma por uma, não por amostra)
1. Tem asserção sobre o **valor** produzido pelo código? (sem `assert*` = T fraco; só `assertIsNotNone`/
   `assertTrue(x)` onde dava para conferir o valor = fraco)
2. A asserção confere o código real ou um mock/stub/valor que o próprio teste definiu?
3. Usa `now()`, `today()`, `time()`, aleatório ou rede sem fixar? (frágil — inclusive testes antigos)
4. Está desligado (`skip`, `xit`, comentado)?
5. Para cada função de regra de negócio do projeto: existe teste que a chama (Grep pelo nome em toda a
   pasta de testes)? Existe teste do caso de erro/vazio, ou só do caminho feliz?

## Como julgar a prioridade
- **alta:** regra crítica (dinheiro, permissão, dado de cliente) sem teste ou com teste que não protege.
- **media:** funcionalidade principal com só o caminho feliz testado.
- **baixa:** utilitário simples, código pouco usado.

## Regras deste modo
- Antes de dizer "sem teste", procure por nome da função, rota e arquivo em toda a pasta de testes.
- `sugestao` descreve os casos que faltam (entrada → resultado esperado), não o código do teste.
- Se houver comando de cobertura disponível, o orquestrador pode rodá-lo; o varredor não roda nada.
