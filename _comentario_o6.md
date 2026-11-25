## Entrega — trazer o texto do Obsidian

### Raciocínio
1. O texto volta para `metadados.json`, no campo `nota_obsidian`. O JSONL, o LevelDB e o SQLite da origem não são abertos para escrita.
2. Se a nota no disco é igual ao Markdown que o app geraria agora, a anotação antiga é apagada e a tela diz que não há texto novo.
3. O hash da exportação não muda nessa leitura. Com a checkbox de sobrescrever desmarcada, a exportação seguinte deixa a edição no vault.

### Código gerado (núcleo)
```python
def ler_anotacao(vault, detail, folder, tags=None, favorita=False):
    if hash_texto(atual) == hash_texto(gerado):
        return "", False
    return atual, True
```

### Arquivos atualizados
- `obsidian_vault.py` (alterado) — `ler_anotacao`, só leitura
- `metadados.py` (alterado) — `nota_obsidian` em `obter` e `definir_nota_obsidian`
- `app.py` (alterado) — botão Trazer do vault e o bloco da nota na conversa
- `i18n.py` (alterado) — rótulos nos seis idiomas
- `test_obsidian.py` (alterado) — texto importado, transcript intacto, nota idêntica limpa a anotação e a proteção do [O3] segue valendo

### Erros e correções
Nenhum erro bloqueante. `python -m unittest discover -p "test_*.py"`: 69 testes, OK.
