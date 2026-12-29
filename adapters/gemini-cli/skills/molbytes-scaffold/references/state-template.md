# Modelo de .project/state.md

Reescreva o arquivo inteiro ao fim de cada estágio. Não acumule histórico aqui
(o histórico está no git e em model-log.md).

```markdown
# Estado do scaffold

Projeto: <uma linha>
Fase: <nome curto da rodada, ex.: fase2>
Fases anteriores: <fase1, ...> | nenhuma
Plataforma: claude-code | codex | gemini-cli | cursor
Modelos: <só se diferente da tabela de plataformas.md: leve=..., medio=..., forte=...>
Fable autorizado: <tickets que o usuário liberou, com a data; sem a linha, nenhum>
Documentos: <caminho da pasta de documentos (.project/ ou externa)>
Modo: novo | alteração (base_commit <sha>)
Flags: <ex.: --sem-design --ate tickets> | nenhuma
Extensão: <nome da skill de extensão carregada> | nenhuma
Testes que já falhavam: <lista ou "nenhum">   (modo alteração)
Testes intermitentes da base: <lista ou "nenhum"> (testes-intermitentes.txt)   (modo alteração)
Documentação do sistema: docs-sistema.yaml | nenhuma   (modo alteração)
Mapa do código: <Commit: do mapa-codigo.md> | ainda não gerado
Testes travados: <sha do fim do 8.2, ou da última mudança aceita> | ainda não   (a partir do estágio 8)
Atualizado: <data/hora> — fim do estágio <N> (<nome>)

## Estágios
- [x] 1 grill-me — .project/qa.json
- [x] 2 to-spec — aprovada pelo usuário em <data>
- [ ] 3 risks-tech-debt
- [ ] 4 to-design
- [ ] 5 to-tickets
- [ ] 6 assign-to-agents
- [ ] 7 implement
- [ ] 8 tests
- [ ] 9 security
- [ ] 10 code-review
- [ ] 11 final

## Decisões que valem para os próximos estágios
- Stack: ...
- Fora do MVP: ...
- Mudanças que o usuário pediu na spec: ...
- Premissas sobre terceiros abertas: P-0X (como confirmar) | nenhuma

## Estágio 7 (se em andamento)
- Onda atual: 2 de 4
- Base da onda: <sha do HEAD antes de lançar a onda>
- Ondas: agent-map.json | ondas-replano.json (desde a onda N; feitos em feitos.txt)
- Concluídos: BE-001 (forte), BE-002 (medio), ...
- Falharam/escalados: FE-003 medio→forte (testes falharam 2x)

## Plano de teste (a partir do estágio 8)
- Itens: passou X, falhou X, bloqueado X, manual X, aceito X
- Em correção: TP-007 (tentativa 1 de 2)

## Segurança (a partir do estágio 9)
- Achados: crítica X, alta X, média X, baixa X
- Corrigidos: SECURITY-001, ...
- Aceitos pelo usuário: SECURITY-004 (motivo curto)
- Em correção: SECURITY-002 (tentativa 1 de 2)

## Pendências
- ...

## Próximo passo
<ação exata que o orquestrador deve fazer em seguida>
```

`scripts/validar-estado.py` lê a lista de estágios, as flags e a onda
em curso. O diagnóstico JSON indica o estágio seguinte, a pausa de
`--ate` quando aplicável e as divergências a resolver. O texto de
"Próximo passo" continua descrevendo a ação ou a aprovação pendente.
