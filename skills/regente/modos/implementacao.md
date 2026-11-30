---
nome: Implementação
tipo: implementacao
prefixo: IMP
foco: fazer a mudança pedida (ou os achados aprovados de um relatório), sem regressão e sem sair do escopo
---

# Modo Implementação

Fluxo completo no `SKILL.md` (seção "Modo Implementação"). Aqui ficam os critérios.

## Plano (`plano.md` do run)
- **Objetivo** em uma frase e **fora do escopo** explícito (o que NÃO será mexido).
- **Etapas** pequenas, cada uma com: arquivos, o que muda, critério de pronto.
- **Testes:** quais testes automatizados rodar/criar e o **roteiro manual** do testador
  (passo → resultado esperado), incluindo o que já funcionava e não pode quebrar (regressão).
- **Dúvidas** que mudam o resultado: numeradas, cada uma com a sua recomendação.

## O que o revisor reprova
- Mudança fora do escopo do plano (arquivo, função ou comportamento não pedidos).
- Regressão: comportamento existente alterado sem estar no plano; teste antigo removido ou enfraquecido.
- Caso de borda óbvio não tratado; erro engolido; segredo ou dado real em teste.
- Teste novo que passa com o código quebrado (não testa nada).
- Divergência com o padrão do resto do código (nomes, estrutura, design da UI).
- Ler-checar-gravar sem atomicidade (corrida), data sem fuso, dinheiro em float, arquivos gerados no diff.
  (No bench, uma implementação passou em todos os testes com uma corrida dessas; só o juiz pegou.)

## O que nunca fazer neste modo
- Commit, push, deploy, migração em produção ou qualquer ação fora da máquina sem ordem explícita.
- Usar dado real de cliente em teste.
