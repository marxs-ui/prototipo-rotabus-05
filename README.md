# PROTOTIPO_ROTABUS

Protótipo de sistema web para acompanhar ônibus escolares em tempo real, com mapa, previsão de chegada, rotas e avisos da escola.

**Esta versão NÃO tem senhas.** Qualquer pessoa entra em qualquer perfil (aluno, motorista, secretaria ou administrador) tocando em **APERTE AQUI**. Serve só para testar. Antes de uso real, adicione autenticação.

## Rodar no computador

```
pip install -r requirements.txt
python app.py
```

Abra http://localhost:5000

## Publicar

Precisa de uma hospedagem que rode Python/Flask (Render, Railway, PythonAnywhere...). O GitHub Pages **não** serve, porque só hospeda páginas estáticas.
Comando de início: `gunicorn app:app --workers 1 --threads 8` (use 1 worker: as posições dos ônibus ficam na memória).

Na primeira execução é criada uma escola e um ônibus de exemplo.
