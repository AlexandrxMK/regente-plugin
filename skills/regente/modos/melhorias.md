---
nome: Melhorias
tipo: varredura
prefixo: MEL
foco: o que deixaria o código mais simples, rápido, legível ou fácil de manter, sem mudar o comportamento
---

# Modo Melhorias

## O que procurar (foco)
- **Duplicação:** o mesmo bloco ou regra copiado em 2+ lugares (cite todos); funções quase iguais
  que diferem num parâmetro.
- **Desempenho:** consulta ou chamada de rede dentro de laço (N+1); trabalho repetido que poderia ser
  feito uma vez; busca linear em lista grande onde caberia dict/set; leitura do arquivo inteiro sem
  necessidade; operação síncrona bloqueando o servidor/UI.
- **Estrutura:** função muito longa com várias responsabilidades; arquivo "faz-tudo"; acoplamento
  (módulo que mexe no estado interno de outro); camada pulada (UI acessando banco direto).
- **Legibilidade:** nome que engana; número mágico repetido; condição aninhada que um retorno cedo
  resolve; código morto (nunca chamado) ou comentado.
- **Manutenção:** configuração espalhada no código; dependência não usada; ausência de tipo/validação
  numa fronteira (entrada de API, leitura de arquivo).

## Como julgar a prioridade
- **alta:** custo real hoje (lentidão perceptível, duplicação de regra de negócio que já divergiu ou
  vai divergir, trecho que todo mundo precisa mexer e é frágil).
- **média:** ganho claro de manutenção, esforço pequeno ou médio.
- **baixa:** cosmético ou gosto; esforço maior que o ganho.
Use os mesmos nomes de gravidade do relatório: alta → `alta`, média → `media`, baixa → `baixa`
(`critica` não se aplica a melhorias).

## Regras deste modo
- Cada melhoria diz o **ganho concreto** (o que fica mais rápido/simples/seguro de mudar) e o
  **esforço** aproximado (pequeno / médio / grande) dentro de `sugestao`.
- Não proponha reescrever tudo nem trocar de framework/biblioteca. Mudanças pequenas e locais primeiro.
- Não proponha nada que mude o comportamento visível: se mudaria, é Bug (anote de passagem) ou decisão
  do dono do projeto.
- Gosto pessoal não é achado: só entra se houver ganho que dá para explicar em uma frase.
