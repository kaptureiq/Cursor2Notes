## Entrega — remover a conversa que sumiu

### Raciocínio
1. A remoção só corre quando a checkbox está marcada. Sem isso, exportar a pasta continua sem apagar arquivo.
2. O alvo é o `.md` rastreado em `arquivo_obsidian`, e só se o caminho resolvido continuar dentro de `Cursor2Notes/<origem>/<pasta>/`.
3. Nota cujo conteúdo diverge do hash gerado permanece, a menos que a segunda checkbox peça para removê-la. O índice é reescrito sem o link da nota apagada.

### Código gerado (núcleo)
```python
def remover_ausentes(vault, folder, ids_atuais, store, remover_editadas):
    if session_id in ids_atuais:
        continue
    if _foi_editada(arquivo, registro["hash_obsidian"]) and not remover_editadas:
        mantidas.append(arquivo.name)
        continue
    arquivo.unlink()
```

### Arquivos atualizados
- `obsidian_vault.py` (alterado) — `remover_ausentes`
- `metadados.py` (alterado) — `limpar_obsidian`
- `app.py` (alterado) — duas checkboxes no expander da pasta
- `i18n.py` (alterado) — rótulos
- `test_obsidian.py` (alterado) — nota limpa some, nota editada fica, arquivo fora do vault interno permanece, índice perde o link

### Erros e correções
Nenhum erro bloqueante. `python -m unittest discover -p "test_*.py"`: 69 testes, OK.
